import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone

def get_secret():
    secret = os.environ.get("UNSUB_SECRET")

    if not secret:
        raise RuntimeError("Missing UNSUB_SECRET")
    
    return secret.encode("utf-8")

def b64_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")

def b64_decode(data):
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)

def create_token(email, campaign_id):
    payload = {
        "v": 1,
        "email": email.strip().lower(),
        "campaign_id": campaign_id,
        "issued_at": datetime.now(timezone.utc).isoformat()
    }

    payload_bytes = json.dumps(
        payload,
        sort_keys = True,
        separators = (",", ":")
    ).encode("utf-8")

    signature = hmac.new(
        get_secret(),
        payload_bytes,
        hashlib.sha256
    ).digest()

    return f"{b64_encode(payload_bytes)}.{b64_encode(signature)}"

def verify_token(token):
    try:
        payload_part, signature_part = token.split(".", 1)

        payload_bytes = b64_decode(payload_part)
        received_signature = b64_decode(signature_part)

        expected_signature = hmac.new(
            get_secret(),
            payload_bytes,
            hashlib.sha256
        ).digest()

        if not hmac.compare_digest(received_signature, expected_signature):
            return None

        payload = json.loads(payload_bytes.decode("utf-8"))

        return payload

    except Exception:
        return None