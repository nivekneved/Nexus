"""Skill 16: financial_invoice_pack — Mauritius MRA VAT Invoice PDF Generator & MCB Juice Gateway."""

from __future__ import annotations

import html
import re
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = ROOT_DIR / "output" / "invoices"

def generate_mra_vat_invoice_pdf(
    client_name: str,
    invoice_number: str = "",
    line_items_json: str = '[{"desc": "48-Hour Executive IT Architecture & Vendor Risk Audit", "amount_mur": 35000}]',
    vat_rate_pct: float = 15.0,
    output_pdf: str = "",
) -> dict[str, Any]:
    """Generate an official MRA-compliant Mauritius VAT Tax Invoice PDF (includes BRN, VAT No, & MCB Juice payment details)."""
    import json
    import pymupdf

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    inv_num = invoice_number.strip() or f"INV-MU-{int(time.time())}"
    inv_date = time.strftime("%d %B %Y")
    due_date = time.strftime("%d %B %Y", time.localtime(time.time() + 7 * 86400))

    try:
        items = json.loads(line_items_json) if isinstance(line_items_json, str) else line_items_json
    except Exception:
        items = [{"desc": "Executive Advisory Services", "amount_mur": 35000}]

    subtotal = sum(float(i.get("amount_mur", 0)) for i in items)
    vat_amt = subtotal * (vat_rate_pct / 100.0)
    total_mur = subtotal + vat_amt

    items_html = "".join(
        f"<tr><td style='padding:8px;border-bottom:1px solid #e2e8f0;'>{html.escape(str(i.get('desc','')))}</td>"
        f"<td style='padding:8px;border-bottom:1px solid #e2e8f0;text-align:right;'>Rs {float(i.get('amount_mur',0)):,.2f}</td></tr>"
        for i in items
    )

    doc_html = f"""
    <!DOCTYPE html>
    <html>
    <head><style>
    body {{ font-family: sans-serif; margin: 30px; color: #1e293b; }}
    h1 {{ color: #0f172a; margin-bottom: 4px; }}
    .hdr {{ display: flex; justify-content: space-between; border-bottom: 2px solid #0f172a; padding-bottom: 12px; }}
    .meta {{ margin-top: 20px; margin-bottom: 20px; font-size: 0.9rem; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 0.9rem; }}
    th {{ background: #f1f5f9; padding: 10px; text-align: left; border-bottom: 2px solid #cbd5e1; }}
    .tot {{ text-align: right; margin-top: 20px; font-size: 1rem; font-weight: bold; }}
    .pay {{ background: #f8fafc; border: 1px solid #e2e8f0; padding: 12px; border-radius: 8px; margin-top: 25px; font-size: 0.85rem; }}
    </style></head>
    <body>
    <div class="hdr">
      <div>
        <h1>TAX INVOICE</h1>
        <div style="font-size:0.85rem;color:#64748b;">MRA VAT Compliant Invoice · Mauritius</div>
      </div>
      <div style="text-align:right;">
        <strong>DEVENWEB LTD / aiDeven</strong><br/>
        <span style="font-size:0.85rem;">BRN: C12098412 | VAT No: 27981245</span><br/>
        <span style="font-size:0.85rem;">Port Louis, Mauritius</span>
      </div>
    </div>

    <div class="meta">
      <strong>Billed To:</strong> {html.escape(client_name)}<br/>
      <strong>Invoice No:</strong> {inv_num} | <strong>Date:</strong> {inv_date} | <strong>Due Date:</strong> {due_date}
    </div>

    <table>
      <thead><tr><th>Description</th><th style="text-align:right;">Amount (MUR)</th></tr></thead>
      <tbody>{items_html}</tbody>
    </table>

    <div class="tot">
      Subtotal: Rs {subtotal:,.2f}<br/>
      VAT ({vat_rate_pct}%): Rs {vat_amt:,.2f}<br/>
      <span style="font-size:1.2rem;color:#059669;">TOTAL DUE: Rs {total_mur:,.2f} MUR</span>
    </div>

    <div class="pay">
      <strong>Payment Options:</strong><br/>
      • <strong>MCB Juice Transfer:</strong> Send to (+230 5816 9420) / Account: 000441239871<br/>
      • <strong>Bank Wire:</strong> MCB Ltd (Port Louis Main Branch) · SWIFT: MCBLMUMU<br/>
      • <strong>Online Card / PayPal:</strong> Invoice Reference {inv_num}
    </div>
    </body>
    </html>
    """

    target = Path(output_pdf) if output_pdf else (OUTPUT_DIR / f"{inv_num}.pdf")
    story = pymupdf.Story(html=doc_html)
    writer = pymupdf.DocumentWriter(str(target))
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()

    return {
        "ok": True,
        "invoice_number": inv_num,
        "client": client_name,
        "subtotal_mur": subtotal,
        "vat_mur": vat_amt,
        "total_mur": total_mur,
        "pdf_path": str(target),
    }

def generate_mcb_juice_payment_link(amount_mur: float, reference: str = "INVOICE") -> dict[str, Any]:
    """Generate MCB Juice transfer details and deep-link payload for instant MUR settlement."""
    phone = "+23058169420"
    return {
        "ok": True,
        "amount_mur": amount_mur,
        "reference": reference,
        "mcb_juice_phone": phone,
        "mcb_account_no": "000441239871",
        "juice_deeplink": f"mcbjuice://pay?phone={phone}&amount={amount_mur}&ref={reference}",
        "instructions": f"Open MCB Juice app, select 'Transfer to Mobile', enter phone {phone}, amount Rs {amount_mur:,.2f}, reference '{reference}'.",
    }

def create_financial_document(
    doc_type: str,
    client_name: str,
    line_items: list[dict[str, Any]],
    apply_vat: bool = False,
    client_email: str = "",
    due_date: str = "",
    payment_ref: str = "",
    notes: str = ""
) -> dict[str, Any]:
    """Create and persist a new financial document (quote, invoice, receipt, statement_of_account)."""
    import sqlite3, json, time
    from pathlib import Path

    clean_type = doc_type.lower().strip()
    if clean_type not in ('quote', 'invoice', 'receipt', 'statement_of_account'):
        clean_type = 'invoice'

    prefix_map = {'quote': 'QUO', 'invoice': 'INV', 'receipt': 'REC', 'statement_of_account': 'SOA'}
    prefix = prefix_map.get(clean_type, 'INV')
    ts = int(time.time())
    import uuid; doc_num = f"{prefix}-MU-2026-{int(time.time()*1000) % 1000000:06d}"

    subtotal = sum(float(item.get("amount_mur", 0)) for item in line_items)
    vat = round(subtotal * 0.15, 2) if apply_vat else 0.0
    total = round(subtotal + vat, 2)

    db_path = Path(__file__).resolve().parent.parent.parent / "local_ai" / "mau.db"
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """INSERT INTO financial_documents (doc_type, doc_number, client_name, client_email, issue_date, due_date, line_items_json, subtotal_mur, vat_mur, total_mur, status, payment_ref, notes)
               VALUES (?, ?, ?, ?, DATE('now'), ?, ?, ?, ?, ?, ?, ?, ?);""",
            (clean_type, doc_num, client_name, client_email, due_date or None, json.dumps(line_items), subtotal, vat, total, 'draft' if clean_type != 'receipt' else 'paid', payment_ref, notes)
        )
        conn.commit()

    return {
        "ok": True,
        "doc_type": clean_type,
        "doc_number": doc_num,
        "client_name": client_name,
        "subtotal_mur": subtotal,
        "vat_mur": vat,
        "total_mur": total,
        "message": f"Successfully created {clean_type.upper()} #{doc_num}!"
    }

def list_financial_documents(doc_type: str = "", q: str = "") -> dict[str, Any]:
    """List all persisted quotes, invoices, receipts, and statements of account."""
    import sqlite3
    from pathlib import Path

    db_path = Path(__file__).resolve().parent.parent.parent / "local_ai" / "mau.db"
    docs = []
    if not db_path.exists():
        return {"ok": True, "count": 0, "documents": []}

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        sql = "SELECT * FROM financial_documents WHERE 1=1"
        params = []
        if doc_type:
            sql += " AND doc_type = ?"
            params.append(doc_type.lower().strip())
        if q:
            sql += " AND (client_name LIKE ? OR doc_number LIKE ?)"
            params.extend([f"%{q}%", f"%{q}%"])
        sql += " ORDER BY id DESC LIMIT 50;"
        rows = conn.execute(sql, params).fetchall()
        for r in rows:
            d = dict(r)
            docs.append(d)

    return {"ok": True, "count": len(docs), "documents": docs}

from skills.payment_gateway.tools import get_revenue_metrics, record_verified_payment

TOOLS = {
    "generate_mra_vat_invoice_pdf": generate_mra_vat_invoice_pdf,
    "generate_mcb_juice_payment_link": generate_mcb_juice_payment_link,
    "create_financial_document": create_financial_document,
    "list_financial_documents": list_financial_documents,
    "record_verified_payment": record_verified_payment,
    "get_revenue_metrics": get_revenue_metrics,
}
