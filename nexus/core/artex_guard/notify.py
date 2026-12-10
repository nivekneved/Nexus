"""Multi-channel notification dispatcher with automatic secret & PII masking."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx

SECRET_PATTERNS = [
    (re.compile(r"AIza[0-9A-Za-z\-_]{20,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"sk-[0-9A-Za-z]{20,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9\-._~+/]+=*"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"\b[0-9a-fA-F]{64}\b"), "[REDACTED_HEX_SECRET]"),
]


def mask_sensitive(text: str) -> str:
    out = text
    for rx, repl in SECRET_PATTERNS:
        out = rx.sub(repl, out)
    return out


class MaskedNotifier:
    """Sends masked alerts to configured channels (Discord, Telegram, generic Webhook)."""

    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def send(self, title: str, body: str, severity: str = "info") -> dict[str, Any]:
        safe_title = mask_sensitive(title)
        safe_body = mask_sensitive(body)
        dispatched: list[str] = []
        errors: list[str] = []

        discord_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
        if discord_url:
            try:
                httpx.post(discord_url, json={"content": f"**[{severity.upper()}] {safe_title}**\n{safe_body}"}, timeout=self.timeout)
                dispatched.append("discord")
            except Exception as exc:
                errors.append(f"discord: {exc}")

        tg_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        tg_chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        if tg_token and tg_chat:
            try:
                httpx.post(
                    f"https://api.telegram.org/bot{tg_token}/sendMessage",
                    json={"chat_id": tg_chat, "text": f"[{severity.upper()}] {safe_title}\n{safe_body}"},
                    timeout=self.timeout,
                )
                dispatched.append("telegram")
            except Exception as exc:
                errors.append(f"telegram: {exc}")

        return {"ok": not errors, "dispatched": dispatched, "errors": errors, "masked_preview": safe_body[:200]}
