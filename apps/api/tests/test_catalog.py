"""模型库纯函数与新增管理端接口鉴权测试。"""

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.services.catalog import (
    build_catalog_items,
    build_registry_items,
    capabilities_for_kind,
    discover_models,
    infer_kind,
    is_model_available,
)

client = TestClient(app)


def entry(**kwargs):
    base = dict(
        id=1,
        model_key="jimeng-t2i-4.0",
        display_name="即梦 图片 4.0",
        provider_type="jimeng",
        upstream_name="jimeng",
        kind="image",
        capabilities=[],
        credits_per_call=10,
        description=None,
        cover_url=None,
        tags=[],
        form_schema=[],
        published=True,
        sort_order=100,
    )
    base.update(kwargs)
    return SimpleNamespace(**base)


def upstream(name="jimeng", models=("jimeng-t2i-4.0",), enabled=True, capabilities=("text_to_image",)):
    return SimpleNamespace(
        name=name,
        provider_type="jimeng",
        models=list(models),
        enabled=enabled,
        capabilities=list(capabilities),
    )


def test_capabilities_for_kind():
    assert capabilities_for_kind("video") == ["text_to_video", "image_to_video"]
    assert capabilities_for_kind("image3d") == ["text_to_3d", "image_to_3d"]
    assert capabilities_for_kind("unknown") == []


def test_infer_kind():
    assert infer_kind(["text_to_video"]) == "video"
    assert infer_kind(["image_to_3d"]) == "image3d"
    assert infer_kind(["world_generation"]) == "world"
    assert infer_kind(["text_generation"]) == "agent"
    assert infer_kind(["text_to_image"]) == "image"


def test_available_requires_enabled_upstream():
    item = entry()
    assert is_model_available(item, [upstream()]) is True
    assert is_model_available(item, [upstream(enabled=False)]) is False
    assert is_model_available(item, []) is False


def test_available_without_bound_upstream():
    item = entry(upstream_name=None)
    assert is_model_available(item, [upstream(name="other", models=["jimeng-t2i-4.0"])]) is True
    assert is_model_available(item, [upstream(name="other", models=["x"])]) is False


def test_stub_always_available():
    assert is_model_available(entry(model_key="stub-v1", upstream_name=None), []) is True


def test_build_catalog_items_shape():
    items = build_catalog_items([entry()], [upstream()])
    assert len(items) == 1
    item = items[0]
    assert item["model"] == "jimeng-t2i-4.0"
    assert item["label"] == "即梦 图片 4.0"
    assert item["kind"] == "image"
    assert item["source"] == "catalog"
    assert item["available"] is True
    # 未显式配置能力时按类型推导
    assert item["capabilities"] == ["text_to_image", "image_to_image"]


def test_build_registry_items_dedup():
    providers = [
        {"name": "jimeng", "models": ["m1", "m1"], "capabilities": ["text_to_image"]},
        {"name": "stub", "models": ["stub-v1"], "capabilities": ["text_to_video"]},
    ]
    items = build_registry_items(providers)
    assert [i["model"] for i in items] == ["m1", "stub-v1"]
    assert items[0]["source"] == "registry"


def test_discover_marks_catalog_membership():
    found = discover_models([upstream()], [entry(id=7)])
    jimeng = next(d for d in found if d["model"] == "jimeng-t2i-4.0")
    assert jimeng["in_catalog"] is True
    assert jimeng["catalog_id"] == 7
    assert any(d["model"] == "stub-v1" for d in found)


def test_admin_catalog_requires_auth():
    assert client.get("/api/v1/admin/catalog").status_code in {401, 403}
    assert client.get("/api/v1/admin/catalog/discover").status_code in {401, 403}


def test_admin_assets_and_users_require_auth():
    assert client.get("/api/v1/admin/assets").status_code in {401, 403}
    assert client.get("/api/v1/admin/users").status_code in {401, 403}
    assert client.get("/api/v1/admin/stats").status_code in {401, 403}


def test_models_endpoint_requires_auth():
    assert client.get("/api/v1/models").status_code in {401, 403}
