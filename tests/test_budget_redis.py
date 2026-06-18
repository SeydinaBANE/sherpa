from __future__ import annotations

import pytest
from app.domain.exceptions import BudgetExceededError
from app.infrastructure.resilience.budget_redis import RedisDailyTokenBudget


class _FakeRedis:
    def __init__(self) -> None:
        self._store: dict[str, int] = {}

    async def incrby(self, name: str, amount: int) -> int:
        self._store[name] = self._store.get(name, 0) + amount
        return self._store[name]

    async def expire(self, name: str, time: int) -> None:
        return None


async def test_redis_budget_allows_up_to_limit() -> None:
    budget = RedisDailyTokenBudget(redis_url="redis://fake", daily_budget=100, client=_FakeRedis())
    await budget.charge(40)
    await budget.charge(30)
    with pytest.raises(BudgetExceededError):
        await budget.charge(40)


async def test_redis_budget_rejects_negative_budget() -> None:
    with pytest.raises(ValueError, match="daily_budget must be positive"):
        RedisDailyTokenBudget(redis_url="redis://fake", daily_budget=0)
