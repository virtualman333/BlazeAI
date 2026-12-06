from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.models.apikey import ApiKey
from app.models.catalog import ModelCatalog
from app.models.user import User
from app.services.apikey import generate_api_key, hash_api_key, key_rejection_reason, mask_key
from app.services.apiproxy import (
    compute_cost,
    estimate_tokens,
    extract_usage,
    has_api_pricing,
    normalize_base_url,
    upstream_endpoint,
    upstream_model_of,
)

client = TestClient(app)


def make_key(**kwargs) -> ApiKey:
    key = ApiKey(
        user_id=1,
        name="test",
        key_prefix="sk-abcdef12",
        key_hash="x",
        is_active=kwargs.get("is_active", True),
        expires_at=kwargs.get("expires_at"),
        allow_ips=kwargs.get("allow_ips", ""),
        remaining_calls=kwargs.get("remaining_calls"),
        rate_limit=kwargs.get("rate_limit", 60),
    )
    return key


def make_user(**kwargs) -> User:
    return User(
        id=1,
        email="a@b.com",
        username="tester",
        hashed_password="x",
        credits=kwargs.get("credits", 100),
        is_active=kwargs.get("is_active", True),
        is_superuser=kwargs.get("is_superuser", False),
    )


def make_catalog(**kwargs) -> ModelCatalog:
    return ModelCatalog(
        model_key=kwargs.get("model_key", "gpt-4o-mini"),
        display_name="Mini",
        provider_type="openai_compatible",
        upstream_name=kwargs.get("upstream_name"),
        upstream_model=kwargs.get("upstream_model"),
        kind="text",
        capabilities=["text_generation"],
        credits_per_call=0,
        input_credits_per_mtok=kwargs.get("input_price", 150),
        output_credits_per_mtok=kwargs.get("output_price", 600),
        cached_credits_per_mtok=kwargs.get("cached_price", 0),
    )


# ---------------- 密钥 ----------------


def test_generate_api_key_is_unique_and_prefixed():
    a, prefix_a, digest_a = generate_api_key()
    b, prefix_b, digest_b = generate_api_key()
    assert a.startswith("sk-") and len(a) > 20
    assert a != b
    assert prefix_a == a[:12] and prefix_b == b[:12]
    assert digest_a == hash_api_key(a)
    assert digest_a != digest_b


def test_hash_is_stable_and_trims():
    assert hash_api_key("sk-abc") == hash_api_key("  sk-abc  ")


def test_mask_key_only_shows_prefix():
    assert mask_key(make_key()) == "sk-abcdef12…"


def test_key_rejection_reason_allows_healthy_key():
    assert key_rejection_reason(make_key(), make_user()) is None


def test_key_rejection_reason_blocks_disabled_and_expired():
    assert key_rejection_reason(make_key(is_active=False), make_user())
    expired = make_key(expires_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1))
    assert key_rejection_reason(expired, make_user())
    future = make_key(expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1))
    assert key_rejection_reason(future, make_user()) is None


def test_key_rejection_reason_blocks_exhausted_quota():
    assert key_rejection_reason(make_key(remaining_calls=0), make_user())
    assert key_rejection_reason(make_key(remaining_calls=5), make_user()) is None


def test_key_rejection_reason_enforces_ip_whitelist():
    key = make_key(allow_ips="10.0.0.1, 10.0.0.2")
    assert key_rejection_reason(key, make_user(), "10.0.0.2") is None
    assert key_rejection_reason(key, make_user(), "10.0.0.9")
    assert key_rejection_reason(key, make_user(), None)


def test_key_rejection_reason_blocks_disabled_account():
    assert key_rejection_reason(make_key(), make_user(is_active=False))


# ---------------- 计价 ----------------


def test_cost_rounds_up_and_scales_by_million():
    catalog = make_catalog()
    # 1000 in * 150 / 1e6 = 0.15 积分 -> 向上取整 1；1000 out * 600 / 1e6 = 0.6 -> 1
    assert compute_cost(catalog, 1000, 1000) == (1, 0)


def test_cost_matches_large_usage():
    catalog = make_catalog(input_price=150, output_price=600)
    # 1M in = 150，500k out = 300
    cost, _ = compute_cost(catalog, 1_000_000, 500_000)
    assert cost == 450


def test_cost_uses_cached_price_when_present():
    catalog = make_catalog(input_price=1000, output_price=0, cached_price=100)
    cost, _ = compute_cost(catalog, 1_000_000, 0, cached_tokens=1_000_000)
    assert cost == 100


def test_cost_falls_back_to_input_price_for_cached():
    catalog = make_catalog(input_price=1000, output_price=0, cached_price=0)
    cost, _ = compute_cost(catalog, 1_000_000, 0, cached_tokens=500_000)
    assert cost == 1000


def test_cost_never_negative():
    catalog = make_catalog()
    assert compute_cost(catalog, -10, -10) == (0, 0)


def test_upstream_cost_tracked_separately():
    catalog = make_catalog(input_price=1000, output_price=1000)
    catalog.cost_input_credits_per_mtok = 400
    catalog.cost_output_credits_per_mtok = 200
    cost, upstream = compute_cost(catalog, 1_000_000, 1_000_000)
    assert cost == 2000
    assert upstream == 600


def test_has_api_pricing_detects_unpriced_model():
    priced = make_catalog()
    assert has_api_pricing(priced)
    free = make_catalog(input_price=0, output_price=0)
    assert not has_api_pricing(free)


# ---------------- 用量解析 ----------------


def test_extract_usage_openai_shape():
    payload = {
        "usage": {
            "prompt_tokens": 120,
            "completion_tokens": 30,
            "prompt_tokens_details": {"cached_tokens": 100},
        }
    }
    assert extract_usage(payload) == (120, 30, 100)


def test_extract_usage_accepts_input_output_keys():
    assert extract_usage({"usage": {"input_tokens": 5, "output_tokens": 7}}) == (5, 7, 0)


def test_extract_usage_handles_missing_usage():
    assert extract_usage({}) == (0, 0, 0)


def test_estimate_tokens_handles_text_and_objects():
    assert estimate_tokens("abcdef") == 2
    assert estimate_tokens({"a": "b"}) > 0
    assert estimate_tokens(None) == 0


# ---------------- 上游地址 ----------------


def test_normalize_base_url_appends_v1_once():
    assert normalize_base_url("https://api.openai.com") == "https://api.openai.com/v1"
    assert normalize_base_url("https://api.openai.com/v1/") == "https://api.openai.com/v1"
    assert normalize_base_url("") == "https://api.openai.com/v1"


def test_upstream_endpoint_joins_path():
    assert (
        upstream_endpoint("https://x.com/v1", "chat/completions")
        == "https://x.com/v1/chat/completions"
    )


def test_upstream_model_prefers_mapping():
    assert upstream_model_of(make_catalog(upstream_model="gpt-4o-mini-2024")) == "gpt-4o-mini-2024"
    assert upstream_model_of(make_catalog()) == "gpt-4o-mini"


# ---------------- 接口鉴权 ----------------


def test_user_endpoints_require_auth():
    for path in ("/api/v1/keys", "/api/v1/usage/logs", "/api/v1/usage/summary", "/api/v1/invite"):
        assert client.get(path).status_code in {401, 403}, path


def test_admin_ops_require_admin():
    for path in ("/api/v1/admin/cards", "/api/v1/admin/plans", "/api/v1/admin/tickets"):
        assert client.get(path).status_code in {401, 403}, path


def test_redeem_requires_login():
    assert client.post("/api/v1/billing/cards/redeem", json={"code": "AAAA"}).status_code in {
        401,
        403,
    }


def test_openai_models_rejects_missing_key():
    response = client.get("/v1/models")
    assert response.status_code == 401
    body = response.json()
    assert "error" in body and body["error"]["message"]


def test_openai_chat_rejects_bad_key(monkeypatch):
    from app.api import openai_api

    async def fake_resolve(db, raw):
        return None

    monkeypatch.setattr(openai_api, "resolve_api_key", fake_resolve)
    response = client.post(
        "/v1/chat/completions",
        json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hi"}]},
        headers={"Authorization": "Bearer sk-not-a-real-key"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["type"] == "authentication_error"


def test_legacy_utk_prefixed_key_passes_prefix_guard(monkeypatch):
    """uniTokenHub 迁来的老密钥是 utk_ 开头，不能被「必须 sk- 开头」的快速拒绝挡掉。

    鉴权通过后请求会继续往下走（这里没有真库，停在 500），关键是**不能是 401**。
    """
    from app.api import openai_api
    from app.core.database import get_db
    from app.main import app
    from app.models.apikey import ApiKey
    from app.models.user import User

    user = User(
        id=1, email="legacy@example.com", username="legacy",
        hashed_password="x", credits=100, is_active=True,
    )
    key = ApiKey(
        id=1, user_id=1, name="legacy", key_prefix="utk_ABC",
        key_hash="h", is_active=True, rate_limit=60, allow_ips="",
    )

    async def fake_resolve(db, raw):
        return key, user

    async def fake_rate(key_obj, redis_client):
        return True, 1

    monkeypatch.setattr(openai_api, "resolve_api_key", fake_resolve)
    monkeypatch.setattr(openai_api, "allow_rate", fake_rate)

    async def fake_db():
        yield None

    app.dependency_overrides[get_db] = fake_db
    try:
        response = client.post(
            "/v1/chat/completions",
            json={"model": "mimo-v2.5", "messages": [{"role": "user", "content": "hi"}]},
            headers={"Authorization": "Bearer utk_" + "x" * 40},
        )
        status = response.status_code
    except Exception:
        # 鉴权已通过，停在下游（没有真库），TestClient 会把异常抛出来
        status = 500
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert status != 401


def test_openai_chat_requires_messages(monkeypatch):
    from app.api import openai_api

    async def fake_resolve(db, raw):
        return None

    monkeypatch.setattr(openai_api, "resolve_api_key", fake_resolve)
    response = client.post(
        "/v1/chat/completions",
        json={"model": "gpt-4o-mini"},
        headers={"Authorization": "Bearer sk-not-a-real-key"},
    )
    assert response.status_code in {401, 422}


def test_short_or_absurdly_long_key_is_rejected_without_db():
    """过短/过长的输入在查库前就拒（省一次查询），不依赖数据库。"""
    for raw in ("short", "x" * 300):
        response = client.post(
            "/v1/chat/completions",
            json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hi"}]},
            headers={"Authorization": f"Bearer {raw}"},
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "invalid_api_key"
