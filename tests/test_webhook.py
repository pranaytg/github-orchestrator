# tests/test_webhook.py
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_body(action="completed", conclusion="failure"):
    payload = {
        "action": action,
        "workflow_run": {"id": 123, "run_attempt": 1, "conclusion": conclusion},
        "repository": {"full_name": "pranay/ci-test"},
    }
    return json.dumps(payload).encode()


def sign(body, secret="test-secret"):
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def send(body, signature, event="workflow_run"):
    headers = {"X-GitHub-Event": event, "X-Hub-Signature-256": signature}
    return client.post("/webhook", content=body, headers=headers)


def test_failed_build_is_received():
    body = make_body()
    response = send(body, sign(body))
    assert response.status_code == 200
    assert response.json() == {"status": "received"}


def test_wrong_secret_is_rejected():
    body = make_body()
    response = send(body, sign(body, secret="wrong-secret"))
    assert response.status_code == 401


def test_missing_signature_is_rejected():
    response = client.post("/webhook", content=make_body())
    assert response.status_code == 401


def test_changed_body_is_rejected():
    signature = sign(make_body(conclusion="success"))
    response = send(make_body(conclusion="failure"), signature)
    assert response.status_code == 401


@pytest.mark.parametrize(
    "action, conclusion",
    [
        ("requested", None),
        ("in_progress", None),
        ("in_progress", "failure"),
        ("completed", "success"),
        ("completed", "cancelled"),
    ],
)
def test_other_builds_are_ignored(action, conclusion):
    body = make_body(action, conclusion)
    response = send(body, sign(body))
    assert response.status_code == 200
    assert response.json() == {"status": "ignored"}


def test_other_events_are_ignored():
    body = b'{"zen": "hello"}'
    response = send(body, sign(body), event="ping")
    assert response.json() == {"status": "ignored"}
