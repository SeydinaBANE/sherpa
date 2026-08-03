from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")

Sleeper = Callable[[float], Awaitable[None]]


async def retry_async(
    func: Callable[[], Awaitable[T]],
    *,
    attempts: int,
    base_delay: float,
    retry_on: tuple[type[BaseException], ...] = (Exception,),
    sleep: Sleeper = asyncio.sleep,
    jitter: float = 0.1,
) -> T:
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(attempts):
        try:
            return await func()
        except Exception as error:
            if not isinstance(error, retry_on) or attempt == attempts - 1:
                raise
            delay = base_delay * (2**attempt) + random.uniform(0, jitter)
            await sleep(delay)
    raise RuntimeError("unreachable")  # pragma: no cover
