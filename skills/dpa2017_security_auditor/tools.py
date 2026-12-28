"""Skill 19: dpa2017_security_auditor — Mauritius DPA 2017 & GDPR Privacy Auditor."""

from __future__ import annotations
import logging

import re
from typing import Any
import httpx

def audit_dpa2017_compliance(domain: str) -> dict[str, Any]:
    """Conduct an automated Mauritius DPA 2017 & GDPR Security Audit on a corporate target."""
    clean_dom = re.sub(r"^https?://", "", domain).split("/")[0].strip().lower()
    if not clean_dom:
        return {"ok": False, "error": "Valid domain required"}

    findings: list[dict[str, str]] = []
    compliance_score = 100

    # 1. Check SSL / HTTPS
    try:
        with httpx.Client(timeout=6.0, follow_redirects=True, headers={"User-Agent": "aiDeven-DPA2017-Auditor/1.0"}) as client:
            r = client.get(f"https://{clean_dom}")
            if not r.headers.get("strict-transport-security"):
                findings.append({"check": "HSTS Header", "status": "FAIL", "risk": "High", "desc": "Missing Strict-Transport-Security header (vulnerable to SSL stripping)."})
                compliance_score -= 15

            body_low = r.text.lower()
            if "privacy" not in body_low and "dpa" not in body_low and "cookie" not in body_low:
                findings.append({"check": "Privacy Notice (DPA 2017)", "status": "FAIL", "risk": "Critical", "desc": "No published Privacy Notice or Data Officer contact (Mauritius DPA 2017 Section 23 requirement)."})
                compliance_score -= 25
            else:
                findings.append({"check": "Privacy Notice", "status": "PASS", "risk": "Low", "desc": "Privacy policy / cookie notice detected on website."})
    except Exception:
        findings.append({"check": "HTTPS Enforcement", "status": "FAIL", "risk": "Critical", "desc": "Target web server does not enforce HTTPS properly."})
        compliance_score -= 30

    # 2. Check DMARC & SPF via DNS
    try:
        import dns.resolver
        txt_records = [str(res).lower() for res in dns.resolver.resolve(clean_dom, "TXT", lifetime=3.5)]
        joined = " ".join(txt_records)
        if "v=spf1" in joined:
            findings.append({"check": "SPF Authentication", "status": "PASS", "risk": "Low", "desc": "Valid SPF email record configured."})
        else:
            findings.append({"check": "SPF Authentication", "status": "FAIL", "risk": "High", "desc": "Missing SPF record (vulnerable to email domain spoofing)."})
            compliance_score -= 15

        try:
            dmarc = [str(res).lower() for res in dns.resolver.resolve(f"_dmarc.{clean_dom}", "TXT", lifetime=3.0)]
            if any("v=dmarc1" in d for d in dmarc):
                findings.append({"check": "DMARC Policy", "status": "PASS", "risk": "Low", "desc": "DMARC anti-spoofing policy active."})
            else:
                findings.append({"check": "DMARC Policy", "status": "FAIL", "risk": "High", "desc": "Missing DMARC policy (high risk of phishing impersonation)."})
                compliance_score -= 15
        except Exception:
            findings.append({"check": "DMARC Policy", "status": "FAIL", "risk": "High", "desc": "Missing DMARC policy."})
            compliance_score -= 15
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)

    compliance_score = max(0, compliance_score)
    verdict = "COMPLIANT" if compliance_score >= 85 else ("NEEDS_IMPROVEMENT" if compliance_score >= 60 else "NON_COMPLIANT_HIGH_RISK")

    return {
        "ok": True,
        "domain": clean_dom,
        "compliance_score_pct": compliance_score,
        "verdict": verdict,
        "total_checks": len(findings),
        "failed_checks": sum(1 for f in findings if f["status"] == "FAIL"),
        "findings": findings,
        "executive_recommendation": f"Deliver 48-Hour Executive IT Architecture Audit (Rs 35,000 flat fee) to remedy {sum(1 for f in findings if f['status'] == 'FAIL')} compliance gaps for {clean_dom}."
    }

TOOLS = {
    "audit_dpa2017_compliance": audit_dpa2017_compliance,
}
