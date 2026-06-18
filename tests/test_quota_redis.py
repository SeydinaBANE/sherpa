from __future__ import annotations

from app.infrastructure.ratelimit.quota_redis import RedisDailyRequestQuota


class _FakeRedis:
    def __init__(self) -> None:
        self._store: dict[str, int] = {}

    async def incr(self, name: str) -> int:
        self._store[name] = self._store.get(name, 0) + 1
        return self._store[name]

    async def expire(self, name: str, time: int) -> None:
        return None


async def test_redis_quota_allows_up_to_limit_then_blocks() -> None:
    quota = RedisDailyRequestQuota(redis_url="redis://fake", limit=2, client=_FakeRedis())
    assert await quota.allow("k") is True
    assert await quota.allow("k") is True
    assert await quota.allow("k") is False


async def test_redis_quota_isolates_identities() -> None:
    quota = RedisDailyRequestQuota(redis_url="redis://fake", limit=1, client=_FakeRedis())
    assert await quota.allow("a") is True
    assert await quota.allow("b") is True
    assert await quota.allow("a") is False
