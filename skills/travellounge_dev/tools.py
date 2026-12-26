"""Skill: travellounge_dev — Phase 3 Safe Branch-and-PR Code Bridge for Travel Lounge.

Pure Python stdlib. Enforces strict guardrails:
- Repo allowlist: web-app, admin-app, mobile-app, whatsapp-flight-addon
- Blocks reading/writing/staging any secret, .env*, access*, key, or backup path
- Refuses commits/pushes/writes on main or master (only aideven/* branches)
- HITL confirmation gate (respects AIDEVEN_CREATOR_OVERRIDE) + mau.db audit log
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AIDEVEN_ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = AIDEVEN_ROOT / "local_ai" / "mau.db"
ENV_PATH = AIDEVEN_ROOT / ".env"

ALLOWED_REPOS = {"web-app", "admin-app", "mobile-app", "whatsapp-flight-addon"}
PROTECTED_BRANCHES = {"main", "master", "production"}
DEFAULT_ECOSYSTEM_DIR = r"D:\WEB 2026\Travellounge\eco-travellounge.mu"

FORBIDDEN_NAME_PATTERNS = [
    re.compile(r"^\.env(\..+)?$", re.I),
    re.compile(r"^access(\..+)?$", re.I),
    re.compile(r"^\.dev\.vars(\..+)?$", re.I),
    re.compile(r"^cf_secrets.*\.json$", re.I),
    re.compile(r"^cloudflare-secrets.*\.json$", re.I),
    re.compile(r"\.(pem|key|cert|p12|p8|jks|keystore)$", re.I),
    re.compile(r"\.jsonl\.gz$", re.I),
    re.compile(r"\.sql\.gz$", re.I),
    re.compile(r"recovery.*\.txt$", re.I),
    re.compile(r"2fa", re.I),
]
FORBIDDEN_DIR_PARTS = {"backups", "auth_info_baileys", ".git", "node_modules", ".next", ".open-next", ".wrangler"}


def _read_env_var(name: str, default: str = "") -> str:
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if ENV_PATH.exists():
        try:
            for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(rf"^{re.escape(name)}\s*=\s*(.*)$", line.strip())
                if m:
                    raw = m.group(1).strip()
                    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
                        raw = raw[1:-1]
                    return raw.strip()
        except OSError:
            pass
    return default


def _creator_override_enabled() -> bool:
    return _read_env_var("AIDEVEN_CREATOR_OVERRIDE", "false").lower() in {"1", "true", "yes"}


def _ecosystem_dir() -> Path:
    return Path(_read_env_var("TL_ECOSYSTEM_DIR", DEFAULT_ECOSYSTEM_DIR)).resolve()


def _resolve_repo(repo: str) -> tuple[Path | None, str | None]:
    name = repo.strip()
    if name not in ALLOWED_REPOS:
        return None, f"Repo '{name}' is not allowed. Allowed: {sorted(ALLOWED_REPOS)}"
    repo_path = (_ecosystem_dir() / name).resolve()
    if not repo_path.exists() or not (repo_path / ".git").exists():
        return None, f"Git repo not found at {repo_path}"
    return repo_path, None


def _is_forbidden_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").lstrip("/")
    if not norm or ".." in norm.split("/"):
        return True
    parts = norm.split("/")
    for p in parts[:-1]:
        if p.lower() in FORBIDDEN_DIR_PARTS:
            return True
    base = parts[-1]
    if base.lower() in FORBIDDEN_DIR_PARTS:
        return True
    return any(pat.search(base) for pat in FORBIDDEN_NAME_PATTERNS)


def _run_cmd(args: list[str], cwd: Path, timeout: int = 120) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": f"Command timed out after {timeout}s"}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}


def _current_branch(repo_path: Path) -> str:
    res = _run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo_path, timeout=10)
    return res["stdout"] if res["returncode"] == 0 else ""


def _log_audit(tool: str, target_id: str, payload: dict[str, Any], status: str, summary: str) -> None:
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(DB_PATH))
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tl_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    tool TEXT NOT NULL,
                    target_id TEXT,
                    payload_json TEXT,
                    status TEXT NOT NULL,
                    response_summary TEXT
                )
                """
            )
            conn.execute(
                """
                INSERT INTO tl_audit_log (created_at, actor, tool, target_id, payload_json, status, response_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    "aiDeven",
                    tool,
                    target_id,
                    json.dumps(payload, ensure_ascii=False)[:4000],
                    status,
                    str(summary)[:1000],
                ),
            )
            conn.commit()
        finally:
            conn.close()
    except sqlite3.Error:
        pass


def _hitl_gate(tool: str, target_id: str, preview: dict[str, Any], confirmed: bool) -> dict[str, Any] | None:
    if confirmed or _creator_override_enabled():
        return None
    _log_audit(tool, target_id, preview, "HITL_REQUIRED", "Awaiting creator confirmation")
    return {
        "ok": False,
        "status": "CONFIRMATION_REQUIRED",
        "tool": tool,
        "target_id": target_id,
        "preview": preview,
        "message": "HITL guardrail active. Re-call with confirmed=True (or set AIDEVEN_CREATOR_OVERRIDE=true) to execute.",
    }


def tl_repo_status(repo: str) -> dict[str, Any]:
    """Inspect current git branch, status, and recent commits for a Travel Lounge repo."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None
    branch = _current_branch(repo_path)
    status = _run_cmd(["git", "status", "--short"], repo_path, timeout=15)
    log = _run_cmd(["git", "log", "-n", "5", "--oneline"], repo_path, timeout=15)
    return {
        "ok": True,
        "repo": repo,
        "path": str(repo_path),
        "branch": branch,
        "status_lines": status["stdout"].splitlines() if status["stdout"] else [],
        "recent_commits": log["stdout"].splitlines() if log["stdout"] else [],
    }


def tl_repo_start_branch(repo: str, task_slug: str) -> dict[str, Any]:
    """Create or switch to an isolated aideven/<task_slug> branch (never modifies main)."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None

    slug = re.sub(r"[^a-z0-9-]+", "-", task_slug.strip().lower()).strip("-")
    if not slug:
        return {"ok": False, "error": "Provide a valid task_slug (letters, digits, hyphens)."}
    branch_name = f"aideven/{slug}"

    exists = _run_cmd(["git", "rev-parse", "--verify", branch_name], repo_path, timeout=10)["returncode"] == 0
    cmd = ["git", "checkout", branch_name] if exists else ["git", "checkout", "-b", branch_name]
    res = _run_cmd(cmd, repo_path, timeout=15)
    ok = res["returncode"] == 0
    _log_audit("tl_repo_start_branch", f"{repo}:{branch_name}", {"repo": repo, "branch": branch_name}, "OK" if ok else "ERROR", res["stderr"] or res["stdout"])
    return {"ok": ok, "repo": repo, "branch": branch_name, "existed": exists, "error": res["stderr"] if not ok else None}


def tl_repo_read_file(repo: str, rel_path: str, start_line: int = 1, end_line: int = 200) -> dict[str, Any]:
    """Safely read a file inside a Travel Lounge repo (secret & backup paths are blocked)."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None

    if _is_forbidden_path(rel_path):
        return {"ok": False, "error": f"Blocked: '{rel_path}' is a protected/secret path."}
    target = (repo_path / rel_path).resolve()
    try:
        target.relative_to(repo_path)
    except ValueError:
        return {"ok": False, "error": "Path escapes repository root."}
    if not target.exists() or not target.is_file():
        return {"ok": False, "error": f"File not found: {rel_path}"}

    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    s = max(1, int(start_line or 1))
    e = min(len(lines), max(s, int(end_line or s + 199)))
    snippet = "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))
    return {"ok": True, "repo": repo, "rel_path": rel_path, "total_lines": len(lines), "range": f"{s}-{e}", "content": snippet}


def tl_repo_write_file(repo: str, rel_path: str, content: str, confirmed: bool = False) -> dict[str, Any]:
    """HITL Write: Write/update a file ONLY on an aideven/* branch (secret paths blocked)."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None

    if _is_forbidden_path(rel_path):
        return {"ok": False, "error": f"Blocked: '{rel_path}' is a protected/secret path."}
    branch = _current_branch(repo_path)
    if branch in PROTECTED_BRANCHES or not branch.startswith("aideven/"):
        return {
            "ok": False,
            "error": f"Refusing write on branch '{branch}'. Run tl_repo_start_branch('{repo}', '<task>') first to switch to an aideven/* branch.",
        }

    target = (repo_path / rel_path).resolve()
    try:
        target.relative_to(repo_path)
    except ValueError:
        return {"ok": False, "error": "Path escapes repository root."}

    preview = {"repo": repo, "branch": branch, "rel_path": rel_path, "bytes": len(content.encode("utf-8"))}
    gate = _hitl_gate("tl_repo_write_file", f"{repo}:{rel_path}", preview, confirmed)
    if gate:
        return gate

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _log_audit("tl_repo_write_file", f"{repo}:{rel_path}", preview, "OK", f"Wrote {preview['bytes']} bytes on {branch}")
    return {"ok": True, "repo": repo, "branch": branch, "rel_path": rel_path, "bytes": preview["bytes"]}


def tl_repo_diff(repo: str) -> dict[str, Any]:
    """Return git diff --stat and truncated diff preview for review before commit."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None
    stat = _run_cmd(["git", "diff", "--stat"], repo_path, timeout=15)
    diff = _run_cmd(["git", "diff"], repo_path, timeout=15)
    return {
        "ok": True,
        "repo": repo,
        "branch": _current_branch(repo_path),
        "stat": stat["stdout"],
        "diff_preview": diff["stdout"][:6000],
    }


def tl_repo_verify(repo: str) -> dict[str, Any]:
    """Run TypeScript check (if tsconfig.json exists) and build check for a Travel Lounge repo."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None

    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    checks: list[dict[str, Any]] = []

    if (repo_path / "tsconfig.json").exists():
        tsc = _run_cmd([npx_cmd, "tsc", "--noEmit"], repo_path, timeout=120)
        checks.append({"check": "tsc --noEmit", "ok": tsc["returncode"] == 0, "stderr": tsc["stderr"][:1500], "stdout": tsc["stdout"][:1500]})

    if repo in {"web-app", "admin-app"} and (repo_path / "package.json").exists():
        bld = _run_cmd([npm_cmd, "run", "build"], repo_path, timeout=180)
        checks.append({"check": "npm run build", "ok": bld["returncode"] == 0, "stderr": bld["stderr"][:1500], "stdout": bld["stdout"][-1500:]})

    return {"ok": all(c["ok"] for c in checks), "repo": repo, "branch": _current_branch(repo_path), "checks": checks}


def tl_repo_commit_and_push(repo: str, message: str, files_csv: str = "", confirmed: bool = False) -> dict[str, Any]:
    """HITL Write: Commit allowed files on an aideven/* branch and push to origin for PR review."""
    repo_path, err = _resolve_repo(repo)
    if err:
        return {"ok": False, "error": err}
    assert repo_path is not None

    branch = _current_branch(repo_path)
    if branch in PROTECTED_BRANCHES or not branch.startswith("aideven/"):
        return {"ok": False, "error": f"Refusing commit/push on protected branch '{branch}'. Only aideven/* branches allowed."}

    clean_msg = message.strip()
    if not clean_msg:
        return {"ok": False, "error": "Commit message is required."}

    raw_files = [f.strip() for f in files_csv.split(",") if f.strip()] if files_csv.strip() else []
    if not raw_files:
        st = _run_cmd(["git", "status", "--porcelain"], repo_path, timeout=15)
        for line in st["stdout"].splitlines():
            if len(line) > 3:
                raw_files.append(line[3:].strip().strip('"'))

    safe_files = [f for f in raw_files if not _is_forbidden_path(f)]
    blocked_files = [f for f in raw_files if _is_forbidden_path(f)]
    if blocked_files:
        return {"ok": False, "error": f"Refusing commit containing protected/secret files: {blocked_files}"}
    if not safe_files:
        return {"ok": False, "error": "No modified files to commit."}

    preview = {"repo": repo, "branch": branch, "message": clean_msg, "files": safe_files}
    gate = _hitl_gate("tl_repo_commit_and_push", f"{repo}:{branch}", preview, confirmed)
    if gate:
        return gate

    add_res = _run_cmd(["git", "add", "--", *safe_files], repo_path, timeout=20)
    if add_res["returncode"] != 0:
        _log_audit("tl_repo_commit_and_push", f"{repo}:{branch}", preview, "ERROR", add_res["stderr"])
        return {"ok": False, "error": add_res["stderr"]}

    commit_res = _run_cmd(["git", "commit", "-m", clean_msg], repo_path, timeout=30)
    if commit_res["returncode"] != 0:
        _log_audit("tl_repo_commit_and_push", f"{repo}:{branch}", preview, "ERROR", commit_res["stderr"] or commit_res["stdout"])
        return {"ok": False, "error": commit_res["stderr"] or commit_res["stdout"]}

    push_res = _run_cmd(["git", "push", "-u", "origin", branch], repo_path, timeout=60)
    ok = push_res["returncode"] == 0
    _log_audit("tl_repo_commit_and_push", f"{repo}:{branch}", preview, "OK" if ok else "ERROR", push_res["stderr"] or push_res["stdout"])
    return {
        "ok": ok,
        "repo": repo,
        "branch": branch,
        "committed_files": safe_files,
        "pr_hint": f"https://github.com/nivekneved/{repo}/compare/main...{branch}",
        "error": push_res["stderr"] if not ok else None,
    }


TOOLS = {
    "tl_repo_status": tl_repo_status,
    "tl_repo_start_branch": tl_repo_start_branch,
    "tl_repo_read_file": tl_repo_read_file,
    "tl_repo_write_file": tl_repo_write_file,
    "tl_repo_diff": tl_repo_diff,
    "tl_repo_verify": tl_repo_verify,
    "tl_repo_commit_and_push": tl_repo_commit_and_push,
}
