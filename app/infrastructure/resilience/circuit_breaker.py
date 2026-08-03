from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from enum import IntEnum
from typing import TypeVar

from app.infrastructure.observability.metrics import BREAKER_STATE, BREAKER_TRIPS

T = TypeVar("T")


class CircuitState(IntEnum):
    CLOSED = 0
    HALF_OPEN = 1
    OPEN = 2


class CircuitBreakerOpenError(Exception):
    def __init__(self) -> None:
        super().__init__("Circuit breaker ouvert: appel rejeté.")


class CircuitBreaker:
    """Circuit breaker minimal et testable (horloge injectable)."""

    def __init__(
        self,
        failure_threshold: int = 5,
        reset_timeout: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
        name: str = "default",
    ) -> None:
        self._failure_threshold = failure_threshold
        self._reset_timeout = reset_timeout
        self._clock = clock
        self._name = name
        self._failures = 0
        self._opened_at: float | None = None
        self._state = CircuitState.CLOSED
        BREAKER_STATE.labels(name=name).set(self._state.value)

    @property
    def state(self) -> CircuitState:
        return self._state

    def _can_attempt(self) -> bool:
        if self._state is not CircuitState.OPEN:
            return True
        if self._opened_at is None:
            return True
        if self._clock() - self._opened_at >= self._reset_timeout:
            self._state = CircuitState.HALF_OPEN
            BREAKER_STATE.labels(name=self._name).set(self._state.value)
            return True
        return False

    def _on_success(self) -> None:
        self._failures = 0
        self._opened_at = None
        self._state = CircuitState.CLOSED
        BREAKER_STATE.labels(name=self._name).set(self._state.value)

    def _on_failure(self) -> None:
        self._failures += 1
        if self._state is CircuitState.HALF_OPEN or self._failures >= self._failure_threshold:
            self._state = CircuitState.OPEN
            self._opened_at = self._clock()
            BREAKER_STATE.labels(name=self._name).set(self._state.value)
            BREAKER_TRIPS.labels(name=self._name).inc()

    async def call(self, func: Callable[[], Awaitable[T]]) -> T:
        if not self._can_attempt():
            raise CircuitBreakerOpenError
        try:
            result = await func()
        except Exception:
            self._on_failure()
            raise
        self._on_success()
        return result
