"""
Automated Local Backup & Disaster Recovery Manager for aiDeven.
Protects operator sovereignty by maintaining encrypted / timestamped local database backups.
"""
import os
from pathlib import Path
import shutil
import time
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
LOCAL_AI_DIR = ROOT_DIR / "local_ai"
DATA_DIR = ROOT_DIR / "nexus" / "data"
BACKUP_DIR = ROOT_DIR / "backups"

def create_system_backup(include_env: bool | None = None) -> Dict[str, Any]:
    """Create a timestamped backup of all local SQLite databases.

    Plaintext `.env` is excluded by default to avoid leaking secrets into backup folders.
    Pass `include_env=True` or set `AIDEVEN_BACKUP_INCLUDE_ENV=true` only when storing
    backups on an encrypted volume.
    """
    if include_env is None:
        include_env = os.getenv("AIDEVEN_BACKUP_INCLUDE_ENV", "false").strip().lower() in ("1", "true", "yes", "on")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    target_folder = BACKUP_DIR / f"backup_{ts}"
    target_folder.mkdir(parents=True, exist_ok=True)

    backed_up: List[str] = []

    # Single master SQLite database (all tables consolidated into local_ai/mau.db)
    db_sources = [
        LOCAL_AI_DIR / "mau.db",
    ]

    for src in db_sources:
        if src.exists():
            shutil.copy2(src, target_folder / src.name)
            backed_up.append(src.name)

    # Config files (opt-in only; never dump plaintext secrets by default)
    if include_env:
        env_file = ROOT_DIR / ".env"
        if env_file.exists():
            shutil.copy2(env_file, target_folder / ".env.backup")
            backed_up.append(".env.backup")

    return {
        "ok": True,
        "timestamp": ts,
        "backup_directory": str(target_folder),
        "backed_up_files": backed_up,
        "count": len(backed_up),
    }

def list_system_backups() -> Dict[str, Any]:
    """List all local backup snapshots."""
    if not BACKUP_DIR.exists():
        return {"ok": True, "count": 0, "backups": []}

    snapshots = []
    for d in sorted(BACKUP_DIR.glob("backup_*"), reverse=True):
        if d.is_dir():
            files = [f.name for f in d.iterdir()]
            size_bytes = sum(f.stat().st_size for f in d.iterdir() if f.is_file())
            snapshots.append({
                "folder": d.name,
                "created_at": d.name.replace("backup_", ""),
                "path": str(d),
                "file_count": len(files),
                "size_mb": round(size_bytes / (1024 * 1024), 2),
            })

    return {"ok": True, "count": len(snapshots), "backups": snapshots}

def restore_system_backup(folder_name: str) -> Dict[str, Any]:
    """Restore local system databases from a specific backup folder inside BACKUP_DIR."""
    if not folder_name or any(sep in folder_name for sep in ("/", "\\", "..")):
        return {"ok": False, "error": "Invalid backup folder name"}

    backup_root = BACKUP_DIR.resolve()
    target = (BACKUP_DIR / folder_name).resolve()
    if target.parent != backup_root or not target.exists() or not target.is_dir():
        return {"ok": False, "error": f"Backup folder not found: {folder_name}"}

    restored = []
    for f in target.iterdir():
        if f.name == ".env.backup":
            shutil.copy2(f, ROOT_DIR / ".env")
            restored.append(".env")
        elif f.name in ("aideven_core.db", "deal_room.db", "job_applications.db"):
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, DATA_DIR / f.name)
            restored.append(f.name)
        elif f.name == "mau.db":
            shutil.copy2(f, LOCAL_AI_DIR / f.name)
            restored.append(f.name)

    return {"ok": True, "folder": folder_name, "restored_files": restored}

if __name__ == "__main__":
    res = create_system_backup()
    print("Backup Result:", res)
