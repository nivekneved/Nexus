"""
Gumroad Anti-Gravity MCP (Model Context Protocol) Client & Integration Service
Endpoint: https://gumroad.com/antigravity/v1/mcp
"""

import json
import os
import urllib.request
from typing import Any, Dict, Optional

class GumroadMCPClient:
    def __init__(self, endpoint_url: str = "https://gumroad.com/antigravity/v1/mcp", access_token: Optional[str] = None):
        self.endpoint_url = endpoint_url
        self.access_token = access_token or os.environ.get("GUMROAD_ACCESS_TOKEN", "")

    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "aiDeven-Gumroad-MCP-Client/1.0"
        }
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    def call_mcp_method(self, method: str, params: Optional[Dict[str, Any]] = None, req_id: int = 1) -> Dict[str, Any]:
        """Call a JSON-RPC method on the Gumroad MCP Anti-Gravity endpoint."""
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
            "id": req_id
        }
        data_bytes = json.dumps(payload).encode("utf-8")
        headers = self._get_headers()
        req = urllib.request.Request(self.endpoint_url, data=data_bytes, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = response.read().decode("utf-8")
                return json.loads(res_body)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8") if e.fp else str(e)
            return {
                "ok": False,
                "error": f"HTTP {e.code}: {e.reason}",
                "detail": err_body,
                "endpoint": self.endpoint_url,
                "access_token_set": bool(self.access_token)
            }
        except Exception as ex:
            return {
                "ok": False,
                "error": str(ex),
                "endpoint": self.endpoint_url,
                "access_token_set": bool(self.access_token)
            }

    def preview_landing_page(self, product_permalink: str, html_content: str) -> Dict[str, Any]:
        """Preview sanitization and buy element check for custom landing page."""
        return self.call_mcp_method("gumroad.products.page.preview", {
            "product_id": product_permalink,
            "html": html_content
        })

    def publish_landing_page(self, product_permalink: str, html_content: str) -> Dict[str, Any]:
        """Publish custom landing page to Gumroad."""
        return self.call_mcp_method("gumroad.products.page.publish", {
            "product_id": product_permalink,
            "html": html_content
        })

    def get_status(self) -> Dict[str, Any]:
        """Inspect endpoint reachability and access token state."""
        return {
            "endpoint": self.endpoint_url,
            "access_token_set": bool(self.access_token),
            "instructions": "Set GUMROAD_ACCESS_TOKEN in .env for authenticated MCP publishing or authorize via IDE MCP settings."
        }
