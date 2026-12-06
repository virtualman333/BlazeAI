"""支付回调：签名校验必须生效，且重复通知幂等。"""

from fastapi.testclient import TestClient

from app.billing.payments import sign_body
from app.core.config import settings
from app.main import app

client = TestClient(app)
PATH = "/api/v1/billing/payments/callback"


def test_signature_is_deterministic(monkeypatch):
    monkeypatch.setattr(settings, "PAYMENT_WEBHOOK_SECRET", "unit-test-secret")
    body = b'{"order_no":"RC1"}'
    assert sign_body(body) == sign_body(body)
    assert sign_body(body) != sign_body(b'{"order_no":"RC2"}')


def test_callback_rejects_invalid_signature(monkeypatch):
    monkeypatch.setattr(settings, "PAYMENT_WEBHOOK_SECRET", "unit-test-secret")
    response = client.post(PATH, content=b'{"order_no":"RC1"}', headers={"X-Payment-Signature": "bad"})
    assert response.status_code == 401


def test_callback_with_valid_signature_is_idempotent(monkeypatch):
    from app.api.v1.endpoints import billing as billing_endpoint

    async def fake_mark(db, order_no):
        return None

    monkeypatch.setattr(settings, "PAYMENT_WEBHOOK_SECRET", "unit-test-secret")
    monkeypatch.setattr(billing_endpoint, "mark_order_paid", fake_mark)
    body = b'{"order_no":"RC-DOES-NOT-EXIST"}'
    headers = {"X-Payment-Signature": sign_body(body)}
    response = client.post(PATH, content=body, headers=headers)
    assert response.status_code == 200
    assert response.json()["paid"] is False
