from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_pricing_requires_auth():
    response = client.get("/api/v1/billing/pricing")
    assert response.status_code in {401, 403}


def test_balance_requires_auth():
    response = client.get("/api/v1/billing/balance")
    assert response.status_code in {401, 403}
