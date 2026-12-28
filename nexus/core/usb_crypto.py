"""
Encrypted USB Bundle Export & Restore (#6)
------------------------------------------
Packages `mau.db` (safe online SQLite backup), `tenant_config.json`, and `.env`
into an authenticated Fernet-encrypted archive derived via PBKDF2-HMAC-SHA256
(390,000 iterations, random 16-byte salt). Never logs passphrases or secrets.
"""
from __future__ import annotations

import base64
from contextlib import closing
import io
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any
import zipfile

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from nexus.core.db_path import ROOT_DIR, get_mau_db_path

_MAGIC = b"AIDEVENC1"
_SALT_LEN = 16
_ITERATIONS = 390_000


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=_ITERATIONS,
    )
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


def export_encrypted_usb_bundle(
    passphrase: str,
    dest_path: str | Path,
    db_path: str | Path | None = None,
    include_files: list[str | Path] | None = None,
) -> dict[str, Any]:
    """Create an encrypted `.aidev.enc` backup bundle containing DB + config files."""
    if len(passphrase or "") < 8:
        return {"ok": False, "error": "Passphrase must be at least 8 characters."}

    target = Path(dest_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    src_db = Path(db_path) if db_path else get_mau_db_path()

    buf = io.BytesIO()
    packed: list[str] = []
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        if src_db.is_file():
            with tempfile.TemporaryDirectory() as tmp:
                snap = Path(tmp) / "mau.db"
                with closing(sqlite3.connect(str(src_db), timeout=30.0)) as s, closing(
                    sqlite3.connect(str(snap))
                ) as d:
                    s.backup(d)
                zf.write(snap, arcname="mau.db")
                packed.append("mau.db")

        extras = (
            [Path(p) for p in include_files]
            if include_files is not None
            else [ROOT_DIR / "tenant_config.json", ROOT_DIR / ".env"]
        )
        for fp in extras:
            if fp.is_file():
                zf.write(fp, arcname=fp.name)
                packed.append(fp.name)

    salt = os.urandom(_SALT_LEN)
    token = Fernet(_derive_key(passphrase, salt)).encrypt(buf.getvalue())
    target.write_bytes(_MAGIC + salt + token)
    return {"ok": True, "bundle_path": str(target), "size_bytes": target.stat().st_size, "files": packed}


def decrypt_usb_bundle(
    bundle_path: str | Path,
    passphrase: str,
    out_dir: str | Path,
) -> dict[str, Any]:
    """Decrypt and extract a `.aidev.enc` bundle into `out_dir`."""
    src = Path(bundle_path)
    if not src.is_file():
        return {"ok": False, "error": "Bundle file not found."}
    raw = src.read_bytes()
    if not raw.startswith(_MAGIC) or len(raw) <= len(_MAGIC) + _SALT_LEN:
        return {"ok": False, "error": "Invalid bundle header."}
    salt = raw[len(_MAGIC) : len(_MAGIC) + _SALT_LEN]
    token = raw[len(_MAGIC) + _SALT_LEN :]
    try:
        plain = Fernet(_derive_key(passphrase, salt)).decrypt(token)
    except InvalidToken:
        return {"ok": False, "error": "Invalid passphrase or corrupted bundle."}

    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(plain), mode="r") as zf:
        names = [n for n in zf.namelist() if ".." not in n and not n.startswith(("/", "\\"))]
        for n in names:
            zf.extract(n, path=dest)
    return {"ok": True, "out_dir": str(dest), "files": names}
