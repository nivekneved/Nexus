# aiDeven Memory MCP Sidecar (Minimal Ruflo Core, MIT)

Minimal working subset extracted from `ruvnet/ruflo` (MIT License retained in `LICENSE`):
- `bin/cli.js` + `v3/@claude-flow/cli/` (prebuilt `dist/` + `src/`, no optional plugins/Rust crates/duplicate `.claude` bloat)
- `.harness/mcp-policy.json` (tool allow/deny policy)
- `client.py` (Python HTTP JSON-RPC client with automatic local SQLite fallback)

Run `start_mcp.bat` (requires Node >= 20) to expose AgentDB/Memory MCP on `http://127.0.0.1:3100`.
