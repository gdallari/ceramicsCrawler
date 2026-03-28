import asyncio
import time
from collections import defaultdict


class RateLimiter:
    """Per-domain async token-bucket rate limiter."""

    def __init__(self, default_delay: float = 2.0) -> None:
        self._delay = default_delay
        self._last_request: dict[str, float] = defaultdict(float)
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def acquire(self, domain: str) -> None:
        async with self._locks[domain]:
            elapsed = time.monotonic() - self._last_request[domain]
            if elapsed < self._delay:
                await asyncio.sleep(self._delay - elapsed)
            self._last_request[domain] = time.monotonic()
