"""登录限流：超过阈值返回 True，Redis 异常时 fail-open。"""

import pytest

from app.core import rate_limit as rl


class FakeRedis:
    def __init__(self, values):
        self.values = values

    async def incr(self, key):
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]

    async def ttl(self, key):
        return 60

    async def expire(self, key, window):
        return True


@pytest.mark.asyncio
async def test_hit_limit(monkeypatch):
    values = {}
    monkeypatch.setattr(rl, "get_redis", lambda: FakeRedis(values))
    assert await rl.hit_limit("k", 3) is False
    assert await rl.hit_limit("k", 3) is False
    assert await rl.hit_limit("k", 3) is False
    assert await rl.hit_limit("k", 3) is True


@pytest.mark.asyncio
async def test_rate_limit_fails_open(monkeypatch):
    class Broken:
        def __getattr__(self, name):
            async def raise_error(*args, **kwargs):
                raise RuntimeError("redis down")
            return raise_error

    monkeypatch.setattr(rl, "get_redis", lambda: Broken())
    assert await rl.hit_limit("k", 1) is False
