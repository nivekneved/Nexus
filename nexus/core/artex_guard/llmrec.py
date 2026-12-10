"""Lightweight JSONL audit recorder for LLM requests & responses."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .notify import mask_sensitive


class LLMRecorder:
    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path

    def record(self, provider: str, model: str, prompt: str, response: str, latency_ms: float, meta: dict[str, Any] | None = None) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": time.time(),
            "provider": provider,
            "model": model,
            "latency_ms": round(latency_ms, 2),
            "prompt_preview": mask_sensitive(prompt)[:400],
            "response_preview": mask_sensitive(response)[:600],
            "meta": meta or {},
        }
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
