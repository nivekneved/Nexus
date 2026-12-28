"""Skill: code_quality_guardian — Executable Regression, Secret/XSS, Constraint & Doc-Drift Auditor.

Brings Addy Osmani agent-skills engineering discipline (constraint-driven-development,
security-and-hardening, documentation-and-adrs, and zero-regression gating) into
aiDeven as deterministic, zero-dependency Python tools.
"""

from __future__ import annotations

import importlib
from pathlib import Path
import py_compile
import re
import subprocess
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OpenAI/Sk Key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b")),
    ("GitHub Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)

_SUPPRESSION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ts-ignore", re.compile(r"@ts-ignore|@ts-nocheck")),
    ("eslint-disable", re.compile(r"eslint-disable")),
    ("type-ignore", re.compile(r"#\s*type:\s*ignore")),
    ("unittest-skip", re.compile(r"@unittest\.skip")),
)


def run_regression_gate(run_tests: bool = True) -> dict[str, Any]:
    """Compile all Python modules under copilot/, nexus/, skills/ and optionally run unittest."""
    py_files: list[Path] = []
    for folder in ("copilot", "nexus", "skills"):
        base = ROOT_DIR / folder
        if base.exists():
            py_files.extend(p for p in base.rglob("*.py") if "__pycache__" not in p.parts)

    compile_errors: list[dict[str, str]] = []
    for path in sorted(py_files):
        try:
            py_compile.compile(str(path), doraise=True)
        except Exception as exc:
            compile_errors.append({"file": str(path.relative_to(ROOT_DIR)), "error": str(exc)})

    test_result: dict[str, Any] = {"ran": False}
    if run_tests and not compile_errors:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        summary_line = ""
        for line in reversed((proc.stderr or proc.stdout or "").splitlines()):
            if line.strip():
                summary_line = line.strip()
                break
        test_result = {
            "ran": True,
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "summary": summary_line,
        }

    return {
        "ok": len(compile_errors) == 0 and (not run_tests or bool(test_result.get("ok"))),
        "compiled_files": len(py_files),
        "compile_errors": compile_errors,
        "tests": test_result,
    }


def scan_secret_and_xss_leaks(target_dir: str = "") -> dict[str, Any]:
    """Scan code files for hardcoded secret tokens and unguarded innerHTML/XSS sinks."""
    base = Path(target_dir) if target_dir else ROOT_DIR
    if not base.exists():
        return {"ok": False, "error": f"Target directory not found: {base}"}

    scan_exts = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".md"}
    skip_dirs = {".venv", "node_modules", "__pycache__", ".git", "backups", "output", "local_ai"}
    secret_hits: list[dict[str, Any]] = []
    xss_hits: list[dict[str, Any]] = []
    files_scanned = 0

    for path in base.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in scan_exts:
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name.startswith(".env"):
            continue
        files_scanned += 1
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue

        rel = str(path.relative_to(base))
        for idx, line in enumerate(lines, start=1):
            for label, pat in _SECRET_PATTERNS:
                if pat.search(line):
                    secret_hits.append({"file": rel, "line": idx, "type": label})
            if path.suffix.lower() in {".js", ".ts", ".tsx", ".jsx"}:
                if "dangerouslySetInnerHTML" in line and "sanitizeHtml" not in line:
                    xss_hits.append({"file": rel, "line": idx, "type": "unsanitized_dangerouslySetInnerHTML"})
            if path.suffix.lower() == ".py" and "code_quality_guardian" not in rel:
                if ".innerHTML =" in line and "escHtml" not in line:
                    xss_hits.append({"file": rel, "line": idx, "type": "inline_innerHTML"})

    return {
        "ok": len(secret_hits) == 0,
        "files_scanned": files_scanned,
        "secret_hits": secret_hits[:30],
        "xss_review_hits": xss_hits[:30],
    }


def check_doc_and_skill_drift() -> dict[str, Any]:
    """Verify runtime SKILL_NAMES have valid TOOLS and are documented in docs/SKILLS_CHEATSHEET.md."""
    from copilot.runtime import SKILL_NAMES, discover_skills

    cheatsheet = ROOT_DIR / "docs" / "SKILLS_CHEATSHEET.md"
    cheat_text = cheatsheet.read_text(encoding="utf-8", errors="ignore") if cheatsheet.exists() else ""

    missing_tools: list[str] = []
    undocumented: list[str] = []
    verified: list[dict[str, Any]] = []
    discovered = discover_skills()

    for name in SKILL_NAMES:
        info = discovered.get(name, {})
        tools = info.get("tools", {})
        if not isinstance(tools, dict) or not tools:
            missing_tools.append(name)
        else:
            verified.append({"skill": name, "tool_count": len(tools)})
        if cheat_text and f"`{name}`" not in cheat_text:
            undocumented.append(name)

    return {
        "ok": len(missing_tools) == 0 and len(undocumented) == 0,
        "registered_count": len(SKILL_NAMES),
        "verified": verified,
        "missing_tools": missing_tools,
        "undocumented_in_cheatsheet": undocumented,
    }


def audit_diff_constraints(target_dir: str = "") -> dict[str, Any]:
    """Check git diff (or working tree) for quality-bar suppressions like skipped tests or ignore pragmas."""
    base = Path(target_dir) if target_dir else ROOT_DIR
    if not (base / ".git").exists():
        return {"ok": True, "git_repo": False, "suppressions": [], "note": "No .git repository at target root."}

    proc = subprocess.run(
        ["git", "diff", "-U0"],
        cwd=str(base),
        capture_output=True,
        text=True,
        timeout=15,
    )
    hits: list[dict[str, Any]] = []
    current_file = ""
    for line in (proc.stdout or "").splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("+") and not line.startswith("+++"):
            for label, pat in _SUPPRESSION_PATTERNS:
                if pat.search(line):
                    hits.append({"file": current_file, "type": label, "line": line[1:].strip()[:120]})

    return {
        "ok": len(hits) == 0,
        "git_repo": True,
        "suppression_count": len(hits),
        "suppressions": hits[:30],
    }


def _read_all_static_js() -> tuple[str, list[Path]]:
    js_dir = ROOT_DIR / "nexus" / "static" / "js"
    files = sorted(js_dir.glob("*.js")) if js_dir.exists() else []
    addons_dir = ROOT_DIR / "addons"
    if addons_dir.exists():
        files.extend(sorted(addons_dir.glob("*/ui.js")))
    ordered = [p for p in files if p.name != "app.js"] + [p for p in files if p.name == "app.js"]
    return "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in ordered), ordered


def _read_all_static_html() -> str:
    index_html = ROOT_DIR / "nexus" / "static" / "index.html"
    parts = [index_html.read_text(encoding="utf-8", errors="ignore")] if index_html.exists() else []
    partials_dir = ROOT_DIR / "nexus" / "static" / "partials"
    if partials_dir.exists():
        for p in sorted(partials_dir.glob("*.html")):
            parts.append(p.read_text(encoding="utf-8", errors="ignore"))
    addons_dir = ROOT_DIR / "addons"
    if addons_dir.exists():
        for p in sorted(addons_dir.glob("*/ui.html")):
            parts.append(p.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


def audit_ui_ux_standards() -> dict[str, Any]:
    """Verify aiDeven UI/UX, file-size cap (<=700 lines), and on-demand performance invariants."""
    server_py = ROOT_DIR / "nexus" / "server.py"

    violations: list[str] = []
    js_text, js_files = _read_all_static_js()
    html_text = _read_all_static_html()
    srv_text = server_py.read_text(encoding="utf-8", errors="ignore") if server_py.exists() else ""

    if re.search(r"\.strip\(", js_text):
        violations.append("Found Python .strip() in static JS (must use .trim()).")

    if "setInterval(launchAiSwarmEmailHarvestBackground" in js_text:
        violations.append("Background email-harvest setInterval violates on-demand-only rule.")

    if re.search(r"setInterval\([^)]*(?:loadMorningBrief|loadInboundAiReplyList)", js_text, re.S):
        violations.append("Background brief/inbox setInterval violates on-demand-only rule.")

    if re.search(r"threading\.Thread\(target=_background_autosync_worker", srv_text):
        violations.append("_background_autosync_worker auto-start in server.py violates on-demand-only rule.")

    dom_boot_count = len(re.findall(r"addEventListener\(\s*['\"]DOMContentLoaded['\"]", js_text))
    if dom_boot_count > 1:
        violations.append(f"Found {dom_boot_count} DOMContentLoaded listeners in static JS (consolidate into single bootAiDevenApp()).")

    uptime_poll_count = len(re.findall(r"setInterval\([^)]*refreshOfflineSignal", js_text))
    if uptime_poll_count > 1:
        violations.append(f"Found {uptime_poll_count} refreshOfflineSignal setInterval calls in static JS (must be at most 1 guarded timer).")

    if js_files:
        import shutil as _shutil
        if _shutil.which("node"):
            for jf in js_files:
                proc = subprocess.run(
                    ["node", "-e", "const fs=require('fs'), vm=require('vm'); new vm.Script(fs.readFileSync(process.argv[1],'utf8'));", str(jf)],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if proc.returncode != 0:
                    violations.append(f"{jf.name} syntax error: {(proc.stderr or proc.stdout).strip()[:200]}")

    for folder in ("nexus", "copilot", "skills", "addons"):
        base = ROOT_DIR / folder
        if not base.exists():
            continue
        for ext in ("*.py", "*.js", "*.css", "*.html"):
            for fp in base.rglob(ext):
                if "__pycache__" in fp.parts:
                    continue
                line_count = len(fp.read_text(encoding="utf-8", errors="ignore").splitlines())
                if line_count > 700:
                    violations.append(f"{fp.relative_to(ROOT_DIR).as_posix()} has {line_count} lines (exceeds 700-line cap).")

    for required_id in ("ws-product-client-detail", "← Back"):
        if required_id not in html_text:
            violations.append(f"Missing '{required_id}' in index.html.")

    for required_js in ("pcdProdSearch", "pcdTxSearch", "pcdSaveProductRow", "pcdDeleteProductRow", "pcdSaveTxRow", "pcdDeleteTxRow", "initCollapsibleCards", "initClickableTableRows", "initResizableTables"):
        if required_js not in js_text:
            violations.append(f"Missing DataTable/CRUD symbol '{required_js}' in app.js.")

    # Enforce single-line card/table toolbars (both .card-head and inline search/filter bars above tables)
    for m in re.finditer(r'<div[^>]*class="[^"]*card-head[^"]*"[^>]*>', html_text):
        if "flex-wrap:wrap" in m.group(0).replace(" ", ""):
            violations.append("Found flex-wrap:wrap on .card-head (must stay on single horizontal line).")

    html_lines = html_text.splitlines()
    for idx, line in enumerate(html_lines, 1):
        if "flex-wrap:wrap" in line.replace(" ", "") and 'class="hero"' not in line:
            ctx = "\n".join(html_lines[idx - 1 : min(len(html_lines), idx + 12)])
            if ("<table" in ctx or "field-input" in ctx) and ("Search" in ctx or "Filter" in ctx):
                violations.append(f"Line {idx}: Found flex-wrap:wrap on card/table toolbar (must use flex-wrap:nowrap).")

    # Enforce consistent dark-pill Back button on every inside workspace section
    ws_sections = list(re.finditer(r'<section id="(ws-[^"]+)"', html_text))
    for idx, m in enumerate(ws_sections):
        ws_id = m.group(1)
        if ws_id in ("ws-overview", "ws-executive-briefing"):
            continue
        start = m.start()
        end = ws_sections[idx + 1].start() if idx + 1 < len(ws_sections) else len(html_text)
        block = html_text[start:end]
        if "← Back" not in block or "rgba(255,255,255,0.08)" not in block:
            violations.append(f"Workspace '{ws_id}' missing consistent dark-pill '← Back' button.")

    return {
        "ok": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
    }


def audit_html_js_integrity() -> dict[str, Any]:
    """Verify every onclick handler in static HTML exists in static JS and every showWorkspace target section exists."""
    html = _read_all_static_html()
    js, _ = _read_all_static_js()

    sections = set(re.findall(r'<section id="(ws-[^"]+)"', html))
    js_funcs = set(re.findall(r'(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\(', js))
    js_funcs |= set(re.findall(r'(?:window\.|const |let |var )([A-Za-z0-9_]+)\s*=\s*(?:async\s*)?\(', js))
    js_funcs |= set(re.findall(r'window\.([A-Za-z0-9_]+)\s*=\s*function', js))

    missing_fns = sorted(fn for fn in set(re.findall(r'onclick="([A-Za-z0-9_]+)\(', html)) if fn not in js_funcs)
    missing_ws = sorted(ws for ws in set(re.findall(r"showWorkspace\('([^']+)'", html + "\n" + js)) if ws not in sections)
    return {
        "ok": len(missing_fns) == 0 and len(missing_ws) == 0,
        "missing_fns": missing_fns,
        "missing_ws": missing_ws,
    }


TOOLS = {
    "run_regression_gate": run_regression_gate,
    "scan_secret_and_xss_leaks": scan_secret_and_xss_leaks,
    "check_doc_and_skill_drift": check_doc_and_skill_drift,
    "audit_diff_constraints": audit_diff_constraints,
    "audit_ui_ux_standards": audit_ui_ux_standards,
    "audit_html_js_integrity": audit_html_js_integrity,
}
