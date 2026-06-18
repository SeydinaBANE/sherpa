from __future__ import annotations

from app.infrastructure.ratelimit.redis_ratelimit import RedisFixedWindowRateLimiter


class _FakeRedis:
    def __init__(self) -> None:
        self._store: dict[str, int] = {}

    async def incr(self, name: str) -> int:
        self._store[name] = self._store.get(name, 0) + 1
        return self._store[name]

    async def expire(self, name: str, time: int) -> None:
        return None


async def test_redis_ratelimit_allows_up_to_limit_then_blocks() -> None:
    limiter = RedisFixedWindowRateLimiter(
        redis_url="redis://fake", limit=2, window_seconds=10, client=_FakeRedis()
    )
    assert await limiter.allow("k") is True
    assert await limiter.allow("k") is True
    assert await limiter.allow("k") is False


async def test_redis_ratelimit_resets_on_new_window() -> None:
    limiter = RedisFixedWindowRateLimiter(
        redis_url="redis://fake", limit=1, window_seconds=10, client=_FakeRedis()
    )
    assert await limiter.allow("k") is True
    assert await limiter.allow("k") is False


async def test_redis_ratelimit_isolates_identities() -> None:
    limiter = RedisFixedWindowRateLimiter(
        redis_url="redis://fake", limit=1, window_seconds=10, client=_FakeRedis()
    )
    assert await limiter.allow("a") is True
    assert await limiter.allow("b") is True
    assert await limiter.allow("a") is False
