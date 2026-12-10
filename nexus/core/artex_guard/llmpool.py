"""Multi-provider LLM failover chain, round-robin worker rotation, and circuit breaker."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class LLMProfile:
    name: str
    provider: str  # "gemini" | "ollama" | "openai"
    model: str
    base_url: str = ""
    api_key_env: str = ""
    max_failures: int = 3
    cooldown_seconds: float = 60.0
    _failures: int = field(default=0, init=False, repr=False)
    _open_until: float = field(default=0.0, init=False, repr=False)

    def is_available(self, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else now
        return t >= self._open_until

    def record_success(self) -> None:
        self._failures = 0
        self._open_until = 0.0

    def record_failure(self, now: float | None = None) -> None:
        self._failures += 1
        if self._failures >= self.max_failures:
            t = time.monotonic() if now is None else now
            self._open_until = t + self.cooldown_seconds


class LLMPool:
    """Thread-safe LLM provider pool with ordered failover OR round-robin rotation + circuit breaking."""

    def __init__(self, profiles: list[LLMProfile], rotate: bool = False) -> None:
        if not profiles:
            raise ValueError("LLMPool requires at least one LLMProfile")
        self.profiles = list(profiles)
        self.rotate = rotate
        self._cursor = 0
        self._lock = threading.Lock()

    def _ordered_candidates(self) -> list[LLMProfile]:
        with self._lock:
            n = len(self.profiles)
            start = self._cursor % n if self.rotate else 0
            if self.rotate:
                self._cursor = (self._cursor + 1) % n
            ordered = [self.profiles[(start + i) % n] for i in range(n)]
        now = time.monotonic()
        avail = [p for p in ordered if p.is_available(now)]
        return avail or ordered  # fallback to all if every circuit is open

    def execute(self, fn: Callable[[LLMProfile], Any]) -> tuple[LLMProfile, Any]:
        last_err: Exception | None = None
        for profile in self._ordered_candidates():
            try:
                result = fn(profile)
                profile.record_success()
                return profile, result
            except Exception as exc:
                profile.record_failure()
                last_err = exc
        raise RuntimeError(f"All LLM profiles failed. Last error: {last_err}") from last_err

    def status(self) -> list[dict[str, Any]]:
        now = time.monotonic()
        return [
            {
                "name": p.name,
                "provider": p.provider,
                "model": p.model,
                "available": p.is_available(now),
                "consecutive_failures": p._failures,
            }
            for p in self.profiles
        ]
