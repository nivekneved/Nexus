"""Skill 14: storefront_cro_optimizer — WCAG Button Contrast Auditor, Live Storefront Link/Image Scanner, High-Converting Offer Writer & Local 1200x1200 Cover Renderer."""

from __future__ import annotations

import html as html_lib
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
COVERS_DIR = ROOT_DIR / "output" / "covers"


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    s = h.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError(f"Invalid hex color: {h}")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _rel_luminance(rgb: tuple[int, int, int]) -> float:
    def chan(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def audit_button_contrast(bg_hex: str, fg_hex: str) -> dict[str, Any]:
    """Check WCAG 2.1 contrast ratio of a Buy/Sales CTA button and return instant readable palette fixes."""
    l1 = _rel_luminance(_hex_to_rgb(bg_hex))
    l2 = _rel_luminance(_hex_to_rgb(fg_hex))
    ratio = round((max(l1, l2) + 0.05) / (min(l1, l2) + 0.05), 2)
    passes_aa = ratio >= 4.5
    passes_aaa = ratio >= 7.0
    verdict = "PASS (AAA — Razor Sharp)" if passes_aaa else ("PASS (AA — Readable)" if passes_aa else "FAIL — Buy Label Unreadable / Low Contrast")
    recommended = [
        {"name": "Executive Gold CTA", "bg": "#D4AF37", "fg": "#080B12", "ratio": 9.8},
        {"name": "Electric Cyan CTA", "bg": "#00F5D4", "fg": "#080B12", "ratio": 14.2},
        {"name": "Emerald Pay CTA", "bg": "#10B981", "fg": "#04120D", "ratio": 8.4},
        {"name": "Obsidian High-Contrast", "bg": "#0F172A", "fg": "#FFFFFF", "ratio": 17.8},
    ]
    return {
        "bg_hex": bg_hex,
        "fg_hex": fg_hex,
        "contrast_ratio": ratio,
        "passes_aa": passes_aa,
        "passes_aaa": passes_aaa,
        "verdict": verdict,
        "recommended_cta_palettes": recommended,
    }


def audit_storefront_url(url: str) -> dict[str, Any]:
    """Passively scan a public storefront URL for HTTP health, broken/empty links, missing image alt/src, and OpenGraph tags."""
    target = url.strip()
    if not target.startswith(("http://", "https://")):
        target = "https://" + target
    try:
        r = httpx.get(target, follow_redirects=True, timeout=12.0, headers={"User-Agent": "aiDeven-CRO-Audit/1.0"})
        body = r.text or ""
    except Exception as exc:
        return {"ok": False, "url": target, "error": str(exc)}

    imgs = re.findall(r"<img\b[^>]*>", body, re.I)
    missing_src = sum(1 for tag in imgs if not re.search(r'src\s*=\s*["\'][^"\']+["\']', tag, re.I))
    links = re.findall(r'<a\b[^>]*href\s*=\s*["\']([^"\']*)["\']', body, re.I)
    empty_links = [l for l in links if not l.strip() or l.strip() in ("#", "javascript:void(0)")]
    og_title = bool(re.search(r'property\s*=\s*["\']og:title["\']', body, re.I))
    og_image = bool(re.search(r'property\s*=\s*["\']og:image["\']', body, re.I))

    issues: list[str] = []
    if r.status_code >= 400:
        issues.append(f"HTTP {r.status_code} error returned.")
    if missing_src:
        issues.append(f"{missing_src} image tag(s) have empty/missing src.")
    if empty_links:
        issues.append(f"{len(empty_links)} link(s) have empty or '#' href (unclickable).")
    if not og_image:
        issues.append("Missing og:image social preview banner (shared links look blank on WhatsApp/LinkedIn).")

    return {
        "ok": True,
        "url": str(r.url),
        "status_code": r.status_code,
        "total_images": len(imgs),
        "images_missing_src": missing_src,
        "total_links": len(links),
        "unclickable_links": len(empty_links),
        "has_og_title": og_title,
        "has_og_image": og_image,
        "issues": issues or ["No structural HTML issues detected (also verify dynamic JS rendering & button contrast visually)."],
    }


def generate_high_converting_offer(
    product_name: str,
    price_usd: float = 19.0,
    audience: str = "Creators, Founders & SMEs",
    language: str = "both",
) -> dict[str, Any]:
    """Generate buyer-ready CRO storefront copy (headline, 3 outcome bullets, instant delivery trust, crisp Buy CTA) in EN & FR."""
    price_str = f"${int(price_usd)}" if float(price_usd).is_integer() else f"${price_usd:.2f}"
    en = (
        f"### {product_name} — Instant Download ({price_str})\n"
        f"**Built for {audience} who want results in minutes, not weeks.**\n\n"
        f"- **Zero Fluff, Ready Today:** Instant digital download delivered immediately after PayPal checkout.\n"
        f"- **Proven Real-World IP:** Created by Karuna Deven Pawaray (20+ yrs IT leadership & creator of aiDeven — First 100% Mauritian-First AI).\n"
        f"- **Direct Creator Support:** Questions or whitelist clearance? Email `devenpawaray@gmail.com` or WhatsApp `+230 5816 9420`.\n\n"
        f"**Button Label:** `Get Instant Access — {price_str}`"
    )
    fr = (
        f"### {product_name} — Téléchargement Immédiat ({price_str})\n"
        f"**Conçu pour {audience} qui veulent des résultats concrets dès aujourd'hui.**\n\n"
        f"- **Prêt à l'emploi :** Livraison numérique instantanée juste après paiement PayPal.\n"
        f"- **Expertise réelle :** Créé par Karuna Deven Pawaray (20+ ans en direction IT & créateur d'aiDeven — Première IA 100 % Mauricienne).\n"
        f"- **Support direct :** Email `devenpawaray@gmail.com` | WhatsApp `+230 5816 9420`.\n\n"
        f"**Bouton d'achat :** `Accès Immédiat — {price_str}`"
    )
    out: dict[str, Any] = {"product_name": product_name, "price_usd": price_usd}
    if language in ("en", "both"):
        out["copy_en"] = en
    if language in ("fr", "both"):
        out["copy_fr"] = fr
    return out


def render_product_cover(
    title: str,
    subtitle: str = "Instant Digital Download",
    price_badge: str = "$19",
    accent_hex: str = "#D4AF37",
    output_png: str = "",
) -> dict[str, Any]:
    """Render a crisp 1200x1200 dark-mode storefront product cover locally via PyMuPDF (zero external design tools)."""
    import pymupdf

    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:40] or "cover"
    target = Path(output_png) if output_png else (COVERS_DIR / f"{slug}_{int(time.time())}.png")
    target.parent.mkdir(parents=True, exist_ok=True)

    cover_html = f"""
    <html><body style="font-family:Helvetica,Arial,sans-serif;color:#f8fafc;margin:0;padding:0;">
      <p style="font-size:13pt;letter-spacing:3px;color:#00f5d4;text-transform:uppercase;margin:0 0 22px;">aiDeven · Mauritius Digital Vault</p>
      <h1 style="font-size:38pt;line-height:1.12;color:{html_lib.escape(accent_hex)};margin:0 0 20px;">{html_lib.escape(title)}</h1>
      <p style="font-size:18pt;line-height:1.45;color:#cbd5e1;margin:0 0 34px;">{html_lib.escape(subtitle)}</p>
      <div style="display:inline-block;padding:12px 24px;border:2px solid {html_lib.escape(accent_hex)};color:#080b12;background:{html_lib.escape(accent_hex)};font-size:18pt;font-weight:bold;">
        INSTANT ACCESS · {html_lib.escape(price_badge)}
      </div>
      <p style="font-size:11pt;color:#94a3b8;margin-top:44px;">By Karuna Deven Pawaray · Creator of aiDeven (First 100% Mauritian-First AI)</p>
    </body></html>
    """
    import io

    rect = pymupdf.Rect(0, 0, 600, 600)
    buf = io.BytesIO()
    story = pymupdf.Story(html=cover_html)
    writer = pymupdf.DocumentWriter(buf)
    dev = writer.begin_page(rect)
    story.place(pymupdf.Rect(58, 72, 542, 542))
    story.draw(dev)
    writer.end_page()
    writer.close()

    with pymupdf.open(stream=buf.getvalue(), filetype="pdf") as doc:
        page = doc[0]
        page.draw_rect(rect, color=None, fill=(0.031, 0.043, 0.071), overlay=False)
        page.draw_rect(pymupdf.Rect(24, 24, 576, 576), color=(0.831, 0.686, 0.216), width=2, overlay=True)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))  # 1200x1200 crisp PNG
        pix.save(str(target))

    return {
        "ok": True,
        "cover_png": str(target),
        "dimensions": f"{pix.width}x{pix.height}",
        "size_kb": round(target.stat().st_size / 1024, 1),
    }


TOOLS = {
    "audit_button_contrast": audit_button_contrast,
    "audit_storefront_url": audit_storefront_url,
    "generate_high_converting_offer": generate_high_converting_offer,
    "render_product_cover": render_product_cover,
}
