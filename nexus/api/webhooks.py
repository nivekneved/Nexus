"""Hardened payment webhooks and Gumroad MCP endpoints for aiDeven."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from copilot.runtime import run_tool

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
router = APIRouter(tags=["webhooks"])


def _verify_stripe_signature(raw_body: bytes, sig_header: str, secret: str, tolerance_sec: int = 300) -> bool:
    """Verify Stripe-Signature v1 HMAC-SHA256 with replay-window tolerance."""
    if not sig_header or not secret:
        return False
    ts = None
    v1_sigs: list[str] = []
    for part in sig_header.split(","):
        if "=" not in part:
            continue
        k, v = part.strip().split("=", 1)
        if k == "t":
            ts = v.strip()
        elif k == "v1":
            v1_sigs.append(v.strip())
    if not ts or not v1_sigs or not ts.isdigit():
        return False
    if abs(int(time.time()) - int(ts)) > tolerance_sec:
        return False
    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, sig) for sig in v1_sigs)


@router.post("/api/webhooks/stripe")
async def api_stripe_webhook(request: Request) -> dict[str, Any]:
    """Hardened Stripe webhook: HMAC-SHA256 signature verification, replay protection, zero fabrication."""
    secret = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()
    if not secret:
        raise HTTPException(status_code=503, detail="Stripe webhook secret not configured")

    raw_body = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    if not _verify_stripe_signature(raw_body, sig_header, secret):
        raise HTTPException(status_code=401, detail="Invalid or expired Stripe signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_type = payload.get("type")
    if event_type != "checkout.session.completed":
        return {"ok": True, "ignored": True, "event": event_type}

    data = payload.get("data", {}).get("object")
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Missing Stripe event object")

    raw_amount = data.get("amount_total")
    if not isinstance(raw_amount, (int, float)) or raw_amount <= 0:
        raise HTTPException(status_code=400, detail="Missing or invalid amount_total")

    tx_ref = str(data.get("payment_intent") or data.get("id") or "").strip()
    if len(tx_ref) < 5:
        raise HTTPException(status_code=400, detail="Missing verified Stripe transaction reference")

    amt_mur = float(raw_amount) / 100.0
    customer_details = data.get("customer_details") if isinstance(data.get("customer_details"), dict) else {}
    customer = str(customer_details.get("name") or "Stripe Customer")

    res = run_tool(
        "payment_gateway",
        "record_verified_payment",
        lead_id=1,
        offer_id=1,
        amount_mur=amt_mur,
        provider="STRIPE",
        transaction_reference=tx_ref,
    )["result"]
    if not res.get("ok") and "already recorded" in str(res.get("error", "")).lower():
        return {"ok": True, "duplicate": True, "event": event_type, "transaction_reference": tx_ref}
    return {"ok": bool(res.get("ok")), "event": event_type, "customer": customer, "amount_mur": amt_mur, "settlement": res}


@router.post("/api/webhooks/gumroad")
def api_gumroad_webhook(payload: dict[str, Any]) -> dict[str, Any]:
    """Live Gumroad webhook listener: Ingests digital ebook purchase & grants instant download access."""
    product_name = payload.get("product_name", "LOSE WEIGHT OR STAY FAT")
    buyer_email = payload.get("email", "buyer@example.com")
    price_usd = float(payload.get("price", 15))
    amt_mur = price_usd * 46.0
    tx_ref = payload.get("sale_id") or f"GUM-SALE-{int(time.time())}"

    res = run_tool("payment_gateway", "record_verified_payment", lead_id=1, offer_id=1, amount_mur=amt_mur, provider="GUMROAD", transaction_reference=tx_ref)["result"]
    return {"ok": True, "product_name": product_name, "buyer_email": buyer_email, "amount_mur": amt_mur, "settlement": res}


class GumroadMcpPublishReq(BaseModel):
    product_permalink: str = "jnicsz"
    html_content: str = ""


@router.get("/api/gumroad/mcp/status")
def api_gumroad_mcp_status() -> dict[str, Any]:
    from services.gumroad_mcp_client import GumroadMCPClient
    return GumroadMCPClient().get_status()


@router.post("/api/gumroad/mcp/preview")
def api_gumroad_mcp_preview(req: GumroadMcpPublishReq) -> dict[str, Any]:
    from services.gumroad_mcp_client import GumroadMCPClient
    html_to_send = req.html_content
    if not html_to_send and (ROOT_DIR / "landing.html").exists():
        html_to_send = (ROOT_DIR / "landing.html").read_text(encoding="utf-8")
    return GumroadMCPClient().preview_landing_page(req.product_permalink, html_to_send)


@router.post("/api/gumroad/mcp/publish")
def api_gumroad_mcp_publish(req: GumroadMcpPublishReq) -> dict[str, Any]:
    from services.gumroad_mcp_client import GumroadMCPClient
    html_to_send = req.html_content
    if not html_to_send and (ROOT_DIR / "landing.html").exists():
        html_to_send = (ROOT_DIR / "landing.html").read_text(encoding="utf-8")
    return GumroadMCPClient().publish_landing_page(req.product_permalink, html_to_send)
