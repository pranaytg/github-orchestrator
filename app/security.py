# app/security.py
import hashlib
import hmac


def is_valid_signature(body: bytes, received: str, secret: str) -> bool:
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    expected = f"sha256={digest}"
    return hmac.compare_digest(expected.encode(), received.encode())