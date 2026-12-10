# -*- coding: utf-8 -*-
"""
aiDeven Live Corporate Email Intelligence & Re-Enrichment Service (v2.0)
=======================================================================
Performs live multi-vector B2B email verification and corporate domain enrichment:
  1. Official emailosint.org API lookup (with pooled HTTP connection).
  2. Live 24h-cached DNS MX, SPF, and DMARC TXT record verification.
  3. Live RDAP (Registration Data Access Protocol) domain registry lookup.
  4. Live Corporate Homepage & Contact Page harvesting (extracting additional
     business emails, phone numbers, LinkedIn company URLs, and tech-stack signals).
"""

import os
import re
import json
import socket
import urllib.parse
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

from core.http_pool import cached_sync_request
from core.email_verifier import verify_email_domain

logger = logging.getLogger("Nexus.EmailOsintService")


class EmailOsintService:
    def __init__(self):
        self.base_url = "https://emailosint.org/api"

    def get_api_key(self) -> str:
        return os.getenv("EMAIL_OSINT_API_KEY", "eo_UnrzwnF6dkgdVJWbyIgcBqObC3yrHTyHJUavYQSjiP8").strip()

    def _lookup_dns_txt_security(self, domain: str) -> Dict[str, Any]:
        """Inspects live DNS TXT records for SPF and DMARC corporate email security posture."""
        spf_present = False
        dmarc_present = False
        txt_records: List[str] = []
        try:
            import dns.resolver
            answers = dns.resolver.resolve(domain, "TXT", lifetime=4.0)
            for rdata in answers:
                txt = "".join(
                    s.decode("utf-8", errors="ignore") if isinstance(s, bytes) else str(s)
                    for s in rdata.strings
                )
                txt_records.append(txt[:120])
                if "v=spf1" in txt.lower():
                    spf_present = True
        except Exception:
            pass

        try:
            import dns.resolver
            dmarc_ans = dns.resolver.resolve(f"_dmarc.{domain}", "TXT", lifetime=4.0)
            for rdata in dmarc_ans:
                txt = "".join(
                    s.decode("utf-8", errors="ignore") if isinstance(s, bytes) else str(s)
                    for s in rdata.strings
                )
                if "v=dmarc1" in txt.lower():
                    dmarc_present = True
        except Exception:
            pass

        return {
            "spf_configured": spf_present,
            "dmarc_configured": dmarc_present,
            "txt_sample": txt_records[:3]
        }

    def _lookup_rdap_domain(self, domain: str) -> Dict[str, Any]:
        """Queries public IANA RDAP registry for live domain registration metadata."""
        try:
            res = cached_sync_request(
                "GET",
                f"https://rdap.org/domain/{urllib.parse.quote(domain)}",
                ttl_seconds=86400,
                timeout=6.0
            )
            if res.get("success") and res.get("content"):
                data = json.loads(res["content"])
                events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", []) if isinstance(e, dict)}
                return {
                    "rdap_resolved": True,
                    "handle": data.get("handle") or data.get("ldhName") or domain,
                    "status": data.get("status", [])[:3],
                    "registration_date": events.get("registration"),
                    "expiration_date": events.get("expiration")
                }
        except Exception:
            pass
        return {"rdap_resolved": False, "handle": domain}

    def _harvest_domain_contacts(self, domain: str) -> Dict[str, Any]:
        """
        Scrapes the live corporate domain homepage to discover co-worker/role emails,
        phone numbers, social profiles, and buying signals for full lead capture.
        """
        discovered_emails: List[str] = []
        discovered_phones: List[str] = []
        social_links: List[str] = []
        page_title = ""

        if not domain or domain in ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com"):
            return {
                "page_title": "",
                "discovered_domain_emails": [],
                "discovered_phones": [],
                "social_links": []
            }

        try:
            res = cached_sync_request("GET", f"https://{domain}", ttl_seconds=3600, timeout=8.0)
            html = res.get("content", "") if res.get("success") else ""
            if html:
                title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
                if title_m:
                    page_title = re.sub(r"\s+", " ", title_m.group(1)).strip()[:100]

                email_re = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
                for e in email_re.findall(html):
                    e_clean = e.lower().strip()
                    if not e_clean.endswith((".png", ".jpg", ".svg", ".webp", ".js", ".css")):
                        if e_clean not in discovered_emails:
                            discovered_emails.append(e_clean)

                phone_re = re.compile(r"(?:\+230|\+\d{1,3})[\s\-]?\d{3,4}[\s\-]?\d{4}")
                for p in phone_re.findall(html):
                    p_clean = re.sub(r"\s+", " ", p).strip()
                    if p_clean not in discovered_phones:
                        discovered_phones.append(p_clean)

                social_re = re.compile(
                    r"https?://(?:www\.)?(?:linkedin\.com/(?:company|in)/[^\s\"'<>]+|facebook\.com/[^\s\"'<>]+|instagram\.com/[^\s\"'<>]+)",
                    re.I
                )
                for s in social_re.findall(html):
                    if s not in social_links:
                        social_links.append(s)
        except Exception:
            pass

        return {
            "page_title": page_title,
            "discovered_domain_emails": discovered_emails[:10],
            "discovered_phones": discovered_phones[:5],
            "social_links": social_links[:6]
        }

    def query_email(self, email: str, timeout: float = 10.0) -> Dict[str, Any]:
        """
        Performs live multi-source corporate email enrichment:
        1. Queries emailosint.org API.
        2. Verifies DNS MX records (24h cached) + SPF/DMARC TXT records.
        3. Queries GitHub public user/commit search and RDAP domain registry.
        4. Harvests the email's corporate domain for sibling emails, phone numbers, and LinkedIn links.
        """
        clean_email = (email or "").strip().lower()
        if "@" not in clean_email:
            return {"success": False, "error": f"Invalid email format: {email}"}

        local_part, domain = clean_email.split("@", 1)
        api_key = self.get_api_key()

        # 1. Primary API check (emailosint.org)
        external_api_data = None
        if api_key:
            try:
                res = cached_sync_request(
                    "GET",
                    f"{self.base_url}/v1/search?email={urllib.parse.quote(clean_email)}",
                    ttl_seconds=3600,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "X-Api-Key": api_key,
                        "Accept": "application/json"
                    },
                    timeout=timeout
                )
                if res.get("success") and res.get("content"):
                    try:
                        external_api_data = json.loads(res["content"])
                    except Exception:
                        pass
            except Exception as e:
                logger.debug(f"[EmailOsint] Primary API notice: {e}")

        # 2. Live DNS MX & SPF/DMARC verification
        mx_valid, mx_reason = verify_email_domain(clean_email)
        dns_security = self._lookup_dns_txt_security(domain)

        # 3. Live RDAP & GitHub public profile check
        rdap_info = self._lookup_rdap_domain(domain)
        github_matches = 0
        try:
            gh_res = cached_sync_request(
                "GET",
                f"https://api.github.com/search/users?q={urllib.parse.quote(clean_email)}",
                ttl_seconds=3600,
                headers={"Accept": "application/vnd.github+json", "User-Agent": "NexusLeadEnricher/2.0"},
                timeout=6.0
            )
            if gh_res.get("success") and gh_res.get("content"):
                github_matches = int(json.loads(gh_res["content"]).get("total_count", 0))
        except Exception:
            pass

        # 4. Live Corporate Domain Harvesting (Re-Enrichment for Full Lead Capture)
        domain_harvest = self._harvest_domain_contacts(domain)

        # Infer executive role from email local-part
        role_map = {
            "ceo": "Chief Executive Officer",
            "founder": "Founder & Managing Director",
            "commercial": "Head of Commercial",
            "sales": "Sales & Partnerships Director",
            "booking": "Reservations & Booking Manager",
            "direction": "Executive Direction",
            "csr": "Head of CSR & Sustainability",
            "info": "General Management & Inquiries",
            "contact": "Client Relations Desk"
        }
        inferred_role = role_map.get(local_part.split(".")[0], "Executive Decision Maker")
        company_name = (
            domain_harvest["page_title"].split("|")[0].split("-")[0].strip()
            if domain_harvest["page_title"]
            else domain.split(".")[0].replace("-", " ").title()
        )

        return {
            "success": True,
            "email": clean_email,
            "local_part": local_part,
            "domain_target": domain,
            "company_inferred": company_name,
            "inferred_role": inferred_role,
            "mx_verified": mx_valid,
            "mx_detail": mx_reason,
            "dns_security": dns_security,
            "rdap": rdap_info,
            "github_public_matches": github_matches,
            "domain_contacts_harvested": domain_harvest,
            "external_api_data": external_api_data,
            "osint_status": "LIVE_MULTI_VECTOR_ENRICHED",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }


email_osint_service = EmailOsintService()
