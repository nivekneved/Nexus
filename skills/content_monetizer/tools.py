"""Skill 10: content_monetizer — Zero-Budget Video Script, FFmpeg 9:16 Renderer, Minimalist PDF Ebook, White-Label Skill Pack ZIP & DM Funnel."""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = ROOT_DIR / "output"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:48] or "asset"


def write_video_script(
    topic: str,
    track_name: str = "The Hypercubes — Neon Pulse",
    offer_cta: str = "Comment HYPER or tap Beacons link in bio",
    duration_sec: int = 45,
    language: str = "both",
) -> dict[str, Any]:
    """(/video-script) Write 30-60s high-retention EN/FR scripts pairing The Hypercubes music with B-roll cues, kinetic captions, and Beacons CTA."""
    d = max(30, min(int(duration_sec), 60))
    en = (
        f"# 9:16 Vertical Script ({d}s) — {topic}\n"
        f"**Music Bed:** {track_name} (original catalog — 100% royalty-free ownership)\n\n"
        f"- **0–4s [HOOK | Bold Kinetic Caption]:** \"Most people pay $500/mo for tools you can run locally for Rs 0.\" (B-roll: fast desk cut + waveform pulse)\n"
        f"- **4–20s [VALUE | Screen + B-Roll]:** Show {topic} running locally on Windows 11 in one click — zero cloud bloat, zero agency lock-in.\n"
        f"- **20–38s [PROOF | Beat Drop]:** Sync key metrics & clean minimalist preview to {track_name} beat drop.\n"
        f"- **38–{d}s [CTA | End Card]:** \"{offer_cta}\" (QR + keyword overlay).\n"
    )
    fr = (
        f"# Script Vertical 9:16 ({d}s) — {topic}\n"
        f"**Musique :** {track_name} (catalogue original — 100 % libre de droits)\n\n"
        f"- **0–4s [ACCROCHE | Sous-titre cinétique] :** « Arrêtez de payer des abonnements SaaS pour ce qui tourne gratuitement en local. »\n"
        f"- **4–20s [VALEUR] :** Montrez {topic} en action en un clic, sans dépendance prestataire.\n"
        f"- **20–38s [PREUVE | Drop musical] :** Synchronisez les résultats clés avec {track_name}.\n"
        f"- **38–{d}s [CTA] :** « Commentez HYPER ou cliquez sur le lien Beacons en bio. »\n"
    )
    out: dict[str, Any] = {"topic": topic, "track": track_name, "duration_sec": d, "cta": offer_cta}
    if language in ("en", "both"):
        out["script_en"] = en
    if language in ("fr", "both"):
        out["script_fr"] = fr
    return out


def render_local_video(
    title: str,
    caption_text: str,
    audio_path: str = "",
    background_image_path: str = "",
    output_mp4: str = "",
    duration_sec: int = 15,
) -> dict[str, Any]:
    """(/render-video) Render a 1080x1920 9:16 vertical MP4 locally via FFmpeg (supports Hypercubes audio waveform, Ken Burns zoom background, dark contrast overlay, and #00FFCC CTA)."""
    out_dir = OUTPUT_DIR / "videos"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = Path(output_mp4) if output_mp4 else (out_dir / f"{_slug(title)}_{int(time.time())}.mp4")
    dur = max(5, min(int(duration_sec), 60))

    ffmpeg = shutil.which("ffmpeg")
    safe_title = title.replace(":", " ").replace("'", "")[:50]
    safe_cap = caption_text.replace(":", " ").replace("'", "")[:70]

    has_audio = bool(audio_path and Path(audio_path).exists())
    has_bg = bool(background_image_path and Path(background_image_path).exists())
    bg_inputs = (["-loop", "1", "-t", str(dur), "-i", str(background_image_path)] if has_bg else ["-f", "lavfi", "-i", f"color=c=#0B0D12:s=1080x1920:d={dur}"])
    bg_filter = (
        f"[0:v]scale=1200:-1,zoompan=z='min(zoom+0.0008,1.10)':d={dur * 30}:s=1080x1920:fps=30,eq=brightness=-0.12[base]"
        if has_bg else "[0:v]copy[base]"
    )

    if has_audio:
        fade_start = max(0.5, dur - 1.5)
        cmd = [
            ffmpeg or "ffmpeg", "-y", *bg_inputs, "-i", str(audio_path),
            "-filter_complex",
            f"{bg_filter};"
            f"[1:a]afade=t=out:st={fade_start}:d=1.5[aud];"
            f"[1:a]showwaves=s=960x220:mode=cline:colors=#00F5D4[waves];"
            f"[base][waves]overlay=60:1420[v1];"
            f"[v1]drawtext=text='{safe_title}':fontcolor=white:fontsize=64:x=(w-text_w)/2:y=460,"
            f"drawtext=text='{safe_cap}':fontcolor=#00FFCC:fontsize=46:x=(w-text_w)/2:y=1240[v]",
            "-map", "[v]", "-map", "[aud]", "-t", str(dur),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(target),
        ]
    else:
        cmd = [
            ffmpeg or "ffmpeg", "-y", *bg_inputs,
            "-filter_complex",
            f"{bg_filter};"
            f"[base]drawtext=text='{safe_title}':fontcolor=white:fontsize=64:x=(w-text_w)/2:y=520,"
            f"drawtext=text='{safe_cap}':fontcolor=#00FFCC:fontsize=46:x=(w-text_w)/2:y=1240[v]",
            "-map", "[v]", "-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(target),
        ]

    if not ffmpeg:
        return {
            "ok": False,
            "ffmpeg_found": False,
            "install_hint": "Install FFmpeg locally once via Windows PowerShell: winget install Gyan.FFmpeg",
            "ready_command": " ".join(cmd),
            "target_mp4": str(target),
        }

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        return {"ok": False, "ffmpeg_found": True, "error": proc.stderr[-500:], "target_mp4": str(target)}
    return {
        "ok": True,
        "ffmpeg_found": True,
        "format": "1080x1920 (9:16 Vertical MP4)",
        "audio_attached": has_audio,
        "output_mp4": str(target),
        "size_bytes": target.stat().st_size,
    }


def generate_ebook_pdf(
    title: str,
    subtitle: str = "Executive Field Guide — Mauritius & Global Operators",
    chapters_csv: str = "Executive Thesis,Zero-Coding Architecture,14-Day Deployment Playbook,Monetization & Licensing Checklist",
    beacons_url: str = "https://beacons.ai/yourhandle",
    theme: str = "hypercubes_dark",
    output_pdf: str = "",
) -> dict[str, Any]:
    """(/write-ebook) Generate a high-contrast dark-mode 'Hypercubes' (or light executive) PDF ebook via PyMuPDF ready for Beacons/Gumroad."""
    import pymupdf

    out_dir = OUTPUT_DIR / "ebooks"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = Path(output_pdf) if output_pdf else (out_dir / f"{_slug(title)}_{int(time.time())}.pdf")
    chapters = [c.strip() for c in chapters_csv.split(",") if c.strip()]

    dark = theme != "executive_paper"
    bg_hex = "#0B0D12" if dark else "#FFFFFF"
    fg_hex = "#EAECEF" if dark else "#0F172A"
    sub_hex = "#94A3B8" if dark else "#475569"
    accent = "#00F5D4" if dark else "#9A6B16"
    quote_bg = "#141824" if dark else "#F8FAFC"
    quote_bdr = "#FF007F" if dark else "#9A6B16"

    chapters_html = "".join(
        f"<div style='page-break-before:always;'>"
        f"<p style='font-size:10pt;letter-spacing:2px;color:{accent};text-transform:uppercase;'>Chapter {i}</p>"
        f"<h2 style='font-size:19pt;margin:4px 0 14px;color:{fg_hex};border-left:4px solid {accent};padding-left:10px;'>{html.escape(ch)}</h2>"
        f"<p style='font-size:11pt;line-height:1.65;color:{fg_hex};'>"
        f"Built from 20+ years of IT operations and productized architecture leadership. "
        f"This chapter breaks down the exact governance rules, cost-control checkpoints, and delegation templates "
        f"required to execute <strong>{html.escape(ch)}</strong> without writing routine boilerplate code or surrendering IP sovereignty.</p>"
        f"<div style='background:{quote_bg};border-left:4px solid {quote_bdr};padding:12px 14px;margin:16px 0;color:{sub_hex};font-style:italic;'>"
        f"Executive Rule: Package once, white-label via tenant.config.json, and price on measurable business outcomes — never by the hour.</div>"
        f"<ul style='font-size:10.5pt;line-height:1.6;color:{fg_hex};'>"
        f"<li>Audit current baseline cost and lock-in exposure in under 48 hours.</li>"
        f"<li>Standardize multi-tenant configuration via <code>tenant.config.json</code>.</li>"
        f"<li>Price deliverables strictly on measurable business outcomes (MUR / EUR / USD).</li>"
        f"</ul></div>"
        for i, ch in enumerate(chapters, start=1)
    )

    doc_html = f"""
    <html><body style="font-family:Helvetica,Arial,sans-serif;color:{fg_hex};">
      <div style="padding-top:110px;">
        <p style="font-size:10pt;letter-spacing:3px;color:{accent};text-transform:uppercase;">aiDeven Executive Editions</p>
        <h1 style="font-size:27pt;margin:10px 0 12px;color:{accent};border-bottom:2px solid {accent};padding-bottom:10px;">{html.escape(title)}</h1>
        <p style="font-size:13pt;color:{sub_hex};margin-bottom:36px;">{html.escape(subtitle)}</p>
        <p style="font-size:11pt;color:{fg_hex};"><strong>Author:</strong> Karuna Deven Pawaray</p>
        <div style="margin-top:42px;padding:16px;background:{quote_bg};border:1px solid {accent};text-align:center;">
          <p style="margin:0;font-size:10.5pt;color:{fg_hex};"><strong>Get the full AI Agent Skill Pack &amp; Soundtrack by The Hypercubes:</strong></p>
          <p style="margin:6px 0 0;font-size:11pt;color:{accent};">{html.escape(beacons_url)}</p>
        </div>
      </div>
      {chapters_html}
    </body></html>
    """

    story = pymupdf.Story(html=doc_html)
    writer = pymupdf.DocumentWriter(str(target))
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (54, 54, -54, -54)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()

    if dark:
        doc = pymupdf.open(str(target))
        for page in doc:
            page.draw_rect(page.rect, color=(11 / 255, 13 / 255, 18 / 255), fill=(11 / 255, 13 / 255, 18 / 255), overlay=False)
        doc.saveIncr()
        doc.close()

    return {
        "ok": True,
        "title": title,
        "theme": theme,
        "chapters_count": len(chapters),
        "output_pdf": str(target),
        "size_bytes": target.stat().st_size,
        "ready_for": "Beacons / Gumroad direct upload",
    }


def package_whitelabel_skill_pack(
    pack_name: str = "aiDeven_WhiteLabel_Skill_Pack",
    output_zip: str = "",
) -> dict[str, Any]:
    """(/whitelabel-skills) Package all modular SKILL.md + tools.py into a clean, buyer-ready downloadable ZIP for Beacons."""
    out_dir = OUTPUT_DIR / "products"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = Path(output_zip) if output_zip else (out_dir / f"{_slug(pack_name)}_{int(time.time())}.zip")
    skills_root = ROOT_DIR / "skills"

    included: list[str] = []
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "QUICKSTART.md",
            f"# {pack_name}\n\n"
            "Ready-to-deploy modular AI Agent Skill Pack (SKILL.md + Python toolkits).\n"
            "1. Copy `.env.example` to `.env` and set your API keys.\n"
            "2. Import any `skills/<name>/tools.py` into your agent runtime.\n"
            "3. Customize `tenant.config.example.json` for each client deployment.\n",
        )
        zf.writestr(
            "COMMERCIAL_LICENSE.md",
            "Single-Organization Commercial License — White-label deployment permitted for internal and client projects. Redistribution of raw source pack prohibited without buyout license.\n",
        )
        tenant_ex = ROOT_DIR / "copilot" / "tenant.config.example.json"
        if tenant_ex.exists():
            zf.write(tenant_ex, "tenant.config.example.json")
            included.append("tenant.config.example.json")
        for f in sorted(skills_root.rglob("*")):
            if f.is_file() and f.suffix in {".md", ".py"} and "__pycache__" not in f.parts:
                arc = f"skills/{f.relative_to(skills_root).as_posix()}"
                zf.write(f, arc)
                included.append(arc)

    return {
        "ok": True,
        "pack_name": pack_name,
        "files_bundled": len(included) + 2,
        "output_zip": str(target),
        "size_bytes": target.stat().st_size,
        "suggested_beacons_price": "$49 – $149 USD (or Rs 2,250 – Rs 6,850 MUR)",
    }


def build_dm_funnel(
    keyword: str = "HYPER",
    lead_magnet: str = "Executive AI & Hypercubes Starter Kit",
    beacons_url: str = "https://beacons.ai/yourhandle",
    language: str = "both",
) -> dict[str, Any]:
    """(/dm-funnel) Generate keyword-triggered Instagram/WhatsApp DM auto-reply flows & webhook config."""
    kw = keyword.strip().upper() or "HYPER"
    en = {
        "post_cta": f"Comment '{kw}' below and I'll DM you the {lead_magnet} link automatically.",
        "dm_1_instant": f"Hey! Here is your {lead_magnet}: {beacons_url} — zero fluff, ready to use today.",
        "dm_2_followup_24h": f"Quick check-in — did you grab the {lead_magnet}? If you want the white-label version or a 48h audit, reply 'AUDIT'.",
    }
    fr = {
        "post_cta": f"Commentez « {kw} » ci-dessous et je vous envoie le lien ({lead_magnet}) en DM automatiquement.",
        "dm_1_instant": f"Bonjour ! Voici votre accès {lead_magnet} : {beacons_url} — prêt à l'emploi.",
        "dm_2_followup_24h": f"Petit suivi — avez-vous testé le {lead_magnet} ? Répondez « AUDIT » si vous souhaitez la version marque blanche.",
    }
    webhook_rule = {
        "trigger_channel": ["instagram_comment", "whatsapp_inbound"],
        "match_keyword_case_insensitive": kw,
        "reply_template": en["dm_1_instant"],
        "checkout_url": beacons_url,
        "tag_lead": f"dm_funnel_{kw.lower()}",
    }
    out: dict[str, Any] = {"keyword": kw, "lead_magnet": lead_magnet, "beacons_url": beacons_url, "webhook_rule": webhook_rule}
    if language in ("en", "both"):
        out["flow_en"] = en
    if language in ("fr", "both"):
        out["flow_fr"] = fr
    return out


TOOLS = {
    "write_video_script": write_video_script,
    "render_local_video": render_local_video,
    "generate_ebook_pdf": generate_ebook_pdf,
    "package_whitelabel_skill_pack": package_whitelabel_skill_pack,
    "build_dm_funnel": build_dm_funnel,
}
