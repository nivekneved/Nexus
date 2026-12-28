"""Export DPA-safe scored Platinum & Gold Mauritius B2B target packs from mau.db."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nexus.data.db import get_mau_db_path


def _resolve_db_path() -> Path:
    env_file = ROOT / ".env"
    if not os.environ.get("MAU_DB_PATH") and env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("MAU_DB_PATH="):
                val = s.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    os.environ["MAU_DB_PATH"] = val
                break
    return Path(get_mau_db_path())


def _score_row(row: dict) -> tuple[int, str]:
    score = 0
    if row["emails"]:
        score += 25
    if row["phones"]:
        score += 20
    if row["domains"]:
        score += 20
    if row["brn"]:
        score += 15
    if row["vat_no"]:
        score += 10
    if row["whatsapp"]:
        score += 5
    if row["social_links"]:
        score += 5
    if row["emails"] and row["phones"] and row["domains"] and row["brn"]:
        tier = "PLATINUM"
    elif row["emails"] and row["phones"] and row["domains"]:
        tier = "GOLD"
    else:
        tier = "SILVER"
    return score, tier


def _clean(val: object) -> str:
    return str(val or "").strip()


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fields})


def main() -> None:
    db_path = _resolve_db_path()
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    raw = conn.execute(
        """
        SELECT id, legal_name, brn, vat_no, district, phones, emails, whatsapp,
               domains, social_links, enrichment_source, enriched_at
        FROM entities
        WHERE COALESCE(TRIM(emails),'') != ''
          AND COALESCE(TRIM(phones),'') != ''
          AND COALESCE(TRIM(domains),'') != ''
        """
    ).fetchall()
    conn.close()

    scored: list[dict] = []
    for r in raw:
        d = {k: _clean(r[k]) for k in r.keys()}
        sc, tier = _score_row(d)
        d["score"] = sc
        d["tier"] = tier
        scored.append(d)

    scored.sort(key=lambda x: (-x["score"], x["legal_name"].lower()))
    platinum = [x for x in scored if x["tier"] == "PLATINUM"]
    gold = [x for x in scored if x["tier"] == "GOLD"]

    fields = [
        "tier", "score", "id", "legal_name", "brn", "vat_no",
        "district", "emails", "phones", "whatsapp", "domains",
        "social_links", "enrichment_source",
    ]
    out_dir = ROOT / "output" / "reports"
    plat_csv = out_dir / "platinum_mu_targets.csv"
    gold_csv = out_dir / "gold_mu_targets.csv"
    all_csv = out_dir / "qualified_mu_b2b_targets.csv"
    summary_json = out_dir / "target_pack_summary.json"

    _write_csv(plat_csv, platinum, fields)
    _write_csv(gold_csv, gold, fields)
    _write_csv(all_csv, scored, fields)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "db_path": str(db_path),
        "platinum_count": len(platinum),
        "gold_count": len(gold),
        "total_qualified": len(scored),
        "with_whatsapp": sum(1 for x in scored if x["whatsapp"]),
        "with_socials": sum(1 for x in scored if x["social_links"]),
        "top_10_platinum": [
            {"legal_name": x["legal_name"], "domain": x["domains"], "email": x["emails"], "phone": x["phones"], "brn": x["brn"], "score": x["score"]}
            for x in platinum[:10]
        ],
    }
    summary_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PLATINUM: {len(platinum):,} -> {plat_csv}")
    print(f"GOLD:     {len(gold):,} -> {gold_csv}")
    print(f"ALL:      {len(scored):,} -> {all_csv}")
    print(f"SUMMARY:  {summary_json}")


if __name__ == "__main__":
    main()
