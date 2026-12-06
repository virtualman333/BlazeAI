"""账号自助修改密码：旧密码校验、新密码落库。"""

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import get_password_hash, verify_password
from app.main import app
from app.models.user import User

client = TestClient(app)
PATH = "/api/v1/auth/change-password"


@pytest.fixture
def account(monkeypatch):
    user = User(id=3, email="u@e.com", username="user", hashed_password=get_password_hash("OldPass123!"))
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: SimpleFakeDb()
    yield user
    app.dependency_overrides.clear()


class SimpleFakeDb:
    async def commit(self):
        pass


def test_change_password_rejects_wrong_old(account):
    r = client.post(PATH, json={"old_password": "WrongPass", "new_password": "NewPass123!"})
    assert r.status_code == 400
    assert verify_password("OldPass123!", account.hashed_password)


def test_change_password_updates_hash(account):
    r = client.post(PATH, json={"old_password": "OldPass123!", "new_password": "NewPass123!"})
    assert r.status_code == 200
    assert r.json()["data"]["changed"] is True
    assert verify_password("NewPass123!", account.hashed_password)
    assert not verify_password("OldPass123!", account.hashed_password)


def test_change_password_rejects_same_password(account):
    r = client.post(PATH, json={"old_password": "OldPass123!", "new_password": "OldPass123!"})
    assert r.status_code == 400
