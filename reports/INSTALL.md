# aiDeven — First-Run Installation & Operations Guide

> **Autonomous Sovereign Executive Command Center**  
> *Operated Locally on Windows 11 — Karuna Deven Pawaray*

---

## 1. System Requirements & Prerequisites
- **Operating System:** Windows 11 (64-bit).
- **Python Runtime:** Python 3.11+ (virtual environment at `.\.venv`).
- **RAM:** Minimum 16 GB RAM.
- **Port:** Local HTTP port `8000` (`http://127.0.0.1:8000`).

---

## 2. Fast First-Run Launch (Zero Configuration)
Double-click `start.bat` in the project root directory or run via PowerShell:

```powershell
.\start.bat
```

This automatically:
1. Activates the Python virtual environment (`.\.venv\Scripts\activate`).
2. Validates local SQLite databases (`aideven_core.db`, `mau.db`, `deal_room.db`).
3. Starts the Uvicorn ASGI server at `http://127.0.0.1:8000`.
4. Opens **aiDeven Command Center** in your default web browser.

---

## 3. Environment & Credentials Configuration
All local credentials, API keys, and operator preferences are stored securely in `.env`:

```env
FOUNDER_NAME='Karuna Deven Pawaray'
FOUNDER_WHATSAPP='+23058169420'
GEMINI_API_KEY='your_gemini_api_key_here'
EMAIL_USER='devenpawaray@gmail.com'
```

---

## 4. Local Database Backup & Recovery Procedure
To create an instant timestamped local backup of all core databases:

```powershell
.\.venv\Scripts\python.exe nexus/core/backup.py
```

Backups are saved to `.\backups\backup_YYYYMMDD_HHMMSS\`.

---

## 5. Security & Emergency Termination
- **Creator Override:** Toggle via sidebar button to pause or enable workflow friction.
- **Emergency Stop:** Click the Red **`KILL ALL`** button in the sidebar to immediately terminate all running background daemons and take the server offline.
