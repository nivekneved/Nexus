# 🇲🇺 Mau-AI — Ultra-Lean 4-File Local Sovereign Voice & Agentic AI

A **100% local, zero-Docker, zero-WSL2-required Mauritian AI** built in **4 core files** (~500 lines total):

```text
Mau-ai/
├── start.bat      # 1-click launcher: starts Ollama, greets "Hello Boss.", opens Voice UI
├── mau.db         # Single 5.8 MB SQLite DB (36,524 Mauritian companies + 603 KB docs + FTS5 + SHA-256 UNIQUE)
├── app.py         # FastAPI + Uvicorn: Pydantic ReAct tools, Watchdog /ingest, Local Voice, SSE streaming
├── index.html     # Zero-CDN Two-Way Voice & Chat UI (Mic, Hands-Free mode, Agent tools, File upload)
├── test_all.py    # Self-cleaning 25-point automated proof suite
└── ingest/        # Drop folder (.pdf, .md, .txt, .csv, .json, .jsonl -> processed/ or failed/)
```

## ⚡ Quick Start (Windows)
Double-click **[`start.bat`](start.bat)** (or run `.\start.bat`):
1. Ensures local Ollama (`127.0.0.1:11434`) is running.
2. Speaks **"Hello Boss. Mau-AI systems are online."** aloud using local voice (OpenJarvis Kokoro `bm_george` if active, or instant zero-dependency offline Windows SAPI).
3. Opens the **Two-Way Voice & Chat UI** at **http://127.0.0.1:5000**.

## 🧪 Run Automated Verification
```powershell
.\.venv\Scripts\python.exe test_all.py
```
