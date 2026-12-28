#!/usr/bin/env python3
"""
aiDeven Voice — Sovereign Mauritian Voice & Agentic AI (Backend)
----------------------------------------------------------------------------
Created in Mauritius by Karuna Deven Pawaray (English · Français · Kreol Morisien).
FastAPI + Uvicorn + SQLite FTS5 (`mau.db`, 36,524 companies + 2,166 Kreol entries) +
Watchdog `/ingest` Pipeline + Local Sovereign Voice + Zero Docker. Zero WSL2 required.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import re
import subprocess
import tempfile
import time
from contextlib import asynccontextmanager
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, AsyncGenerator, Callable, Literal
from urllib.parse import urlparse

import httpx
import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from watchdog.observers import Observer

try:
    from local_ai.helpers import (
        ALLOWED_HOSTS,
        CACHE_MAX,
        CACHE_TTL_S,
        FAST_MODEL,
        GREETING,
        HOST,
        INGEST_DIR,
        KEEP_ALIVE,
        MAX_TOOL_ITERS,
        NUM_CTX,
        NUM_PREDICT,
        OLLAMA_URL,
        OPENJARVIS_URL,
        PORT,
        RAG_MAX_CHARS,
        RAG_TOP_K,
        ROOT,
        TOOL_MODEL,
        VOICE_ID,
        _CACHE_LOCK,
        _HTTP,
        _IngestHandler,
        _QUERY_CACHE,
        _WAV_CACHE,
        _process_one,
        get_db,
        init_db,
        log,
        purge_duplicates,
        scan_ingest_dir,
        search_kb,
    )
except ImportError:
    from helpers import (
        ALLOWED_HOSTS,
        CACHE_MAX,
        CACHE_TTL_S,
        FAST_MODEL,
        GREETING,
        HOST,
        INGEST_DIR,
        KEEP_ALIVE,
        MAX_TOOL_ITERS,
        NUM_CTX,
        NUM_PREDICT,
        OLLAMA_URL,
        OPENJARVIS_URL,
        PORT,
        RAG_MAX_CHARS,
        RAG_TOP_K,
        ROOT,
        TOOL_MODEL,
        VOICE_ID,
        _CACHE_LOCK,
        _HTTP,
        _IngestHandler,
        _QUERY_CACHE,
        _WAV_CACHE,
        _process_one,
        get_db,
        init_db,
        log,
        purge_duplicates,
        scan_ingest_dir,
        search_kb,
    )

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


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
