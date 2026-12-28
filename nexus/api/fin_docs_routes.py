"""
Financial Documents (Quotes, Invoices, Receipts), Overdue Chasers, Legal & Deals API Router.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from copilot.runtime import run_tool
from nexus.api.sites import is_domain_or_email_paused
from nexus.data.prospects_repo import list_domain_prospects

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

router = APIRouter(tags=["fin-docs-deals"])


class FinDocCreateReq(BaseModel):
    doc_type: str
    client_name: str
    line_items: list[dict[str, Any]]
    apply_vat: bool = False
    client_email: str = ""
    due_date: str = ""
    payment_ref: str = ""
    notes: str = ""


class FinDocUpdateReq(BaseModel):
    doc_id: int
    client_name: str
    line_items: list[dict[str, Any]]
    apply_vat: bool = False
    client_email: str = ""
    due_date: str = ""
    status: str = ""
    payment_ref: str = ""
    notes: str = ""


class FinDocDeleteReq(BaseModel):
    doc_id: int


class ChaserDraftReq(BaseModel):
    client_name: str
    amount_mur: float
    days_overdue: int = 7
    invoice_number: str = "INV-MU-2026-089"
    language: str = "en"


class AutopilotStartReq(BaseModel):
    batch_size: int = 10
    lang: str = "en"
    allow_generic_fallback: bool = True


class ContractReq(BaseModel):
    client_name: str
    contract_type: str
    setup_fee: float
    retainer_fee: float


@router.post("/api/fin-docs/create")
def create_fin_doc_api(req: FinDocCreateReq) -> dict[str, Any]:
    """Create a new Quote, Invoice, Receipt, or Statement of Account."""
    return run_tool(
        "financial_invoice_pack", "create_financial_document",
        doc_type=req.doc_type, client_name=req.client_name, line_items=req.line_items, apply_vat=req.apply_vat,
        client_email=req.client_email, due_date=req.due_date, payment_ref=req.payment_ref, notes=req.notes,
    )["result"]


@router.get("/api/fin-docs/list")
def list_fin_docs_api(doc_type: str = "", q: str = "") -> dict[str, Any]:
    """List all financial documents."""
    return run_tool("financial_invoice_pack", "list_financial_documents", doc_type=doc_type, q=q)["result"]


@router.post("/api/fin-docs/update")
def update_fin_doc_api(req: FinDocUpdateReq) -> dict[str, Any]:
    """Update an existing Quote or Invoice in financial_documents."""
    return run_tool(
        "financial_invoice_pack", "update_financial_document",
        doc_id=req.doc_id, client_name=req.client_name, line_items=req.line_items, apply_vat=req.apply_vat,
        client_email=req.client_email, due_date=req.due_date, status=req.status, payment_ref=req.payment_ref, notes=req.notes,
    )["result"]


@router.post("/api/fin-docs/delete")
def delete_fin_doc_api(req: FinDocDeleteReq) -> dict[str, Any]:
    """Delete a Quote or Invoice from financial_documents."""
    return run_tool("financial_invoice_pack", "delete_financial_document", doc_id=req.doc_id)["result"]


@router.post("/api/payments/chaser-draft")
def generate_chaser_draft_api(req: ChaserDraftReq) -> dict[str, Any]:
    """Generate a gallant, dignified overdue payment reminder (English/French)."""
    from nexus.core.tenant_config import get_juice_phone, get_operator_name

    phone = get_juice_phone()
    signer = get_operator_name() or "Accounts Team"
    juice_link = f"mcbjuice://pay?phone={phone}&amount={req.amount_mur}&ref={req.invoice_number}" if phone else ""
    juice_en = f"MCB Juice ({phone}, Ref: {req.invoice_number}) or " if phone else ""
    juice_fr = f"MCB Juice ({phone}, Réf : {req.invoice_number}) ou " if phone else ""

    if req.days_overdue <= 3:
        en_msg = f"Dear {req.client_name} Direction,\n\nI hope this message finds you well.\n\nThis is a courteous note to confirm whether Invoice #{req.invoice_number} (Rs {req.amount_mur:,.2f} MUR) has been scheduled for settlement on your end.\n\nFor your convenience, you may settle via {juice_en}bank transfer.\n\nRespectfully,\n{signer}"
        fr_msg = f"Monsieur/Madame {req.client_name},\n\nJ'espère que ce message vous trouve en bonne santé.\n\nJe me permets de vous rappeler avec courtoisie le règlement de la facture n° {req.invoice_number} d'un montant de Rs {req.amount_mur:,.2f} MUR.\n\nVous pouvez régler via {juice_fr}virement bancaire.\n\nRespectueusement,\n{signer}"
    elif req.days_overdue <= 14:
        en_msg = f"Dear {req.client_name} Direction,\n\nI hope you are having a productive week.\n\nFollowing up on Invoice #{req.invoice_number} (Rs {req.amount_mur:,.2f} MUR), our record shows payment is currently pending.\n\nWe continue to maintain your site SLA and backups without interruption. Kindly confirm when settlement can be expected this week.\n\nRespectfully,\n{signer}"
        fr_msg = f"Monsieur/Madame {req.client_name},\n\nSuite à notre facture n° {req.invoice_number} (Rs {req.amount_mur:,.2f} MUR), nos registres indiquent que le règlement est en attente.\n\nNous continuons d'assurer la maintenance et les sauvegardes de votre site sans interruption. Merci de me confirmer la date de règlement cette semaine.\n\nRespectueusement,\n{signer}"
    else:
        en_msg = f"Dear {req.client_name} Direction,\n\nI hope you are well.\n\nInvoice #{req.invoice_number} (Rs {req.amount_mur:,.2f} MUR) is now {req.days_overdue} days past due.\n\nTo maintain fiscal clarity while protecting our scheduling bandwidth, non-critical feature releases will pause until settlement is confirmed. Uptime and security monitoring remain 100% active.\n\nRespectfully,\n{signer}"
        fr_msg = f"Monsieur/Madame {req.client_name},\n\nLa facture n° {req.invoice_number} (Rs {req.amount_mur:,.2f} MUR) présente un retard de {req.days_overdue} jours.\n\nAfin de préserver notre organisation, les nouveaux développements sont suspendus jusqu'à confirmation du règlement. La surveillance de votre site reste pleinement active.\n\nRespectueusement,\n{signer}"

    return {
        "ok": True,
        "client_name": req.client_name,
        "days_overdue": req.days_overdue,
        "amount_mur": req.amount_mur,
        "invoice_number": req.invoice_number,
        "mcb_juice_link": juice_link,
        "draft_en": en_msg,
        "draft_fr": fr_msg,
    }


@router.post("/api/deals/send-email")
def send_deal_email(req: dict[str, Any]) -> dict[str, Any]:
    """Send an outreach email to a prospect (with pre-send Bounce & Deliverability Shield)."""
    from nexus.core.email_guard import suppress_email_or_domain, validate_outbound_email
    from nexus.server import tool_guard

    to_email = req.get("to") or req.get("email") or req.get("to_email") or ""
    subject = req.get("subject") or "Executive IT Advisory"
    body = req.get("body") or req.get("message") or ""

    paused, paused_site = is_domain_or_email_paused(to_email)
    if paused and paused_site:
        return {
            "ok": True,
            "status": "paused_client",
            "paused_client": True,
            "site_slug": paused_site.get("slug"),
            "reason": f"Halted: {paused_site.get('name')} is paused ({paused_site.get('pause_reason') or 'active incident'})",
        }

    eval_args = {"to": to_email, "subject": subject, "body": body}
    eval_res = tool_guard.evaluate("send_external_email", eval_args)
    if eval_res.get("status") in ("blocked", "pending_approval"):
        return {"ok": True, "status": "blocked", "queued_for_approval": True, "eval_res": eval_res}

    guard = validate_outbound_email(to_email, check_mx=True)
    if not guard.get("ok"):
        if "No deliverable MX" in guard.get("reason", ""):
            suppress_email_or_domain(to_email, kind="no_mx", reason=guard["reason"], source="send_deal_email")
        return {"ok": True, "status": "blocked_bounce", "blocked_bounce": True, "reason": guard.get("reason", "Invalid or blacklisted recipient domain")}

    res = run_tool("job_application_desk", "generate_application_package", job_title="Director", company_name="Prospect", recipient_email=to_email)
    return {"ok": True, "status": "sent", "to": to_email, "subject": subject, "mx_records": guard.get("mx_records", []), "result": res}


@router.get("/api/osint/email-health")
def api_osint_email_health() -> dict[str, Any]:
    """Return live email syntax, MX verification, synthetic quarantine, and suppression counts."""
    from nexus.core.email_guard import get_email_health_stats

    return get_email_health_stats()


@router.post("/api/osint/sanitize-dead-emails")
def api_sanitize_dead_emails() -> dict[str, Any]:
    """Clean malformed emails, quarantine synthetic rows, and import bounced targets into suppression."""
    from nexus.core.email_guard import sanitize_mau_db_emails

    return sanitize_mau_db_emails()


@router.get("/api/deals/prospects")
def get_deal_prospects(mode: str = "domains", limit: int = 25, q: str = "") -> dict[str, Any]:
    """Fetch warm lead prospects or local Mauritius directory company records."""
    if mode == "warm":
        return run_tool("target_intelligence", "list_warm_leads", query=q, limit=limit)["result"]
    prospects = list_domain_prospects(q=q, limit=limit)
    return {"ok": True, "count": len(prospects), "prospects": prospects}


@router.get("/api/deals/autopilot/status")
def get_autopilot_status() -> dict[str, Any]:
    """Fetch current status of the Outreach Autopilot daemon."""
    from nexus.server import outreach_autopilot

    return outreach_autopilot.status()


@router.post("/api/deals/autopilot/start")
def start_autopilot() -> dict[str, Any]:
    """Start the 24/7 Outreach Autopilot daemon."""
    from nexus.server import outreach_autopilot

    return outreach_autopilot.start()


@router.post("/api/deals/autopilot/stop")
def stop_autopilot() -> dict[str, Any]:
    """Stop the Outreach Autopilot daemon."""
    from nexus.server import outreach_autopilot

    return outreach_autopilot.stop()


@router.post("/api/deals/autopilot/run-now")
def api_autopilot_run_now(req: AutopilotStartReq) -> dict[str, Any]:
    from nexus.server import outreach_autopilot

    outreach_autopilot.batch_size = req.batch_size
    outreach_autopilot.lang = "fr" if req.lang.lower().startswith("fr") else "en"
    outreach_autopilot.allow_generic_fallback = req.allow_generic_fallback
    return outreach_autopilot.run_one_batch_async()


@router.post("/api/legal/generate-contract")
def api_generate_contract(req: ContractReq) -> dict[str, Any]:
    """1-Click Legal PDF Factory: Generates real Markdown contract files."""
    out_dir = ROOT_DIR / "output" / "contracts"
    out_dir.mkdir(parents=True, exist_ok=True)

    ts = time.strftime("%Y%m%d_%H%M%S")
    file_name = f"{req.contract_type.upper()}_{req.client_name.replace(' ', '_')}_{ts}.md"
    file_path = out_dir / file_name

    from nexus.core.tenant_config import get_operator_name

    signer = get_operator_name() or "Authorized Signatory"
    content = f"""# OFFICIAL LEGAL AGREEMENT
**Client:** {req.client_name}
**Agreement Type:** {req.contract_type.upper()}
**Date Generated:** {time.strftime('%Y-%m-%d')}
**Jurisdiction:** Republic of Mauritius & DPA 2017

## 1. Financial Terms
- **Setup Fee:** Rs {req.setup_fee:,.2f} MUR
- **Monthly SLA Retainer:** Rs {req.retainer_fee:,.2f} MUR

## 2. Confidentiality & Data Sovereignty
Both parties agree to strict non-disclosure and full compliance with the Data Protection Act 2017. All data remains the sovereign property of the Client.

## 3. Execution & Signatures
___________________________      ___________________________
{signer:<33}{req.client_name}
(Executive Architect)            (Authorized Signatory)
"""
    file_path.write_text(content, encoding="utf-8")

    return {"ok": True, "file_name": file_name, "file_path": str(file_path)}
