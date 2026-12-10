@echo off
cd /d "%~dp0"
echo Starting aiDeven Ruflo Memory MCP Sidecar on 127.0.0.1:3100 ...
node bin\cli.js mcp start -t http -h 127.0.0.1 -p 3100 --tools memory,agentdb,hooks
