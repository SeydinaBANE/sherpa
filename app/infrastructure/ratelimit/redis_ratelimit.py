from __future__ import annotations

import time
from typing import Protocol, cast

from app.infrastructure.observability.metrics import RATE_LIMIT_BLOCKED


class _RedisClient(Protocol):
    async def incr(self, name: str) -> int: ...

    async def expire(self, name: str, time: int) -> object: ...


class RedisFixedWindowRateLimiter:
    """Rate limiter distribué via Redis (compteur INCR + EXPIRE)."""

    def __init__(
        self,
        redis_url: str,
        limit: int,
        window_seconds: int,
        client: _RedisClient | None = None,
    ) -> None:
        self._redis_url = redis_url
        self._limit = limit
        self._window = window_seconds
        self._client = client

    def _get_redis(self) -> _RedisClient:
        if self._client is not None:
            return self._client
        from redis.asyncio import Redis

        self._client = cast(
            _RedisClient,
            Redis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_keepalive=True,
                retry_on_timeout=True,
                health_check_interval=30,
            ),
        )
        return self._client

    async def allow(self, identity: str) -> bool:
        r = self._get_redis()
        window = int(time.time() // self._window)
        key = f"ratelimit:{identity}:{window}"
        count = await r.incr(key)
        if count == 1:
            await r.expire(key, self._window + 1)
        if count > self._limit:
            RATE_LIMIT_BLOCKED.labels(limiter="redis_fixed_window").inc()
            return False
        return True
