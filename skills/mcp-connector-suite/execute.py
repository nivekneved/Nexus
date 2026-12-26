def load_mcp_connectors() -> dict:
    return {
        "ok": True,
        "connectors": [
            {"name": "chrome-devtools", "type": "browser", "status": "active"},
            {"name": "postgresql-connector", "type": "database", "status": "active"},
            {"name": "resend-email-mcp", "type": "api", "status": "active"}
        ]
    }



TOOLS = {"load_mcp_connectors": load_mcp_connectors}
