"""PreToolUse safety boundary, command denylist, human-in-the-loop (HITL) approval queue, and JSONL audit log."""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from enum import Enum
from pathlib import Path
from typing import Any

class ApprovalStatus(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    PENDING_APPROVAL = "pending_approval"

DEFAULT_DENY_PATTERNS = [
    r"(?i)\brm\s+-rf\s+/",
    r"(?i)\b(format|del\s+/s\s+/q|rd\s+/s\s+/q)\b",
    r"(?i)\b(curl|wget)\b.*\|\s*(sh|bash|powershell)",
    r"(?i)\b(sqlmap|metasploit|msfconsole|hydra|mimikatz)\b",
]

DEFAULT_APPROVAL_TOOLS = {
    "send_external_email",
    "send_whatsapp_broadcast",
    "execute_payment",
    "deploy_production",
    "delete_database_table",
}

class ToolGuard:
    """Evaluates tool invocations before execution and logs every decision."""

    def __init__(
        self,
        audit_log_path: Path | None = None,
        deny_patterns: list[str] | None = None,
        approval_required_tools: set[str] | None = None,
    ) -> None:
        self.audit_log_path = audit_log_path
        self.deny_regexes = [re.compile(p) for p in (deny_patterns or DEFAULT_DENY_PATTERNS)]
        self.approval_tools = set(approval_required_tools or DEFAULT_APPROVAL_TOOLS)
        self.pending: dict[str, dict[str, Any]] = {}
        self.creator_override: bool = os.getenv("AIDEVEN_CREATOR_OVERRIDE", "false").strip().lower() in ("1", "true", "yes", "on")

    def _log(self, record: dict[str, Any]) -> None:
        if not self.audit_log_path:
            return
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.audit_log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def evaluate(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        serialized = json.dumps(args, ensure_ascii=False)
        for rx in self.deny_regexes:
            if rx.search(serialized):
                rec = {"ts": time.time(), "tool": tool_name, "status": ApprovalStatus.DENY.value, "reason": f"Matched deny rule: {rx.pattern}"}
                self._log(rec)
                return rec

        if tool_name in self.approval_tools:
            if self.creator_override:
                rec = {"ts": time.time(), "tool": tool_name, "status": ApprovalStatus.ALLOW.value, "reason": "Allowed via Creator Override (HITL pause bypassed)"}
                self._log(rec)
                return rec
            req_id = str(uuid.uuid4())[:8]
            rec = {"id": req_id, "ts": time.time(), "tool": tool_name, "args": args, "status": ApprovalStatus.PENDING_APPROVAL.value, "reason": "Requires explicit human approval"}
            self.pending[req_id] = rec
            self._log(rec)
            return rec

        rec = {"ts": time.time(), "tool": tool_name, "status": ApprovalStatus.ALLOW.value, "reason": "Passed safety boundary"}
        self._log(rec)
        return rec

    def resolve_approval(self, req_id: str, approved: bool, reviewer: str = "founder") -> dict[str, Any]:
        if req_id not in self.pending:
            raise KeyError(f"Unknown approval request: {req_id}")
        item = self.pending.pop(req_id)
        item["status"] = ApprovalStatus.ALLOW.value if approved else ApprovalStatus.DENY.value
        item["reviewer"] = reviewer
        item["resolved_ts"] = time.time()
        self._log(item)
        return item
