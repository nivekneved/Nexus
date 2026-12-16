import os
from pathlib import Path

root = Path(__file__).resolve().parent

keep_files = {
    ".env",
    ".env.example",
    ".gitignore",
    "SYSTEM_PROMPT.md",
    "USER_GUIDE.md",
    "README.md",
    "requirements.txt",
    "start.bat",
    "start.py",
    "The Human Operating Manual.pdf",
    "clean_root_directory.py",  # self
}

deleted_count = 0
deleted_size_kb = 0.0

for p in sorted(root.iterdir()):
    if p.is_file() and p.name not in keep_files:
        sz = p.stat().st_size / 1024
        deleted_size_kb += sz
        deleted_count += 1
        print(f"Removing temp script: {p.name:<40} ({sz:.2f} KB)")
        try:
            p.unlink()
        except Exception as exc:
            print(f"  Error unlinking {p.name}: {exc}")

print(f"\nSuccessfully cleaned {deleted_count} temporary files ({deleted_size_kb:.2f} KB freed)!")
