"""Shared configuration, SQLite FTS5 storage, and watched /ingest pipeline for local_ai."""

from __future__ import annotations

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
import threading
import time
from pathlib import Path
from typing import Any

import httpx
import pymupdf
from watchdog.events import FileSystemEvent, FileSystemEventHandler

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
