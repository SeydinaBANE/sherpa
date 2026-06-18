from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol, cast

from app.domain.exceptions import BudgetExceededError


class _RedisClient(Protocol):
    async def incrby(self, name: str, amount: int) -> int: ...

    async def expire(self, name: str, time: int) -> object: ...


class RedisDailyTokenBudget:
    """Budget token quotidien distribué via Redis (INCRBY + EXPIRE)."""

    def __init__(
        self,
        redis_url: str,
        daily_budget: int,
        client: _RedisClient | None = None,
    ) -> None:
        if daily_budget <= 0:
            raise ValueError("daily_budget must be positive")
        self._redis_url = redis_url
        self._daily_budget = daily_budget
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

    async def charge(self, tokens: int) -> None:
        r = self._get_redis()
        now = datetime.now(tz=UTC)
        key = f"budget:{now.strftime('%Y-%m-%d')}"
        count = await r.incrby(key, tokens)
        if count == tokens:
            await r.expire(key, 86_400)
        if count > self._daily_budget:
            raise BudgetExceededError(count, self._daily_budget)
