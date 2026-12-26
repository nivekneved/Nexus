# 🇲🇺 aiDeven Voice — Sovereign Mauritian Voice & Directory Engine

Part of **aiDeven — The First 100% Mauritian-First Sovereign AI**, created in Mauritius by **Karuna Deven Pawaray**.

A **100% local, zero-Docker, zero-WSL2-required Mauritian AI voice & knowledge engine**:

```text
local_ai/
├── mau.db         # Single consolidated SQLite DB (6,070 entities, 11 products, 2,166 Kreol entries, 1,488 suppressed domains, FTS5)
├── app.py         # FastAPI + SQLite FTS5 + Watchdog /ingest + Local Voice + SSE streaming
├── index.html     # Zero-CDN Two-Way Voice & Chat UI (EN / FR / Kreol Morisien)
└── ingest/        # Drop folder (.pdf, .md, .txt, .csv, .json -> processed/ or failed/)
```

Mounted automatically inside **aiDeven** at **`http://127.0.0.1:8000/local-ai/`**.
