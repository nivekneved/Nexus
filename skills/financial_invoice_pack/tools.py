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

    safe_num = re.sub(r"[^A-Za-z0-9_.-]+", "_", inv_num)
    target = Path(output_pdf) if output_pdf else (OUTPUT_DIR / f"{safe_num}.pdf")
    pdf_path, pdf_url = _render_financial_document_pdf(
        "invoice",
        inv_num,
        client_name,
        "",
        due_date,
        items,
        subtotal,
        vat_amt,
        total_mur,
        target_path=target,
    )

    return {
        "ok": True,
        "invoice_number": inv_num,
        "client": client_name,
        "subtotal_mur": subtotal,
        "vat_mur": vat_amt,
        "total_mur": total_mur,
        "pdf_path": pdf_path,
        "pdf_url": pdf_url,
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

def _build_financial_header_html(
    doc_type: str,
    doc_number: str,
    client_name: str,
    client_email: str,
    due_date: str,
    has_logo: bool,
) -> str:
    """Build the document header and client/date metadata HTML tables."""
    title_map = {
        "quote": "QUOTATION & PROPOSAL",
        "invoice": "TAX INVOICE",
        "receipt": "PAYMENT RECEIPT",
        "statement_of_account": "STATEMENT OF ACCOUNT",
    }
    doc_title = title_map.get(doc_type, "FINANCIAL DOCUMENT")
    issue_str = time.strftime("%d %B %Y")
    due_str = due_date or time.strftime("%d %B %Y", time.localtime(time.time() + 14 * 86400))
    email_line = f"<br/><strong>Email:</strong> {html.escape(client_email)}" if client_email else ""
    from nexus.core.tenant_config import get_primary_issuer
    issuer = get_primary_issuer()
    logo_file = html.escape(str(issuer.get("logo_file") or "devenweb_logo.jpg"))
    logo_html = f"<img src='{logo_file}' style='width:46px;height:46px;' />" if has_logo else ""

    return f"""
    <table class="hdr-table">
      <colgroup><col style="width:12%" /><col style="width:50%" /><col style="width:38%" /></colgroup>
      <tr>
        <td>{logo_html}</td>
        <td>
          <div style="font-size:13pt;font-weight:bold;color:#0f172a;">{html.escape(str(issuer.get('name') or 'DevenWeb'))}</div>
          <div style="font-size:9.5pt;font-weight:bold;color:#b45309;">{html.escape(str(issuer.get('tagline') or ''))}</div>
          <div style="font-size:8.5pt;color:#475569;">{html.escape(str(issuer.get('sub') or ''))}<br/>{html.escape(str(issuer.get('contact') or ''))}</div>
        </td>
        <td style="text-align:right;">
          <div style="font-size:14pt;font-weight:bold;color:#0f172a;">{doc_title}</div>
          <div style="font-size:9pt;color:#475569;margin-top:3px;">Ref: <strong>{html.escape(doc_number)}</strong></div>
        </td>
      </tr>
    </table>

    <table class="meta-table">
      <colgroup><col style="width:55%" /><col style="width:45%" /></colgroup>
      <tr>
        <td>
          <strong>Prepared For:</strong><br/>
          {html.escape(client_name)}{email_line}
        </td>
        <td style="text-align:right;">
          <strong>Issue Date:</strong> {issue_str}<br/>
          <strong>Valid / Due Date:</strong> {html.escape(due_str)}<br/>
          <strong>Currency:</strong> MUR (Mauritian Rupee)
        </td>
      </tr>
    </table>
    """


def _build_financial_items_html(line_items: list[dict[str, Any]]) -> str:
    """Build the line-items table HTML with fixed column widths and wrapping."""
    items_rows = "".join(
        f"<tr>"
        f"<td style='width:8%;padding:7px 6px;border-bottom:1px solid #cbd5e1;vertical-align:top;color:#64748b;'>{idx}</td>"
        f"<td style='width:68%;padding:7px 6px;border-bottom:1px solid #cbd5e1;vertical-align:top;word-wrap:break-word;overflow-wrap:break-word;'>{html.escape(str(it.get('desc', '')))}</td>"
        f"<td style='width:24%;padding:7px 6px;border-bottom:1px solid #cbd5e1;vertical-align:top;text-align:right;white-space:nowrap;'>Rs {float(it.get('amount_mur', 0)):,.2f}</td>"
        f"</tr>"
        for idx, it in enumerate(line_items or [], 1)
    )
    return f"""
    <table class="items-table">
      <colgroup><col style="width:8%" /><col style="width:68%" /><col style="width:24%" /></colgroup>
      <thead>
        <tr>
          <th style="width:8%;">#</th>
          <th style="width:68%;">Description</th>
          <th style="width:24%;text-align:right;">Amount (MUR)</th>
        </tr>
      </thead>
      <tbody>{items_rows}</tbody>
    </table>
    """


def _build_financial_totals_html(subtotal: float, vat: float, total: float) -> str:
    """Build the totals summary and primary MCB settlement box HTML."""
    from nexus.core.tenant_config import get_settlement_line
    settlement_line = html.escape(get_settlement_line())
    return f"""
    <table class="tot-table">
      <colgroup><col style="width:60%" /><col style="width:20%" /><col style="width:20%" /></colgroup>
      <tr>
        <td></td>
        <td style="text-align:right;color:#475569;">Subtotal:</td>
        <td style="text-align:right;">Rs {subtotal:,.2f}</td>
      </tr>
      <tr>
        <td></td>
        <td style="text-align:right;color:#475569;">15% MRA VAT:</td>
        <td style="text-align:right;">Rs {vat:,.2f}</td>
      </tr>
      <tr>
        <td></td>
        <td style="text-align:right;font-weight:bold;font-size:11pt;color:#111827;border-top:1px solid #cbd5e1;padding-top:6px;">TOTAL:</td>
        <td style="text-align:right;font-weight:bold;font-size:11pt;color:#111827;border-top:1px solid #cbd5e1;padding-top:6px;white-space:nowrap;">Rs {total:,.2f}</td>
      </tr>
    </table>

    <div class="pay-box">
      <strong>MCB Settlement Details:</strong><br/>
      {settlement_line}
    </div>
    """


def _write_a4_pdf_from_html(doc_html: str, target: Path, brand_dir: Path) -> None:
    """Render HTML into an A4 Portrait PDF file at the target path."""
    import pymupdf

    archive = pymupdf.Archive(str(brand_dir)) if brand_dir.exists() else None
    story = pymupdf.Story(html=doc_html, archive=archive)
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


def _render_financial_document_pdf(
    doc_type: str,
    doc_number: str,
    client_name: str,
    client_email: str,
    due_date: str,
    line_items: list[dict[str, Any]],
    subtotal: float,
    vat: float,
    total: float,
    target_path: Path | None = None,
) -> tuple[str, str]:
    """Render a printable A4 Portrait PDF with fixed column widths and multi-line wrapping."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    brand_dir = ROOT_DIR / "output" / "brand"
    has_logo = (brand_dir / "devenweb_logo.jpg").exists()

    header_html = _build_financial_header_html(doc_type, doc_number, client_name, client_email, due_date, has_logo)
    items_html = _build_financial_items_html(line_items)
    totals_html = _build_financial_totals_html(subtotal, vat, total)

    doc_html = f"""
    <html>
    <head>
    <style>
      body {{ font-family: Helvetica, Arial, sans-serif; color: #1e293b; font-size: 10pt; margin: 0; padding: 0; }}
      table {{ width: 100%; table-layout: fixed; border-collapse: collapse; }}
      .hdr-table {{ border-bottom: 2px solid #0f172a; margin-bottom: 14px; }}
      .hdr-table td {{ padding: 0 0 10px 0; vertical-align: top; }}
      .meta-table {{ margin-bottom: 14px; background: #f8fafc; }}
      .meta-table td {{ padding: 8px 10px; vertical-align: top; font-size: 9.5pt; line-height: 1.45; }}
      .items-table th {{ background: #0f172a; color: #ffffff; padding: 7px 6px; font-size: 9pt; text-align: left; border: 1px solid #0f172a; }}
      .items-table td {{ border: 1px solid #cbd5e1; }}
      .tot-table {{ margin-top: 12px; }}
      .tot-table td {{ padding: 3px 6px; font-size: 10pt; }}
      .pay-box {{ margin-top: 18px; padding: 10px 12px; background: #f8fafc; border-left: 3px solid #475569; font-size: 9pt; line-height: 1.45; }}
    </style>
    </head>
    <body>
    {header_html}
    {items_html}
    {totals_html}
    </body>
    </html>
    """

    safe_num = re.sub(r"[^A-Za-z0-9_.-]+", "_", doc_number)
    target = target_path or (OUTPUT_DIR / f"{safe_num}.pdf")
    _write_a4_pdf_from_html(doc_html, target, brand_dir)
    return str(target), f"/output/invoices/{target.name}"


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

    pdf_path, pdf_url = _render_financial_document_pdf(
        clean_type, doc_num, client_name, client_email, due_date, line_items, subtotal, vat, total
    )

    return {
        "ok": True,
        "doc_type": clean_type,
        "doc_number": doc_num,
        "client_name": client_name,
        "subtotal_mur": subtotal,
        "vat_mur": vat,
        "total_mur": total,
        "pdf_path": pdf_path,
        "pdf_url": pdf_url,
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
        sql += " ORDER BY id DESC;"
        rows = conn.execute(sql, params).fetchall()
        for r in rows:
            d = dict(r)
            docs.append(d)

    return {"ok": True, "count": len(docs), "documents": docs}

def update_financial_document(
    doc_id: int,
    client_name: str,
    line_items: list[dict[str, Any]],
    apply_vat: bool = False,
    client_email: str = "",
    due_date: str = "",
    status: str = "",
    payment_ref: str = "",
    notes: str = "",
) -> dict[str, Any]:
    """Update an existing quote, invoice, receipt, or statement in financial_documents."""
    import sqlite3, json
    from pathlib import Path

    subtotal = sum(float(item.get("amount_mur", 0)) for item in line_items)
    vat = round(subtotal * 0.15, 2) if apply_vat else 0.0
    total = round(subtotal + vat, 2)
    db_path = Path(__file__).resolve().parent.parent.parent / "local_ai" / "mau.db"
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        existing = conn.execute("SELECT * FROM financial_documents WHERE id = ?", (int(doc_id),)).fetchone()
        if not existing:
            return {"ok": False, "error": f"Document id={doc_id} not found"}
        new_status = status.strip().lower() if status else existing["status"]
        conn.execute(
            """UPDATE financial_documents
               SET client_name = ?, client_email = ?, due_date = ?, line_items_json = ?,
                   subtotal_mur = ?, vat_mur = ?, total_mur = ?, status = ?, payment_ref = ?, notes = ?,
                   updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (
                client_name,
                client_email,
                due_date or existing["due_date"],
                json.dumps(line_items),
                subtotal,
                vat,
                total,
                new_status,
                payment_ref,
                notes,
                int(doc_id),
            ),
        )
        conn.commit()
        row = dict(conn.execute("SELECT * FROM financial_documents WHERE id = ?", (int(doc_id),)).fetchone())
    pdf_path, pdf_url = _render_financial_document_pdf(
        row.get("doc_type", "quote"),
        row.get("doc_number", f"DOC-{doc_id}"),
        row.get("client_name", client_name),
        row.get("client_email", client_email),
        row.get("due_date", due_date) or "",
        line_items,
        subtotal,
        vat,
        total,
    )
    return {"ok": True, **row, "pdf_path": pdf_path, "pdf_url": pdf_url}


def delete_financial_document(doc_id: int) -> dict[str, Any]:
    """Delete a financial document by id from financial_documents."""
    import sqlite3
    from pathlib import Path

    db_path = Path(__file__).resolve().parent.parent.parent / "local_ai" / "mau.db"
    with sqlite3.connect(str(db_path)) as conn:
        cur = conn.execute("DELETE FROM financial_documents WHERE id = ?", (int(doc_id),))
        conn.commit()
        if cur.rowcount == 0:
            return {"ok": False, "error": f"Document id={doc_id} not found"}
    return {"ok": True, "deleted_id": int(doc_id)}


from skills.payment_gateway.tools import get_revenue_metrics, record_verified_payment

TOOLS = {
    "generate_mra_vat_invoice_pdf": generate_mra_vat_invoice_pdf,
    "generate_mcb_juice_payment_link": generate_mcb_juice_payment_link,
    "create_financial_document": create_financial_document,
    "list_financial_documents": list_financial_documents,
    "update_financial_document": update_financial_document,
    "delete_financial_document": delete_financial_document,
    "record_verified_payment": record_verified_payment,
    "get_revenue_metrics": get_revenue_metrics,
}
