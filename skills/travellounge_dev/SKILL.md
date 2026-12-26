# Skill: `travellounge_dev` — Phase 3 Safe Branch-and-PR Code Bridge

Lets `aiDeven` safely inspect, branch, edit, verify (`tsc`/`build`), commit, and push **PR branches (`aideven/*`)** for the 4 Travel Lounge repositories without ever touching secrets or pushing directly to `main`.

## Optional `.env` Configuration
- `TL_ECOSYSTEM_DIR` (default: `D:\WEB 2026\Travellounge\eco-travellounge.mu`)
- `AIDEVEN_CREATOR_OVERRIDE` (`true` allows autonomous commit/push to `aideven/*`; `false` enforces `confirmed=True` HITL gate)

## Safety Guardrails
- **Repo Allowlist:** `web-app`, `admin-app`, `mobile-app`, `whatsapp-flight-addon` only.
- **Secret Blocklist:** Blocks reading, writing, or staging `.env*`, `access*`, `.dev.vars*`, `cf_secrets*.json`, `cloudflare-secrets*.json`, `*.pem`, `*.key`, `*.p12`, `*.p8`, `*.jsonl.gz`, `backups/`.
- **Branch Protection:** Refuses to commit or push on `main` or `master` — **only `aideven/*` branches**. Never force-pushes.
- **Audit Log:** Every write/commit/push logs to `tl_audit_log` inside `local_ai/mau.db`.

## Tools
1. `tl_repo_status(repo)` — Shows current branch, modified/untracked files, and recent 5 commits.
2. `tl_repo_start_branch(repo, task_slug)` — Creates and checks out `aideven/<task_slug>` from current clean HEAD (or switches to it if it already exists).
3. `tl_repo_read_file(repo, rel_path, start_line=1, end_line=200)` — Reads a source file safely (secret paths blocked).
4. `tl_repo_write_file(repo, rel_path, content, confirmed=False)` — Writes/updates a file on an `aideven/*` branch (blocks `main`, blocks secret paths, **HITL gated + audited**).
5. `tl_repo_verify(repo)` — Runs `npx tsc --noEmit` (if `tsconfig.json` exists) and `npm run build` (for `web-app` / `admin-app`).
6. `tl_repo_diff(repo)` — Returns `git diff --stat` and diff preview (truncates safely).
7. `tl_repo_commit_and_push(repo, message, files_csv="", confirmed=False)` — Stages allowed files on an `aideven/*` branch (never secrets, never `main`), commits, and pushes `origin aideven/...` for PR review. **HITL gated + audited.**
