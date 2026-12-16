import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"

skills = [d for d in SKILLS_DIR.iterdir() if d.is_dir()]
print(f"Found {len(skills)} skill directories under skills/:")

for s in sorted(skills):
    md_file = s / "SKILL.md"
    py_file = s / "tools.py"
    print(f"  - {s.name}: SKILL.md exists={md_file.exists()}, tools.py exists={py_file.exists()}")

    if py_file.exists():
        with open(py_file, 'r', encoding='utf-8') as f:
            code = f.read()
        import re
        funcs = re.findall(r'def (\w+)\(', code)
        funcs = [f for f in funcs if not f.startswith('_')]
        print(f"    Tools in {s.name}/tools.py: {funcs}")
