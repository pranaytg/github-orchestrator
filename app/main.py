# app/main.py
import json
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request

from app.security import is_valid_signature

load_dotenv()

app = FastAPI()
WEBHOOK_SECRET = os.environ["GITHUB_WEBHOOK_SECRET"]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not is_valid_signature(body, signature, WEBHOOK_SECRET):
        raise HTTPException(status_code=401, detail="Invalid signature")

    if request.headers.get("X-GitHub-Event") != "workflow_run":
        return {"status": "ignored"}

    payload = json.loads(body)
    run = payload["workflow_run"]

    if payload["action"] != "completed" or run["conclusion"] != "failure":
        return {"status": "ignored"}

    repo = payload["repository"]["full_name"]
    print(f"FAILED: {repo} run={run['id']} attempt={run['run_attempt']}")
    return {"status": "received"}