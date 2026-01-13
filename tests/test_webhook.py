import hmac
import hashlib
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings

client = TestClient(app)

def get_signature(body: bytes):
    return hmac.new(
        settings.WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

def test_webhook_invalid_signature():
    payload = {"message_id": "t1", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:00:00Z", "text": "Hi"}
    response = client.post("/webhook", json=payload, headers={"X-Signature": "wrong"})
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid_signature"

def test_webhook_success_and_idempotency():
    payload = {"message_id": "t2", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:00:00Z", "text": "Hello"}
    body = client.app.postapi_util_encode_json(payload) # Helper to get raw bytes
    sig = get_signature(body)
    
    # First call - Created
    resp1 = client.post("/webhook", content=body, headers={"X-Signature": sig, "Content-Type": "application/json"})
    assert resp1.status_code == 200
    assert resp1.json() == {"status": "ok"}
    
    # Second call - Duplicate (Should still return 200)
    resp2 = client.post("/webhook", content=body, headers={"X-Signature": sig, "Content-Type": "application/json"})
    assert resp2.status_code == 200
    assert resp2.json() == {"status": "ok"}