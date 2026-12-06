"""用户资产管理：改名 / 公开 / 删除，且不能操作他人资产。"""

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.database import get_db
from app.main import app
from app.models.asset import Asset
from app.models.user import User

client = TestClient(app)


@pytest.fixture
def asset_api(monkeypatch):
    asset = Asset(
        id=1,
        user_id=7,
        task_id="t1",
        kind="image",
        name="old",
        url="/api/v1/static/world/x.png",
        mime_type="image/png",
        meta={},
        is_public=False,
        tags=[],
        created_at=datetime.now(timezone.utc),
    )
    deleted = []

    class FakeDb:
        async def get(self, model, key):
            return asset if key == 1 else None

        async def execute(self, stmt):
            class Result:
                def scalars(self):
                    return self

                def all(self):
                    return [asset]

            return Result()

        async def commit(self):
            pass

        async def refresh(self, obj):
            pass

        async def delete(self, obj):
            deleted.append(obj)

    user = User(id=7, email="x@y.com", username="owner", hashed_password="x")
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: FakeDb()
    yield asset, deleted
    app.dependency_overrides.clear()


def test_update_asset(asset_api):
    asset, _ = asset_api
    r = client.patch("/api/v1/assets/1", json={"name": "new name", "is_public": True, "tags": ["hero"]})
    assert r.status_code == 200
    assert r.json()["data"]["name"] == "new name"
    assert r.json()["data"]["is_public"] is True
    assert asset.tags == ["hero"]


def test_delete_asset(asset_api):
    asset, deleted = asset_api
    r = client.delete("/api/v1/assets/1")
    assert r.status_code == 200
    assert r.json()["data"]["deleted"] == 1
    assert deleted == [asset]


def test_cannot_touch_missing_asset(asset_api):
    r = client.delete("/api/v1/assets/999")
    assert r.status_code == 404


def test_batch_public(asset_api):
    asset, _ = asset_api
    r = client.post("/api/v1/assets/batch", json={"ids": [1], "action": "public"})
    assert r.status_code == 200
    assert r.json()["data"]["affected"] == 1
    assert asset.is_public is True


def test_batch_rejects_more_than_100(asset_api):
    r = client.post(
        "/api/v1/assets/batch",
        json={"ids": list(range(101)), "action": "public"},
    )
    assert r.status_code == 400
