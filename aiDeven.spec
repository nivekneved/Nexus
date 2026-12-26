# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

a = Analysis(
    ['start.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('nexus/static', 'nexus/static'),
        ('copilot', 'copilot'),
        ('skills', 'skills'),
        ('local_ai', 'local_ai')
    ],
    hiddenimports=['uvicorn', 'fastapi', 'pydantic', 'sqlite3', 'jinja2', 'httpx'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='aiDeven',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='nexus/static/favicon.ico' if os.path.exists('nexus/static/favicon.ico') else None
)
