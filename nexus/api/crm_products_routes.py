"""
CRM Clients, Products Catalog, Client-Detail & Transactions Ledger API Router.
"""
from __future__ import annotations
import logging

import re
import shutil
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from copilot.runtime import discover_skills, run_tool
from nexus.api._client_detail_helpers import _build_client_summary_metrics, _load_client_entity, _load_client_transactions, _load_product_row
from nexus.core.db_path import get_mau_db_path
from nexus.data import crm_repo, crm_write_repo

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

router = APIRouter(tags=["crm-products"])


class ProductUpdateReq(BaseModel):
    product_id: str
    setup_fee_mur: float
    retainer_mur: float
    buyout_mur: float
    notes: str = ""


class TransactionAddReq(BaseModel):
    transaction_date: str
    client_name: str
    description: str
    amount_mur: float
    provider: str = "MCB_JUICE"
    tx_ref: str = ""


class TransactionUpdateReq(BaseModel):
    tx_id: int
    transaction_date: str
    client_name: str
    description: str
    amount_mur: float
    provider: str = "MCB Bank"
    tx_ref: str = ""


class TransactionDeleteReq(BaseModel):
    tx_id: int


class ProductRowUpsertReq(BaseModel):
    product_id: str
    name: str
    type: str = "Web App"
    domain: str = ""
    client: str = ""
    setup_fee_mur: float = 0.0
    retainer_mur: float = 0.0
    buyout_mur: float = 0.0
    status: str = "Online"
    pitch_en: str | None = None
    register_site: bool = False


class ProductDeleteReq(BaseModel):
    product_id: str


class SingleClientIntakeItem(BaseModel):
    legal_name: str
    domains: str = ""
    emails: str = ""
    phones: str = ""
    district: str = ""
    conglomerate: str = ""


class BatchIntakeReq(BaseModel):
    items: list[SingleClientIntakeItem] = Field(default_factory=list)
    raw_text: str = ""
    harvest_sector: str = ""
    auto_enrich: bool = True


class ClientCreateReq(BaseModel):
    legal_name: str
    executive_title: str = "Business Owner & CEO"
    brn: str = ""
    district: str = "Port Louis"
    domains: str = ""
    emails: str = ""
    phones: str = ""
    whatsapp: str = ""
    social_links: str = ""
    corporate_story: str = "Verified Mauritian corporate entity."


class ClientUpdateReq(BaseModel):
    id: int
    legal_name: str
    executive_title: str = "Business Owner & CEO"
    brn: str = ""
    district: str = "Port Louis"
    domains: str = ""
    emails: str = ""
    phones: str = ""
    whatsapp: str = ""
    social_links: str = ""
    corporate_story: str = "Verified Mauritian corporate entity."


class ClientDeleteReq(BaseModel):
    id: int


class ClientBatchDeleteReq(BaseModel):
    ids: list[int]


@router.get("/api/dashboard/metrics")
def api_dashboard_metrics() -> dict[str, Any]:
    """100% live dynamic metrics queried directly from local_ai/mau.db (zero hardcoded counts)."""
    db_path = get_mau_db_path()
    if not db_path.exists():
        return {"ok": False, "error": "mau.db not found"}

    raw = crm_write_repo.get_dashboard_metrics_raw(db_path=db_path)
    tx_count, tx_total_mur = raw["tx_count"], raw["tx_total_mur"]
    avg_tx_mur = round(tx_total_mur / tx_count, 2) if tx_count > 0 else 0.0
    prod_rows = raw["prod_rows"]
    products_count = len(prod_rows)
    ebooks_count = sum(1 for r in prod_rows if any(k in (r.get("type") or "").lower() for k in ("ebook", "guide", "lead")))
    music_count = sum(1 for r in prod_rows if any(k in (r.get("type") or "").lower() for k in ("music", "album")))
    webapps_count = sum(1 for r in prod_rows if any(k in (r.get("type") or "").lower() for k in ("web", "saas")))
    retainers = [float(r["retainer_mur"]) for r in prod_rows if r.get("retainer_mur") and float(r["retainer_mur"]) > 0]
    retainer_run_rate = round(sum(retainers), 2)
    avg_retainer_mur = round(sum(retainers) / len(retainers), 2) if retainers else 0.0

    skills_count = len(discover_skills())
    return {
        "ok": True,
        "entities_total": raw["entities_total"],
        "entities_phones": raw["entities_phones"],
        "entities_emails": raw["entities_emails"],
        "entities_domains": raw["entities_domains"],
        "entities_brn": raw["entities_brn"],
        "intl_total": raw["intl_total"],
        "intl_phones": raw["intl_phones"],
        "safe_total": raw["safe_total"],
        "mra_vat_total": raw["mra_vat_total"],
        "osint_ready": raw["osint_ready"],
        "missing_socials": raw["missing_socials"],
        "transactions_count": tx_count,
        "transactions_total_mur": tx_total_mur,
        "avg_deal_mur": avg_tx_mur,
        "products_count": products_count,
        "ebooks_count": ebooks_count,
        "music_count": music_count,
        "webapps_count": webapps_count,
        "retainer_run_rate_mur": retainer_run_rate,
        "avg_retainer_mur": avg_retainer_mur,
        "kreol_count": raw["kreol_count"],
        "hom_rules_count": raw["hom_rules_count"],
        "skills_count": skills_count,
    }


@router.get("/api/products/list")
def api_list_products() -> dict[str, Any]:
    """Read products/services straight from mau.db (single source of truth)."""
    from nexus.core.product_service_registrar import list_registered_products

    items = list_registered_products()
    return {"ok": True, "count": len(items), "products": items}


@router.post("/api/products/update")
def api_update_product(req: ProductUpdateReq) -> dict[str, Any]:
    """Update product pricing & details directly in mau.db (single source of truth)."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        raise HTTPException(status_code=500, detail="mau.db not found")

    pid = req.product_id.strip().lower()
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    updated_rows = crm_write_repo.update_product_pricing(pid, req.setup_fee_mur, req.retainer_mur, req.buyout_mur, req.notes, now_str, db_path=deal_db)

    return {
        "ok": True,
        "product_id": req.product_id,
        "updated": updated_rows > 0,
        "message": f"Updated '{req.product_id}' in mau.db (single source of truth).",
    }


@router.post("/api/transactions/add")
def api_add_transaction(req: TransactionAddReq) -> dict[str, Any]:
    """Add a new transaction with date to verified revenue ledger."""
    deal_db = get_mau_db_path()
    tx_date = req.transaction_date or time.strftime("%Y-%m-%d")
    tx_ref = req.tx_ref or f"TX-{int(time.time())}"

    if deal_db.exists():
        dupe_ref = crm_write_repo.add_transaction_row(tx_date, req.client_name, req.description, req.amount_mur, req.provider, tx_ref, db_path=deal_db)
        if dupe_ref:
            return {
                "ok": True,
                "duplicate_skipped": True,
                "tx_date": tx_date,
                "client_name": req.client_name,
                "amount_mur": req.amount_mur,
                "tx_ref": dupe_ref,
                "message": f"Duplicate skipped: {req.client_name} already has Rs {req.amount_mur:,.2f} MUR on {tx_date} (same date + same amount).",
            }

    return {
        "ok": True,
        "tx_date": tx_date,
        "client_name": req.client_name,
        "amount_mur": req.amount_mur,
        "tx_ref": tx_ref,
        "message": f"Recorded new transaction of Rs {req.amount_mur:,.2f} MUR for {req.client_name} on {tx_date}!",
    }


@router.post("/api/transactions/update")
def api_update_transaction(req: TransactionUpdateReq) -> dict[str, Any]:
    """Update a verified transaction row in transactions_ledger."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")
    if crm_write_repo.update_transaction_row(req.tx_id, req.transaction_date, req.client_name, req.description, req.amount_mur, req.provider, req.tx_ref, db_path=deal_db) == 0:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"ok": True, "tx_id": req.tx_id}


@router.post("/api/transactions/delete")
def api_delete_transaction(req: TransactionDeleteReq) -> dict[str, Any]:
    """Delete a transaction row from transactions_ledger."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")
    if crm_write_repo.delete_transaction_row(req.tx_id, db_path=deal_db) == 0:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"ok": True, "deleted_id": req.tx_id}


@router.post("/api/products/row-upsert")
def api_upsert_product_row(req: ProductRowUpsertReq) -> dict[str, Any]:
    """Create or update a product/service row in products_catalog."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")
    pid = req.product_id.strip().lower().replace(" ", "_")
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    crm_write_repo.upsert_product_catalog_row(
        pid, req.name, req.type, req.domain, req.client,
        req.setup_fee_mur, req.retainer_mur, req.buyout_mur, req.status,
        req.pitch_en, req.register_site, now_str, db_path=deal_db,
    )
    return {"ok": True, "product_id": pid}


@router.post("/api/products/delete")
def api_delete_product(req: ProductDeleteReq) -> dict[str, Any]:
    """Delete a product/service row from products_catalog."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")
    if crm_write_repo.delete_product_catalog_row(req.product_id, db_path=deal_db) == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"ok": True, "deleted_id": req.product_id}


@router.get("/api/transactions/list")
def api_list_transactions(limit: int = 100) -> dict[str, Any]:
    """Return all verified transactions from transactions_ledger in mau.db."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        return {"ok": True, "count": 0, "total_mur": 0.0, "transactions": []}

    cap = max(1, min(int(limit), 500))
    rows = crm_write_repo.list_transactions_rows(limit=cap, db_path=deal_db)
    total_mur = sum(float(r.get("amount_mur") or 0) for r in rows)
    return {"ok": True, "count": len(rows), "total_mur": total_mur, "transactions": rows}


@router.get("/api/products/client-detail")
def api_product_client_detail(product_id: str = "", client: str = "", domain: str = "") -> dict[str, Any]:
    """Aggregate everything in mau.db for a clicked product/client row."""
    deal_db = get_mau_db_path()
    if not deal_db.exists():
        raise HTTPException(status_code=404, detail="mau.db not found")

    pid = product_id.strip()
    c_query = client.strip()
    d_query = domain.strip().lower().replace("https://", "").replace("http://", "").split("/")[0]

    tables = crm_repo.get_table_names(db_path=deal_db)
    primary_product, c_query, d_query, terms = _load_product_row(None, tables, pid, c_query, d_query)
    products, site_info, site_incidents, crm_entities = _load_client_entity(None, tables, pid, c_query, terms)
    transactions, payments_rows, financial_docs, wa_interactions, email_interactions = _load_client_transactions(None, tables, terms)

    metrics = _build_client_summary_metrics(pid, primary_product, transactions, wa_interactions, email_interactions)
    return {"ok": True, "product_id": pid, **metrics, "client": c_query or (primary_product.get("name") if primary_product else pid), "primary_product": primary_product, "products": products, "transactions": transactions, "payments": payments_rows, "financial_documents": financial_docs, "site": site_info, "site_incidents": site_incidents, "crm_entities": crm_entities}


@router.get("/api/clients/golden-goose-export")
def api_golden_goose_export() -> dict[str, Any]:
    """Export Golden Goose emergency sovereign database backup snapshot."""
    mau_db = get_mau_db_path()
    backup_dir = ROOT_DIR / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    ts = time.strftime("%Y%m%d_%H%M%S")
    b_file = backup_dir / f"golden_goose_sovereign_backup_{ts}.db"
    if mau_db.exists():
        shutil.copy(str(mau_db), str(b_file))

    total_cnt = crm_write_repo.count_entities_total(db_path=mau_db)

    return {"ok": True, "backup_filename": b_file.name, "backup_path": str(b_file), "total_clients_saved": total_cnt, "timestamp": ts, "message": f"Golden Goose Emergency Snapshot created! Saved {total_cnt} client records to backups/{b_file.name}."}


@router.get("/api/clients/list")
def list_clients_directory(q: str = "", district: str = "", sort_by: str = "legal_name", limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """Fetch intaken client records from mau.db."""
    mau_db = get_mau_db_path()
    if not mau_db.exists():
        return {"ok": True, "total": 0, "count": 0, "clients": []}

    q_clean = q.strip().lower()
    dist_clean = district.strip().lower()
    total, rows = crm_write_repo.query_clients_directory(
        q_clean, dist_clean, sort_by, max(1, min(int(limit), 10000)), max(0, int(offset)), db_path=mau_db
    )

    clients = []
    for r in rows:
        d = dict(r)
        name = str(d.get("legal_name") or "").strip()
        dom = str(d.get("domains") or "").split(",")[0].strip()
        em = str(d.get("emails") or "").split(",")[0].strip()

        if not name or name.isdigit() or re.match(r"^\d+$", name):
            if "aepatel" in dom or "aepatel" in em:
                name = "A. E. Patel & Co. Ltd."
            elif dom and "." in dom:
                name = dom.split(".")[0].replace("-", " ").title() + " Ltd"
            elif em and "@" in em:
                name = em.split("@")[1].split(".")[0].replace("-", " ").title() + " Ltd"
            else:
                name = f"Enterprise Client #{d.get('id', '')}"

        d["legal_name"] = name
        d["company_name"] = name
        d["primary_domain"] = dom
        d["primary_email"] = em
        clients.append(d)

    return {"ok": True, "total": total, "count": len(clients), "clients": clients}


@router.post("/api/clients/intake")
def intake_client_hub(req: BatchIntakeReq) -> dict[str, Any]:
    """Ingest new client records via CSV/TSV paste, dropzone, form, or sector harvester."""
    mau_db = get_mau_db_path()
    if not mau_db.exists():
        return {"ok": False, "error": "mau.db not found"}

    items_to_process = list(req.items)

    if req.raw_text and req.raw_text.strip():
        lines = req.raw_text.strip().splitlines()
        for line in lines:
            line_str = line.strip()
            if not line_str or line_str.startswith("#") or line_str.startswith("Company"):
                continue
            parts = [p.strip() for p in re.split(r"[,	;]+", line_str)]
            comp = parts[0] if len(parts) > 0 else "Unknown Client"
            dom = parts[1] if len(parts) > 1 else ""
            em = parts[2] if len(parts) > 2 else ""
            ph = parts[3] if len(parts) > 3 else ""
            items_to_process.append(SingleClientIntakeItem(legal_name=comp, domains=dom, emails=em, phones=ph))

    if req.harvest_sector:
        res_harv = run_tool("target_intelligence", "harvest_live_mauritius_companies", sector=req.harvest_sector, limit=15)
        for h in res_harv.get("result", {}).get("harvested", []):
            items_to_process.append(SingleClientIntakeItem(legal_name=h.get("name", "Harvested Client"), domains=h.get("domain", ""), phones=h.get("phone", ""), district=h.get("district", "Mauritius")))

    intaken_count = 0
    enriched_count = 0

    for item in items_to_process:
        clean_name = item.legal_name.strip()
        if not clean_name:
            continue
        clean_dom = re.sub(r"^https?://", "", item.domains).split("/")[0].strip().lower()
        clean_email = item.emails.strip()
        clean_phone = item.phones.strip()

        if req.auto_enrich and clean_dom:
            try:
                osint_res = run_tool("target_intelligence", "lock_on_target", company_name=clean_name, domain=clean_dom)
                if osint_res.get("ok"):
                    r_data = osint_res.get("result", {})
                    if not clean_phone and r_data.get("primary_phone"):
                        clean_phone = r_data["primary_phone"]
                    if not clean_email and r_data.get("primary_email"):
                        clean_email = r_data["primary_email"]
                    enriched_count += 1
            except Exception as _exc:
                logging.getLogger(__name__).debug("%s", _exc)

        crm_write_repo.upsert_entity_intake(clean_name, item.district or "Mauritius", clean_dom, clean_email, clean_phone, db_path=mau_db)
        intaken_count += 1

    return {"ok": True, "intaken_count": intaken_count, "enriched_count": enriched_count}


@router.post("/api/clients/create")
def create_client_record(req: ClientCreateReq) -> dict[str, Any]:
    """Create a new client record in active mau.db."""
    mau_db = get_mau_db_path()
    clean_name = req.legal_name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Client legal name is required.")

    new_id = crm_write_repo.create_entity_record(
        clean_name, req.executive_title, req.brn, req.district, req.domains,
        req.emails, req.phones, req.whatsapp, req.social_links, req.corporate_story, db_path=mau_db,
    ) if mau_db.exists() else None
    return {"ok": True, "id": new_id, "legal_name": clean_name, "message": "Client created successfully."}


@router.post("/api/clients/update")
def update_client_record(req: ClientUpdateReq) -> dict[str, Any]:
    """Update an existing client record in active mau.db."""
    mau_db = get_mau_db_path()
    if mau_db.exists():
        crm_write_repo.update_entity_record(
            req.id, req.legal_name, req.executive_title, req.brn, req.district, req.domains,
            req.emails, req.phones, req.whatsapp, req.social_links, req.corporate_story, db_path=mau_db,
        )
    return {"ok": True, "id": req.id, "legal_name": req.legal_name, "message": "Client updated successfully."}


@router.post("/api/clients/delete")
def delete_client_record(req: ClientDeleteReq) -> dict[str, Any]:
    """Delete a single client record from active mau.db."""
    mau_db = get_mau_db_path()
    if mau_db.exists():
        crm_write_repo.delete_entity_record(req.id, db_path=mau_db)
    return {"ok": True, "id": req.id, "message": "Client deleted successfully."}


@router.get("/api/clients/matching-contacts")
def get_matching_safe_contacts(
    domains: str = "",
    phones: str = "",
    whatsapp: str = "",
    limit: int = 50,
) -> dict[str, Any]:
    """Return working safe_contacts matching a business entity's corporate domain, stem, or phone."""
    rows = crm_repo.find_matching_safe_contacts(
        domains=domains,
        phones=phones,
        whatsapp=whatsapp,
        limit=max(1, min(int(limit), 200)),
    )
    return {"ok": True, "count": len(rows), "contacts": rows}


@router.post("/api/clients/prune-safe-contacts")
def prune_safe_contacts(req: ClientBatchDeleteReq) -> dict[str, Any]:
    """Remove safe_contacts rows after they have been saved into a business datasheet."""
    pruned = crm_repo.prune_safe_contacts_by_ids(req.ids)
    return {"ok": True, "pruned_count": pruned}


@router.get("/api/clients/platinum-export")
def export_qualified_b2b_csv(tier: str = "platinum"):
    """Download DPA-safe scored Platinum/Gold/All Mauritius B2B targets as CSV."""
    import csv
    import io
    from fastapi.responses import Response

    safe_tier = tier.strip().lower() if tier.strip().lower() in ("platinum", "gold", "all") else "platinum"
    rows = crm_repo.list_qualified_b2b_targets(tier=safe_tier)
    fields = [
        "tier", "score", "id", "legal_name", "brn", "vat_no",
        "district", "emails", "phones", "whatsapp", "domains",
        "social_links", "enrichment_source",
    ]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    filename = f"{safe_tier}_mu_targets.csv"
    return Response(
        content=("\ufeff" + buf.getvalue()).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/api/clients/batch-delete")
def batch_delete_clients(req: ClientBatchDeleteReq) -> dict[str, Any]:
    """Delete multiple client records from active mau.db."""
    if not req.ids:
        return {"ok": True, "deleted_count": 0}
    mau_db = get_mau_db_path()
    if mau_db.exists():
        crm_write_repo.batch_delete_entities(req.ids, db_path=mau_db)
    return {"ok": True, "deleted_count": len(req.ids), "message": f"{len(req.ids)} clients deleted successfully."}
