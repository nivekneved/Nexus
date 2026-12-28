"""
Helper functions for /api/products/client-detail aggregation.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus.data import crm_repo

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def _matches_any_term(text: str, terms: list[str]) -> bool:
    """Return True if any search term appears case-insensitively in text."""
    if not terms:
        return False
    low = (text or "").lower()
    return any(t in low for t in terms)


def _load_product_row(
    _conn: Any,
    tables: set[str],
    pid: str,
    c_query: str,
    d_query: str,
) -> tuple[dict[str, Any] | None, str, str, list[str]]:
    """Load the primary product row and build normalized search terms."""
    primary_product = crm_repo.get_product_by_id(pid) if (pid and "products_catalog" in tables) else None
    if primary_product:
        if not c_query:
            c_query = (primary_product.get("client") or "").strip()
        if not d_query:
            d_query = (
                (primary_product.get("domain") or "")
                .strip()
                .lower()
                .replace("https://", "")
                .replace("http://", "")
                .split("/")[0]
            )

    terms: list[str] = []
    for raw in (c_query, primary_product.get("name") if primary_product else "", d_query, pid):
        val = (raw or "").strip()
        if val and len(val) >= 3:
            terms.append(val.lower())
    for t in list(terms):
        head = t.split("(")[0].split("—")[0].split(".")[0].strip()
        if head and len(head) >= 3 and head not in terms:
            terms.append(head)
    return primary_product, c_query, d_query, terms


def _load_client_entity(
    _conn: Any,
    tables: set[str],
    pid: str,
    c_query: str,
    terms: list[str],
) -> tuple[list[dict[str, Any]], dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]]]:
    """Load matching products, site info, site incidents, and CRM entities."""
    products: list[dict[str, Any]] = []
    if "products_catalog" in tables:
        for d in crm_repo.list_products_catalog():
            if (
                d.get("id") == pid
                or (c_query and (d.get("client") or "").strip().lower() == c_query.lower())
                or _matches_any_term(f"{d.get('name')} {d.get('client')} {d.get('domain')}", terms)
            ):
                products.append(d)

    site_info = None
    site_incidents: list[dict[str, Any]] = []
    if "client_sites" in tables:
        for d in crm_repo.list_client_sites():
            if _matches_any_term(f"{d.get('slug')} {d.get('name')} {d.get('domain')}", terms):
                site_info = d
                break
    if site_info and "site_incidents" in tables:
        site_incidents = crm_repo.list_site_incidents_by_slug(site_info["slug"], limit=15)

    crm_entities: list[dict[str, Any]] = []
    if "entities" in tables and terms:
        seen_eids: set[int] = set()
        for term in terms:
            if len(term) < 4:
                continue
            for d_ent in crm_repo.search_entities_by_term(term, limit=5):
                if d_ent["id"] not in seen_eids:
                    seen_eids.add(d_ent["id"])
                    crm_entities.append(d_ent)
            if len(crm_entities) >= 5:
                break

    return products, site_info, site_incidents, crm_entities


def _load_client_transactions(
    _conn: Any,
    tables: set[str],
    terms: list[str],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """Load matching ledger transactions, payments, financial docs, WhatsApp, and emails."""
    transactions = [
        d for d in (crm_repo.list_transactions_ledger() if "transactions_ledger" in tables else [])
        if _matches_any_term(f"{d.get('client_name')} {d.get('description')} {d.get('tx_ref')}", terms)
    ]
    payments_rows = [
        d for d in (crm_repo.list_payments(200) if "payments" in tables else [])
        if _matches_any_term(" ".join(str(v) for v in d.values() if v is not None), terms)
    ]
    financial_docs = [
        d for d in (crm_repo.list_financial_documents(100) if "financial_documents" in tables else [])
        if _matches_any_term(f"{d.get('client_name')} {d.get('doc_number')} {d.get('items_json', '')}", terms)
    ]
    wa_interactions = [
        d for d in (crm_repo.list_recent_whatsapp_messages(300) if "whatsapp_messages" in tables else [])
        if _matches_any_term(f"{d.get('chat_name')} {d.get('sender_name')} {d.get('body')}", terms)
    ]
    email_interactions = [
        d for d in (crm_repo.list_recent_messages(200) if "messages" in tables else [])
        if _matches_any_term(
            f"{d.get('sender_label')} {d.get('client_email')} {d.get('subject')} {d.get('preview')}",
            terms,
        )
    ]
    return transactions, payments_rows, financial_docs, wa_interactions, email_interactions


def _resolve_sales_page_url(pid: str) -> tuple[str, Path | None]:
    """Resolve the local product datasheet URL and file path for a product ID."""
    prod_root = ROOT_DIR / "output" / "products"
    if not prod_root.exists() or not pid:
        return "", None
    slug_candidates = [pid]
    if pid == "nine_swallow_nutrition_guide":
        slug_candidates.append("nine_swallow_guide")
    for cand in slug_candidates:
        for sub in ("web_apps", "ebooks", "music"):
            candidate_file = prod_root / sub / cand / "index.html"
            if candidate_file.exists():
                return f"/output/products/{sub}/{cand}/index.html", candidate_file
    return "", None


def _extract_product_datasheet(candidate_file: Path | None) -> dict[str, Any]:
    """Parse badge, subtitle, overview, stack, and CTA from a product datasheet HTML file."""
    if not candidate_file or not candidate_file.exists():
        return {}
    try:
        import html as _html
        import re as _re

        raw_html = candidate_file.read_text(encoding="utf-8", errors="ignore")
        strip_tags = lambda s: _html.unescape(_re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", s)).strip())
        badge_m = _re.search(r'<span class="badge-history"[^>]*>(.*?)</span>', raw_html, _re.S | _re.I)
        sub_m = _re.search(r'<div class="subtitle"[^>]*>(.*?)</div>', raw_html, _re.S | _re.I)
        paras = [strip_tags(p) for p in _re.findall(r"<p[^>]*>(.*?)</p>", raw_html, _re.S | _re.I)]
        chips = [strip_tags(c) for c in _re.findall(r'<span class="stack-chip"[^>]*>(.*?)</span>', raw_html, _re.S | _re.I)]
        stack_desc_m = _re.search(r'Architecture[^<]*</div>\s*<div>(.*?)</div>', raw_html, _re.S | _re.I)
        cta_m = _re.search(r'<a class="cta-btn"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw_html, _re.S | _re.I)
        return {
            "badge": strip_tags(badge_m.group(1)) if badge_m else "",
            "subtitle": strip_tags(sub_m.group(1)) if sub_m else "",
            "overview_paragraphs": [p for p in paras if p],
            "stack_description": strip_tags(stack_desc_m.group(1)) if stack_desc_m else "",
            "stack_chips": [c for c in chips if c],
            "cta_href": cta_m.group(1).strip() if cta_m else "",
            "cta_label": strip_tags(cta_m.group(2)) if cta_m else "",
        }
    except Exception:
        return {}


def _build_next_payment(
    pid: str,
    primary_product: dict[str, Any] | None,
    datasheet_parsed: dict[str, Any],
    total_paid_mur: float,
    tx_count: int,
) -> dict[str, Any]:
    """Compute next expected payment date, amount, cadence, and note for a client product."""
    retainer_val = float((primary_product or {}).get("retainer_mur") or 0)
    setup_fee = float((primary_product or {}).get("setup_fee_mur") or 0)
    balance = max(0.0, setup_fee - total_paid_mur)
    if retainer_val > 0:
        return {
            "expected_date": "Next Billing Cycle",
            "expected_amount_mur": retainer_val,
            "cadence": "Monthly SLA Retainer",
            "note": f"Recurring monthly SLA retainer of Rs {retainer_val:,.0f} MUR. Verified paid: Rs {total_paid_mur:,.0f} MUR ({tx_count} payments).",
        }
    if balance > 0:
        return {
            "expected_date": f"Rs {balance:,.0f} Balance",
            "expected_amount_mur": balance,
            "cadence": "Milestone / Scope Balance",
            "note": f"Configured scope fee: Rs {setup_fee:,.0f} MUR. Verified paid: Rs {total_paid_mur:,.0f} MUR ({tx_count} payments). Remaining balance: Rs {balance:,.0f} MUR.",
        }
    return {
        "expected_date": "Pay-As-You-Go",
        "expected_amount_mur": 0.0,
        "cadence": "Per-Project / On-Demand",
        "note": f"No open balance or fixed retainer. Verified paid: Rs {total_paid_mur:,.0f} MUR ({tx_count} payments).",
    }


def _build_growth_proposals(
    _pid: str,
    primary_product: dict[str, Any] | None,
    datasheet_parsed: dict[str, Any],
) -> list[dict[str, str]]:
    """Return generic growth/upsell proposals tailored to the product's tech stack."""
    stack_list = datasheet_parsed.get("stack_chips") or []
    stack_label = ", ".join(stack_list) if stack_list else ((primary_product or {}).get("tech_stack") or "Existing Web Stack")
    items = [
        ("Monthly SLA & Uptime Monitoring Retainer", "Predictable Cashflow", f"Offer proactive monitoring, backups, and security updates on {stack_label}."),
        ("Direct Checkout & Bundle Upsell", "Higher Average Order Value", f"Bundle complementary services on {stack_label} with 1-click checkout links."),
        ("Lead Capture & Automated Follow-Up", "More Repeat Buyers", "Collect customer opt-ins for launch announcements and renewal reminders."),
    ]
    return [{"title": t, "impact": i, "detail": d} for t, i, d in items]


def _compute_contract_balance(
    _pid: str,
    primary_product: dict[str, Any] | None,
    total_paid_mur: float,
) -> tuple[float, float]:
    """Compute total contract value and remaining balance in MUR from DB fields."""
    setup_fee = float((primary_product or {}).get("setup_fee_mur") or 0)
    total_contract_mur = max(total_paid_mur, setup_fee)
    return total_contract_mur, max(0.0, total_contract_mur - total_paid_mur)


def _fetch_client_chat_brief(
    wa_interactions: list[dict[str, Any]],
    email_interactions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build compact WhatsApp and email interaction summary."""
    return {
        "whatsapp_count": len(wa_interactions),
        "email_count": len(email_interactions),
        "recent_whatsapp": wa_interactions[:6],
        "recent_emails": email_interactions[:6],
    }


def _build_client_summary_metrics(
    pid: str,
    primary_product: dict[str, Any] | None,
    transactions: list[dict[str, Any]],
    wa_interactions: list[dict[str, Any]],
    email_interactions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Parse product datasheet and compute contract, payment, proposal, and chat metrics."""
    total_paid_mur = sum(float(t.get("amount_mur") or 0) for t in transactions)
    sales_page_url, candidate_file = _resolve_sales_page_url(pid)
    datasheet_parsed = _extract_product_datasheet(candidate_file)
    next_payment = _build_next_payment(pid, primary_product, datasheet_parsed, total_paid_mur, len(transactions))
    growth_proposals = _build_growth_proposals(pid, primary_product, datasheet_parsed)
    total_contract_mur, balance_left_mur = _compute_contract_balance(pid, primary_product, total_paid_mur)
    chat_brief = _fetch_client_chat_brief(wa_interactions, email_interactions)
    return {
        "sales_page_url": sales_page_url,
        "datasheet_parsed": datasheet_parsed,
        "next_payment": next_payment,
        "growth_proposals": growth_proposals,
        "chat_brief": chat_brief,
        "total_paid_mur": total_paid_mur,
        "total_contract_mur": total_contract_mur,
        "balance_left_mur": balance_left_mur,
    }
