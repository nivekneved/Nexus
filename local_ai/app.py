#!/usr/bin/env python3
"""
aiDeven Voice — Sovereign Mauritian Voice & Agentic AI (Single-File Backend)
----------------------------------------------------------------------------
Created in Mauritius by Karuna Deven Pawaray (English · Français · Kreol Morisien).
FastAPI + Uvicorn + SQLite FTS5 (`mau.db`, 36,524 companies + 2,166 Kreol entries) +
Watchdog `/ingest` Pipeline + Local Sovereign Voice + Zero Docker. Zero WSL2 required.
"""

from __future__ import annotations

import argparse
import asyncio
from contextlib import contextmanager
import csv
import hashlib
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, AsyncGenerator, Callable, Literal
from urllib.parse import urlparse

import httpx
import pymupdf
import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
log = logging.getLogger("mau_ai")

# ---------------------------------------------------------------------------
# 1. Environment-Driven Configuration (Zero Hardcoded Secrets/Thresholds)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("MAU_DB_PATH", str(ROOT / "mau.db")))
INGEST_DIR = Path(os.getenv("MAU_INGEST_DIR", str(ROOT / "ingest")))
PROCESSED_DIR = INGEST_DIR / "processed"
FAILED_DIR = INGEST_DIR / "failed"

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
FAST_MODEL = os.getenv("OLLAMA_FAST_MODEL", "qwen2.5:3b")
TOOL_MODEL = os.getenv("OLLAMA_TOOL_MODEL", "qwen2.5:3b")
KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "30m")
NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "4096"))
NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "768"))
RAG_TOP_K = int(os.getenv("MAU_RAG_TOP_K", "4"))
RAG_MAX_CHARS = int(os.getenv("MAU_RAG_MAX_CONTEXT_CHARS", "1800"))
MAX_TOOL_ITERS = int(os.getenv("MAU_TOOL_MAX_ITERATIONS", "4"))
CACHE_TTL_S = float(os.getenv("MAU_CACHE_TTL_SECONDS", "300"))
CACHE_MAX = int(os.getenv("MAU_CACHE_MAX_ENTRIES", "256"))
HOST = os.getenv("MAU_SERVER_HOST", "127.0.0.1")
PORT = int(os.getenv("MAU_SERVER_PORT", "5000"))
OPENJARVIS_URL = os.getenv("OPENJARVIS_URL", "http://127.0.0.1:8000").rstrip("/")
VOICE_ID = os.getenv("OPENJARVIS_VOICE_ID", "bm_george")
GREETING = os.getenv("MAU_GREETING", "Hello Boss")
ALLOWED_HOSTS = frozenset(
    h.strip().lower()
    for h in os.getenv(
        "MAU_ALLOWLISTED_API_HOSTS",
        "restcountries.com,apimall.mns.mu,defimedia.info,www.lemauricien.com,businessmauritius.org",
    ).split(",")
    if h.strip()
)
SUPPORTED_EXTS = {".txt", ".md", ".csv", ".json", ".jsonl", ".pdf"}

_QUERY_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_WAV_CACHE: dict[tuple[str, str], bytes] = {}
_CACHE_LOCK = threading.Lock()
_HTTP = httpx.AsyncClient(timeout=90.0)


# ---------------------------------------------------------------------------
# 2. SQLite Storage & Deterministic FTS5 Search (`mau.db`)
# ---------------------------------------------------------------------------
def get_db():
    @contextmanager
    def _ctx():
        conn = sqlite3.connect(str(DB_PATH), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA journal_mode=WAL;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()
    return _ctx()


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS entities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                legal_name TEXT NOT NULL, brn TEXT, vat_no TEXT,
                is_vat_active INTEGER NOT NULL DEFAULT 0,
                district TEXT, conglomerate TEXT, phones TEXT, domains TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_entities_brn ON entities(brn);
            CREATE INDEX IF NOT EXISTS idx_entities_cong ON entities(conglomerate);
            CREATE VIRTUAL TABLE IF NOT EXISTS entities_fts USING fts5(
                legal_name, brn, vat_no, district, conglomerate, content='entities', content_rowid='id'
            );
            CREATE TABLE IF NOT EXISTS docs (
                doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL, title TEXT NOT NULL,
                sha256 TEXT NOT NULL UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER NOT NULL REFERENCES docs(doc_id) ON DELETE CASCADE,
                chunk_idx INTEGER NOT NULL, content TEXT NOT NULL,
                chunk_sha256 TEXT NOT NULL UNIQUE, UNIQUE(doc_id, chunk_idx)
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                content, content='chunks', content_rowid='chunk_id'
            );
            CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
                INSERT INTO chunks_fts(rowid, content) VALUES (new.chunk_id, new.content);
            END;
            CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
                INSERT INTO chunks_fts(chunks_fts, rowid, content) VALUES('delete', old.chunk_id, old.content);
            END;
            """
        )


def _fts_query(raw: str) -> str:
    tokens = [t for t in re.findall(r"[A-Za-z0-9]{2,}", raw) if len(t) >= 2][:8]
    return " OR ".join(f'"{t}"' for t in tokens) if tokens else ""


def search_kb(query: str, top_k: int = RAG_TOP_K) -> list[dict[str, Any]]:
    fq = _fts_query(query)
    if not fq:
        return []
    fetch_k = max(top_k * 3, 9)
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT d.title, d.source, c.content, bm25(chunks_fts) AS rank
            FROM chunks_fts
            JOIN chunks c ON c.chunk_id = chunks_fts.rowid
            JOIN docs d ON d.doc_id = c.doc_id
            WHERE chunks_fts MATCH ?
            ORDER BY rank LIMIT ?;
            """,
            (fq, fetch_k),
        ).fetchall()
    candidates = [dict(r) for r in rows]
    if len(candidates) > 1:
        try:
            import sys
            parent_dir = str(ROOT.parent)
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
            from copilot.deven_mind import tfidf_cosine_similarity
            sims = tfidf_cosine_similarity(query, [c["content"] for c in candidates])
            for c, sim in zip(candidates, sims):
                c["semantic_score"] = sim
            candidates.sort(key=lambda c: c.get("semantic_score", 0.0), reverse=True)
        except Exception:
            pass
    return candidates[:top_k]


def purge_duplicates() -> dict[str, int]:
    with get_db() as conn:
        c1 = conn.execute(
            "DELETE FROM chunks WHERE chunk_id NOT IN (SELECT MIN(chunk_id) FROM chunks GROUP BY chunk_sha256);"
        ).rowcount
        c2 = conn.execute("DELETE FROM docs WHERE NOT EXISTS (SELECT 1 FROM chunks c WHERE c.doc_id = docs.doc_id);").rowcount
        conn.commit()
    return {"dup_chunks_removed": c1, "orphan_docs_removed": c2}


# ---------------------------------------------------------------------------
# 3. Watched `/ingest` Pipeline (Watchdog + Multi-Format + SHA-256 Upsert)
# ---------------------------------------------------------------------------
def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTS:
        raise ValueError(f"Unsupported extension '{ext}'")
    if ext == ".pdf":
        with pymupdf.open(str(path)) as doc:
            text = "\n".join(p.get_text("text") for p in doc).strip()
        if not text:
            raise ValueError("PDF has no extractable text")
        return text
    raw = path.read_text(encoding="utf-8", errors="strict")
    if not raw.strip():
        raise ValueError("Empty file")
    if ext == ".json":
        return json.dumps(json.loads(raw), ensure_ascii=False, indent=1)
    if ext == ".jsonl":
        return "\n".join(json.dumps(json.loads(ln), ensure_ascii=False) for ln in raw.splitlines() if ln.strip())
    if ext == ".csv":
        rows = [r for r in csv.reader(io.StringIO(raw)) if any(c.strip() for c in r)]
        if not rows:
            raise ValueError("Empty CSV")
        return "\n".join(" | ".join(c.strip() for c in r) for r in rows)
    return raw


def ingest_file(path: Path) -> dict[str, Any]:
    text = extract_text(path)
    clean = re.sub(r"\s+", " ", text).strip()
    chunks = [clean[i : i + 1200] for i in range(0, len(clean), 1050)]
    file_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    source = f"local://ingest/{path.name}"

    with get_db() as conn:
        existing = conn.execute("SELECT doc_id FROM docs WHERE sha256 = ?;", (file_hash,)).fetchone()
        if existing:
            return {"ok": True, "status": "skipped_duplicate", "filename": path.name, "doc_id": existing["doc_id"], "chunks": 0}
        stale = conn.execute("DELETE FROM docs WHERE source = ? AND sha256 <> ?;", (source, file_hash)).rowcount
        cur = conn.execute("INSERT INTO docs(source, title, sha256) VALUES (?,?,?);", (source, path.name, file_hash))
        doc_id = cur.lastrowid
        inserted = 0
        for idx, ch in enumerate(chunks):
            body = f"[File: {path.name}]\n{ch}"
            ch_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
            inserted += conn.execute(
                "INSERT OR IGNORE INTO chunks(doc_id, chunk_idx, content, chunk_sha256) VALUES (?,?,?,?);",
                (doc_id, idx, body, ch_hash),
            ).rowcount
        conn.commit()
    return {"ok": True, "status": "updated" if stale else "ingested", "filename": path.name, "doc_id": doc_id, "chunks": inserted}


def _process_one(p: Path) -> dict[str, Any] | None:
    if not p.is_file() or p.name.upper() == "README.TXT" or p.name.endswith(".error.log"):
        return None
    # Wait for write stability
    try:
        sz = p.stat().st_size
        time.sleep(0.15)
        if not p.exists() or p.stat().st_size != sz:
            time.sleep(0.2)
        if not p.exists():
            return None
    except OSError:
        return None

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FAILED_DIR.mkdir(parents=True, exist_ok=True)
    try:
        res = ingest_file(p)
        dest = PROCESSED_DIR / p.name
        if dest.exists():
            dest = PROCESSED_DIR / f"{p.stem}_{int(time.time())}{p.suffix}"
        shutil.move(str(p), str(dest))
        log.info("Ingest [%s] '%s' -> %s", res["status"], p.name, dest.name)
        return res
    except Exception as exc:
        dest = FAILED_DIR / p.name
        if dest.exists():
            dest = FAILED_DIR / f"{p.stem}_{int(time.time())}{p.suffix}"
        if p.exists():
            shutil.move(str(p), str(dest))
        (FAILED_DIR / f"{p.name}.error.log").write_text(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ')} ERROR: {exc}\n", encoding="utf-8")
        log.warning("Ingest FAILED '%s': %s", p.name, exc)
        return {"ok": False, "status": "failed", "filename": p.name, "error": str(exc)}


def scan_ingest_dir() -> list[dict[str, Any]]:
    INGEST_DIR.mkdir(parents=True, exist_ok=True)
    out: list[dict[str, Any]] = []
    for p in sorted(INGEST_DIR.iterdir()):
        r = _process_one(p)
        if r:
            out.append(r)
    return out


class _IngestHandler(FileSystemEventHandler):
    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            _process_one(Path(str(event.src_path)))

    def on_moved(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            _process_one(Path(str(event.dest_path)))


# ---------------------------------------------------------------------------
# 4. Strongly-Typed Pydantic Tool Registry & Autonomous ReAct Loop
# ---------------------------------------------------------------------------
class EntityQueryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["search", "conglomerate", "stats"]
    query: str = ""
    limit: int = Field(default=10, ge=1, le=25)


class TaxCalcIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["corporate_tax", "customs_cif"]
    turnover_mur: float = Field(default=0, ge=0)
    chargeable_income_mur: float = Field(default=0, ge=0)
    adjusted_book_profit_mur: float = Field(default=0, ge=0)
    sector: str = "general"
    cif_value_mur: float = Field(default=0, ge=0)
    customs_duty_pct: float = Field(default=0, ge=0, le=500)


class PublicApiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=8)


class IngestScanIn(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _tool_entities(args: EntityQueryIn) -> dict[str, Any]:
    with get_db() as conn:
        if args.mode == "stats":
            tot, vat = conn.execute("SELECT count(*), sum(is_vat_active) FROM entities;").fetchone()
            ch = conn.execute("SELECT count(*) FROM chunks;").fetchone()[0]
            return {"mode": "stats", "count": int(tot), "summary": f"Total Companies: {tot:,} | Active VAT: {int(vat or 0):,} | Chunks: {ch:,}", "records": []}
        if args.mode == "conglomerate":
            rows = conn.execute(
                "SELECT legal_name, brn, is_vat_active, district FROM entities WHERE upper(conglomerate)=upper(?) LIMIT ?;",
                (args.query.strip(), args.limit),
            ).fetchall()
            recs = [dict(r) for r in rows]
            return {"mode": "conglomerate", "count": len(recs), "summary": f"Found {len(recs)} entities in {args.query.upper()}.", "records": recs}
        term = args.query.strip()
        rows = conn.execute(
            "SELECT legal_name, brn, vat_no, is_vat_active, district FROM entities WHERE upper(brn)=upper(?) OR legal_name LIKE ? LIMIT ?;",
            (term, f"%{term}%", args.limit),
        ).fetchall()
        recs = [dict(r) for r in rows]
        return {"mode": "search", "count": len(recs), "summary": f"Matched {len(recs)} Mauritian companies for '{term}'.", "records": recs}


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _tool_tax(args: TaxCalcIn) -> dict[str, Any]:
    if args.kind == "customs_cif":
        cif = Decimal(str(args.cif_value_mur))
        duty = _q2(cif * Decimal(str(args.customs_duty_pct)) / Decimal("100"))
        vat = _q2((cif + duty) * Decimal("0.15"))
        tot = _q2(duty + vat)
        return {"kind": "customs_cif", "total_mur": float(tot), "breakdown": {"cif": str(cif), "duty": str(duty), "vat_15pct": str(vat), "landed_cost": str(_q2(cif + tot))}}
    turn, chg, book = Decimal(str(args.turnover_mur)), Decimal(str(args.chargeable_income_mur)), Decimal(str(args.adjusted_book_profit_mur))
    ct = _q2(chg * Decimal("0.15"))
    csr = _q2(chg * Decimal("0.02"))
    ccr = _q2(chg * Decimal("0.02")) if turn > Decimal("50000000") else Decimal("0.00")
    amt_floor = _q2(book * Decimal("0.10")) if args.sector.lower() in {"hotels", "hotel", "banking", "real estate", "telecom"} else Decimal("0.00")
    amt_topup = max(Decimal("0.00"), _q2(amt_floor - ct))
    total = _q2(ct + csr + ccr + amt_topup)
    return {"kind": "corporate_tax", "total_mur": float(total), "breakdown": {"ct_15pct": str(ct), "csr_2pct": str(csr), "ccr_2pct": str(ccr), "amt_topup": str(amt_topup), "total": str(total)}}


def _tool_api(args: PublicApiIn) -> dict[str, Any]:
    host = (urlparse(args.url).hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Host '{host}' is not in allowlisted hosts: {sorted(ALLOWED_HOSTS)}")
    with httpx.Client(timeout=10.0, follow_redirects=True) as c:
        r = c.get(args.url)
        return {"url": args.url, "status_code": r.status_code, "preview": r.text[:600]}


def _tool_ingest(_: IngestScanIn) -> dict[str, Any]:
    res = scan_ingest_dir()
    return {"processed_count": len(res), "results": res}


TOOLS: dict[str, tuple[str, type[BaseModel], Callable[[Any], dict[str, Any]]]] = {
    "query_mauritius_entities": ("Query 36,524 Mauritian companies in SQLite by search, conglomerate, or stats.", EntityQueryIn, _tool_entities),
    "calculate_mauritius_tax_duty": ("Exact Decimal Mauritius Corporate Tax (CT/CSR/CCR/AMT) or Customs CIF Duty+VAT.", TaxCalcIn, _tool_tax),
    "fetch_mauritius_public_api": ("Fetch JSON/RSS from allowlisted Mauritian public APIs.", PublicApiIn, _tool_api),
    "trigger_ingest_scan": ("Scan /ingest drop folder and index newly dropped files.", IngestScanIn, _tool_ingest),
}


def execute_tool(name: str, raw_args: dict[str, Any]) -> dict[str, Any]:
    t0 = time.perf_counter()
    if name not in TOOLS:
        return {"tool_name": name, "ok": False, "error": f"Unknown tool: {name}", "latency_ms": 0.0}
    _, model_cls, fn = TOOLS[name]
    try:
        parsed = model_cls.model_validate(raw_args)
        out = fn(parsed)
        ms = round((time.perf_counter() - t0) * 1000, 2)
        log.info("Tool OK: %s (%.2fms)", name, ms)
        return {"tool_name": name, "ok": True, "output": out, "error": "", "latency_ms": ms}
    except (ValidationError, Exception) as exc:
        ms = round((time.perf_counter() - t0) * 1000, 2)
        log.warning("Tool rejected/failed: %s -> %s", name, str(exc)[:140])
        return {"tool_name": name, "ok": False, "output": {}, "error": str(exc)[:200], "latency_ms": ms}


def ollama_tool_schemas() -> list[dict[str, Any]]:
    return [
        {"type": "function", "function": {"name": name, "description": desc, "parameters": cls.model_json_schema()}}
        for name, (desc, cls, _) in TOOLS.items()
    ]


async def run_agent_react(message: str, history: list[dict[str, str]], model: str = TOOL_MODEL, max_iters: int = MAX_TOOL_ITERS) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        import sys
        parent_dir = str(ROOT.parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)
        from copilot.deven_mind import build_local_system_prompt
        sys_prompt = (
            build_local_system_prompt(message, max_examples=2)
            + "\nCall tools for company lookups, VAT stats, tax/customs math, allowlisted APIs, or ingest scans. Handle ok=false gracefully without fabricating data."
        )
    except Exception:
        sys_prompt = "You are aiDeven, a Mauritian Executive AI agent. Call tools for company lookups, VAT stats, tax/customs math, allowlisted APIs, or ingest scans. Chain tools if multiple tasks are asked. Handle ok=false gracefully without fabricating data."

    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": sys_prompt}
    ]
    for h in history[-6:]:
        if h.get("role") in {"user", "assistant"} and h.get("content"):
            msgs.append({"role": h["role"], "content": str(h["content"])[:400]})
    msgs.append({"role": "user", "content": message})

    calls: list[dict[str, Any]] = []
    tools_payload = ollama_tool_schemas()
    for step in range(max_iters):
        r = await _HTTP.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": model, "stream": False, "think": False, "keep_alive": KEEP_ALIVE, "tools": tools_payload, "options": {"temperature": 0.2, "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT}, "messages": msgs},
        )
        r.raise_for_status()
        msg = r.json().get("message", {})
        tcs = msg.get("tool_calls") or []
        if not tcs:
            return {"answer": str(msg.get("content", "")).strip(), "tool_calls": calls, "iterations": step + 1, "hit_max": False, "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
        msgs.append(msg)
        for tc in tcs:
            fn = tc.get("function", {})
            t_name = str(fn.get("name", ""))
            args = fn.get("arguments", {})
            if isinstance(args, str):
                args = json.loads(args) if args.strip().startswith("{") else {}
            res = await asyncio.to_thread(execute_tool, t_name, args if isinstance(args, dict) else {})
            calls.append(res)
            msgs.append({"role": "tool", "name": t_name, "content": json.dumps(res, ensure_ascii=False)})

    r = await _HTTP.post(
        f"{OLLAMA_URL}/api/chat",
        json={"model": model, "stream": False, "think": False, "keep_alive": KEEP_ALIVE, "options": {"temperature": 0.1, "num_ctx": 2048, "num_predict": NUM_PREDICT}, "messages": msgs + [{"role": "user", "content": "Summarize verified tool results concisely."}]},
    )
    r.raise_for_status()
    return {"answer": str(r.json().get("message", {}).get("content", "")).strip(), "tool_calls": calls, "iterations": max_iters, "hit_max": True, "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}


# ---------------------------------------------------------------------------
# 5. Local Voice Synthesis (aiDeven Neural Voice if active, else Native Windows SAPI)
# ---------------------------------------------------------------------------
def _clean_tts(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"Source:\s*\S+|\*\*|[#`•_]", " ", text)).strip()[:800]


def _sapi_wav_sync(text: str) -> bytes:
    """Zero-dependency 100% offline Windows SAPI WAV synthesizer (~150ms)."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name
    try:
        safe = text.replace("'", "''")
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = 1; "
            f"$s.SetOutputToWaveFile('{wav_path}'); "
            f"$s.Speak('{safe}'); "
            "$s.Dispose();"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True, timeout=15)
        return Path(wav_path).read_bytes()
    finally:
        Path(wav_path).unlink(missing_ok=True)


async def synthesize_voice(text: str, voice_id: str = VOICE_ID) -> tuple[bytes, str]:
    clean = _clean_tts(text)
    if not clean:
        raise ValueError("Empty text")
    key = (voice_id, clean)
    with _CACHE_LOCK:
        if key in _WAV_CACHE:
            return _WAV_CACHE[key], "cache"
    engine = "windows-sapi-local"
    wav: bytes | None = None
    try:
        async with httpx.AsyncClient(timeout=8.0, limits=httpx.Limits(max_keepalive_connections=0)) as vc:
            r = await vc.post(f"{OPENJARVIS_URL}/v1/speech/synthesize", json={"text": clean, "voice_id": voice_id, "speed": 1.05})
            if r.status_code == 200 and len(r.content) > 1000:
                wav = r.content
                engine = f"aideven-neural-voice:{voice_id}"
    except Exception:
        pass
    if wav is None:
        wav = await asyncio.to_thread(_sapi_wav_sync, clean)
    with _CACHE_LOCK:
        if len(_WAV_CACHE) >= 64:
            _WAV_CACHE.pop(next(iter(_WAV_CACHE)))
        _WAV_CACHE[key] = wav
    return wav, engine


# ---------------------------------------------------------------------------
# 6. FastAPI App, Lifespan (Watchdog + Pre-Warm) & Unified Routes
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    scan_ingest_dir()
    observer = Observer()
    observer.schedule(_IngestHandler(), str(INGEST_DIR), recursive=False)
    observer.start()

    async def _warm() -> None:
        try:
            await _HTTP.post(
                f"{OLLAMA_URL}/api/chat",
                json={"model": FAST_MODEL, "stream": False, "keep_alive": KEEP_ALIVE, "options": {"num_predict": 1, "num_ctx": NUM_CTX}, "messages": [{"role": "user", "content": "hi"}]},
            )
            log.info("Pre-warmed local Ollama model: %s", FAST_MODEL)
        except Exception as exc:
            log.debug("Pre-warm skipped: %s", exc)

    asyncio.create_task(_warm())
    yield
    observer.stop()
    observer.join(timeout=3)
    await _HTTP.aclose()


app = FastAPI(title="aiDeven Local Voice & Directory Engine", lifespan=lifespan)


class ChatReq(BaseModel):
    message: str = Field(min_length=1)
    history: list[dict[str, str]] = Field(default_factory=list)
    model: str | None = None
    agent: bool = False
    instant: bool = True
    max_iterations: int = Field(default=MAX_TOOL_ITERS, ge=1, le=6)


class VoiceReq(BaseModel):
    text: str = Field(min_length=1)
    voice_id: str = VOICE_ID


@app.get("/", response_class=HTMLResponse)
async def home() -> str:
    return (ROOT / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
async def health() -> dict[str, Any]:
    with get_db() as conn:
        ents = conn.execute("SELECT count(*) FROM entities;").fetchone()[0]
        docs = conn.execute("SELECT count(*) FROM docs;").fetchone()[0]
    return {"ok": True, "greeting": GREETING, "fast_model": FAST_MODEL, "tool_model": TOOL_MODEL, "entities": ents, "docs": docs, "ingest_dir": str(INGEST_DIR)}


@app.get("/api/tools")
async def list_tools() -> dict[str, Any]:
    return {"tools": ollama_tool_schemas()}


@app.post("/api/voice/speak")
async def voice_speak(req: VoiceReq) -> Response:
    try:
        wav, engine = await synthesize_voice(req.text, req.voice_id)
        return Response(content=wav, media_type="audio/wav", headers={"X-Voice-Engine": engine})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)) -> JSONResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Empty filename")
    safe = Path(file.filename).name
    INGEST_DIR.mkdir(parents=True, exist_ok=True)
    dest = INGEST_DIR / safe
    dest.write_bytes(await file.read())
    res = await asyncio.to_thread(_process_one, dest)
    if not res or not res.get("ok"):
        return JSONResponse(res or {"ok": False, "error": "Ingest failed"}, status_code=400)
    return JSONResponse(res)


@app.post("/api/chat")
async def chat_sse(req: ChatReq) -> StreamingResponse:
    async def gen() -> AsyncGenerator[str, None]:
        t0 = time.perf_counter()
        if req.agent:
            run = await run_agent_react(req.message, req.history, model=req.model or TOOL_MODEL, max_iters=req.max_iterations)
            for tc in run["tool_calls"]:
                yield f"data: {json.dumps({'type': 'tool', 'tool_name': tc['tool_name'], 'ok': tc['ok'], 'latency_ms': tc['latency_ms']}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'token', 'text': run['answer']}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'mode': 'agent_react', 'ttft_ms': run['latency_ms'], 'latency_s': round(time.perf_counter() - t0, 3), 'tool_calls': run['tool_calls']}, ensure_ascii=False)}\n\n"
            return

        model = req.model or FAST_MODEL
        ckey = f"{model}|{req.instant}|{req.message.strip().lower()}"
        if not req.history:
            with _CACHE_LOCK:
                hit = _QUERY_CACHE.get(ckey)
            if hit and (time.time() - hit[0]) < CACHE_TTL_S:
                ttft = round((time.perf_counter() - t0) * 1000, 1)
                yield f"data: {json.dumps({'type': 'token', 'text': hit[1]['text']}, ensure_ascii=False)}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'mode': hit[1]['mode'], 'cache_hit': True, 'ttft_ms': ttft, 'latency_s': round(time.perf_counter() - t0, 4), 'citations': hit[1]['citations']}, ensure_ascii=False)}\n\n"
                return

        hits = await asyncio.to_thread(search_kb, req.message, RAG_TOP_K)
        citations = [{"rank": i + 1, "title": h["title"], "source": h["source"]} for i, h in enumerate(hits)]
        if req.instant and not req.history and hits and hits[0]["source"].startswith("local://ingest/"):
            body = hits[0]["content"].split("\n", 1)[-1].strip()
            ans = f"{body}\n\nSource: {hits[0]['title']}"
            ttft = round((time.perf_counter() - t0) * 1000, 1)
            with _CACHE_LOCK:
                _QUERY_CACHE[ckey] = (time.time(), {"text": ans, "mode": "instant_fts5", "citations": citations})
            yield f"data: {json.dumps({'type': 'token', 'text': ans}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'mode': 'instant_fts5', 'cache_hit': False, 'ttft_ms': ttft, 'latency_s': round(time.perf_counter() - t0, 3), 'citations': citations}, ensure_ascii=False)}\n\n"
            return

        ctx = "\n".join(h["content"][:320] for h in hits)[:RAG_MAX_CHARS]
        msgs = [{"role": "system", "content": "You are aiDeven, Karuna Deven Pawaray's sovereign Mauritian AI Chief of Staff (EN/FR/Kreol). Converse naturally, warmly, and concisely (2-4 short spoken sentences, no markdown). Use Context if relevant, otherwise answer conversationally."}]
        for h in req.history[-6:]:
            if h.get("role") in {"user", "assistant"} and h.get("content"):
                msgs.append({"role": h["role"], "content": str(h["content"])[:400]})
        user_content = f"{req.message}\n\n[Optional local context:\n{ctx}]" if ctx.strip() else req.message
        msgs.append({"role": "user", "content": user_content})

        full = ""
        ttft_ms: float | None = None
        try:
            async with _HTTP.stream(
                "POST",
                f"{OLLAMA_URL}/api/chat",
                json={"model": model, "stream": True, "think": False, "keep_alive": KEEP_ALIVE, "options": {"temperature": 0.1, "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT}, "messages": msgs},
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    obj = json.loads(line)
                    tok = obj.get("message", {}).get("content", "")
                    if tok:
                        if ttft_ms is None:
                            ttft_ms = round((time.perf_counter() - t0) * 1000, 1)
                        full += tok
                        yield f"data: {json.dumps({'type': 'token', 'text': tok}, ensure_ascii=False)}\n\n"
                    if obj.get("done"):
                        break
        except Exception as exc:
            log.warning("Ollama stream unavailable (%s); using KB/fallback reply.", exc)
            if hits:
                snippet = hits[0]["content"].split("\n", 1)[-1].strip()[:260]
                full = f"From your local knowledge base ({hits[0]['title']}): {snippet}"
            else:
                full = (
                    f"I heard you say: {req.message}. "
                    "Local Ollama is currently stopped, so start Ollama or switch to cloud/agent mode for full reasoning."
                )
            ttft_ms = round((time.perf_counter() - t0) * 1000, 1)
            yield f"data: {json.dumps({'type': 'token', 'text': full}, ensure_ascii=False)}\n\n"

        total_s = round(time.perf_counter() - t0, 3)
        log.info("SSE complete: model=%s ttft_ms=%s total_s=%s", model, ttft_ms, total_s)
        if not req.history and full:
            with _CACHE_LOCK:
                if len(_QUERY_CACHE) >= CACHE_MAX:
                    _QUERY_CACHE.pop(next(iter(_QUERY_CACHE)))
                _QUERY_CACHE[ckey] = (time.time(), {"text": full, "mode": f"ollama_{model}", "citations": citations})
        yield f"data: {json.dumps({'type': 'done', 'mode': f'ollama_{model}', 'cache_hit': False, 'ttft_ms': ttft_ms, 'latency_s': total_s, 'citations': citations}, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--greet", type=str, default=None, help="Speak greeting aloud and exit")
    ns = p.parse_args()
    if ns.greet:
        wav, eng = asyncio.run(synthesize_voice(ns.greet))
        print(f"[Voice:{eng}] {ns.greet} ({len(wav):,} bytes)")
        try:
            import winsound
            winsound.PlaySound(wav, winsound.SND_MEMORY)
        except Exception:
            pass
    else:
        uvicorn.run(app, host=HOST, port=PORT, log_level="info")
