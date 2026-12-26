#!/usr/bin/env python3
"""
aiDeven Quick-Start CLI
-----------------------
Test any of the 8 Executive Co-Pilot skills immediately from Windows PowerShell:
  python copilot/cli.py list
  python copilot/cli.py run bandwidth_guardian check_commitments
  python copilot/cli.py run advisory_engine filter_request --json '{"request":"Fix CSS padding"}'
  python copilot/cli.py chat "Audit my current capacity and draft a 48h IT audit offer" --provider ollama
  python copilot/cli.py mind
  python copilot/cli.py teach --situation "Client asks for hourly CSS work" --preferred "Offer fixed-scope audit" --tags "advisory,pricing"
  python copilot/cli.py audit "Dear Mr. Lee, would you share 2 minutes of advice?"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from copilot.deven_mind import audit_deven_alignment, load_preferences, record_preference
from copilot.runtime import (
    chat,
    chat_gemini,
    chat_ollama,
    discover_skills,
    is_sovereign_local_only,
    list_installed_ollama_models,
    resolve_best_ollama_model,
    run_tool,
)

def main() -> int:
    parser = argparse.ArgumentParser(prog="aideven", description="aiDeven Personal AI Executive Co-Pilot CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all modular skills and their tools")

    p_run = sub.add_parser("run", help="Run a skill tool directly (deterministic, local)")
    p_run.add_argument("skill", help="Skill name (e.g. bandwidth_guardian)")
    p_run.add_argument("tool", help="Tool function name")
    p_run.add_argument("--json", dest="json_args", default="{}", help="JSON dict of keyword arguments")

    p_chat = sub.add_parser("chat", help="Send an executive prompt to local Ollama (default) or Gemini Pro")
    p_chat.add_argument("prompt", help="Prompt text")
    p_chat.add_argument("--provider", choices=["ollama", "gemini", "auto"], default="ollama")
    p_chat.add_argument("--mode", choices=["fast", "smart"], default="smart", help="Local tier: fast (lightweight Qwen) or smart (qwen2.5:7b)")
    p_chat.add_argument("--model", default=None)

    sub.add_parser("mind", help="Show Deven Mind local-sovereignty status, Ollama models, and preference count")

    p_teach = sub.add_parser("teach", help="Record a new Deven decision/style preference for local few-shot learning")
    p_teach.add_argument("--situation", required=True, help="Context or scenario description")
    p_teach.add_argument("--preferred", required=True, help="Deven's preferred decision or response")
    p_teach.add_argument("--rejected", default="", help="Optional generic/undesired AI response to avoid")
    p_teach.add_argument("--principle", default="Founder Preference", help="Operating principle name")
    p_teach.add_argument("--tags", default="", help="Optional comma-separated tags")

    p_audit = sub.add_parser("audit", help="Audit text against Deven's voice and operating principles")
    p_audit.add_argument("text", help="Text to audit")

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
        if args.provider == "gemini":
            res = chat_gemini(args.prompt, model=args.model)
        elif args.provider == "auto":
            res = chat(args.prompt, provider=None, model=args.model, mode=args.mode)
        else:
            res = chat_ollama(args.prompt, model=args.model, mode=args.mode)
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
        return 0 if res.get("ok") else 1

    if args.cmd == "mind":
        installed = list_installed_ollama_models()
        status = {
            "sovereign_local_only": is_sovereign_local_only(),
            "installed_ollama_models": installed,
            "smart_model": resolve_best_ollama_model(mode="smart"),
            "fast_model": resolve_best_ollama_model(mode="fast"),
            "preferences_count": len(load_preferences()),
        }
        print(json.dumps(status, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "teach":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else None
        entry = record_preference(
            situation=args.situation,
            preferred=args.preferred,
            rejected=args.rejected,
            principle=args.principle,
            tags=tags,
        )
        print(json.dumps(entry, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "audit":
        res = audit_deven_alignment(args.text)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
