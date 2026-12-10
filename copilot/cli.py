#!/usr/bin/env python3
"""
aiDeven Quick-Start CLI
-----------------------
Test any of the 8 Executive Co-Pilot skills immediately from Windows PowerShell:
  python copilot/cli.py list
  python copilot/cli.py run bandwidth_guardian check_commitments
  python copilot/cli.py run advisory_engine filter_request --json '{"request":"Fix CSS padding"}'
  python copilot/cli.py chat "Audit my current capacity and draft a 48h IT audit offer" --provider gemini
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from copilot.runtime import chat_gemini, chat_ollama, discover_skills, run_tool


def main() -> int:
    parser = argparse.ArgumentParser(prog="aideven", description="aiDeven Personal AI Executive Co-Pilot CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all 8 modular skills and their tools")

    p_run = sub.add_parser("run", help="Run a skill tool directly (deterministic, local)")
    p_run.add_argument("skill", help="Skill name (e.g. bandwidth_guardian)")
    p_run.add_argument("tool", help="Tool function name")
    p_run.add_argument("--json", dest="json_args", default="{}", help="JSON dict of keyword arguments")

    p_chat = sub.add_parser("chat", help="Send an executive prompt to Gemini Pro or local Ollama")
    p_chat.add_argument("prompt", help="Prompt text")
    p_chat.add_argument("--provider", choices=["gemini", "ollama"], default="gemini")
    p_chat.add_argument("--model", default=None)

    args = parser.parse_args()

    if args.cmd == "list":
        skills = discover_skills()
        for name, info in skills.items():
            print(f"\n[{name}] {info['summary']}")
            for t_name, fn in info["tools"].items():
                doc = (fn.__doc__ or "").strip().splitlines()[0] if fn.__doc__ else ""
                print(f"  - {t_name}: {doc}")
        return 0

    if args.cmd == "run":
        kwargs = json.loads(args.json_args)
        out = run_tool(args.skill, args.tool, **kwargs)
        print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
        return 0

    if args.cmd == "chat":
        res = chat_gemini(args.prompt, model=args.model) if args.provider == "gemini" else chat_ollama(args.prompt, model=args.model)
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
        return 0 if res.get("ok") else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
