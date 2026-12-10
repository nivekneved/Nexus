"""Outbound HTTP rate-limiter (token bucket), concurrency cap, and 429/503 backoff governor."""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx


class EgressGovernor:
    """Protects external APIs and local bandwidth with token-bucket rate limiting and polite backoff."""

    def __init__(self, rate_per_sec: float = 5.0, max_concurrency: int = 4, max_retries: int = 3) -> None:
        self.rate = max(0.2, rate_per_sec)
        self.capacity = max(1.0, rate_per_sec * 2.0)
        self._tokens = self.capacity
        self._last = time.monotonic()
        self._sem = asyncio.Semaphore(max_concurrency)
        self._lock = asyncio.Lock()
        self.max_retries = max_retries

    async def _acquire_token(self) -> None:
        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = now - self._last
                self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
                self._last = now
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return
                wait = (1.0 - self._tokens) / self.rate
            await asyncio.sleep(wait)

    async def request(self, client: httpx.AsyncClient, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async with self._sem:
            for attempt in range(self.max_retries + 1):
                await self._acquire_token()
                resp = await client.request(method, url, **kwargs)
                if resp.status_code not in (429, 502, 503, 504) or attempt == self.max_retries:
                    return resp
                backoff = (2 ** attempt) + random.uniform(0.1, 0.5)
                await asyncio.sleep(backoff)
            raise RuntimeError("Unreachable")
