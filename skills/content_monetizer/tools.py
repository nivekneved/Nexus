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

DEVEN_BRAND = {
    "creator": "Karuna Deven Pawaray",
    "title": "Senior IT Operations Leader & Fractional CTO (20+ yrs, Mauritius & Malaysia)",
    "beacons_url": "https://beacons.ai/powerray",
    "spotify_url": "https://open.spotify.com/artist/7nAu9MXbHlEBlquRebr75I",
    "linkedin_url": "https://www.linkedin.com/in/devenpawaray",
    "linkedin_urls": [
        "https://www.linkedin.com/in/devenpawaray",
        "https://mu.linkedin.com/in/devenpawaray",
        "https://mu.linkedin.com/in/pawaray-deven-715790b2/fr",
        "https://mu.linkedin.com/in/kevinadlib",
    ],
    "email": "devenpawaray@gmail.com",
    "whatsapp": "+230 5816 9420",
    "binance_pay_id": "1281989020",
    "default_track": "The Hypercubes — Poem to the World (Vibgyor, 2003)",
}

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:48] or "asset"

def write_b2b_vsl_script(
    topic: str,
    offer_cta: str = "Comment AUDIT or visit beacons.ai/powerray",
    duration_sec: int = 60,
    language: str = "both",
    track_name: str = "The Hypercubes — Poem to the World",
) -> dict[str, Any]:
    """Write a crisp, short-paragraph EN/FR video script matching Deven's minimalist executive style, paired with The Hypercubes original audio."""
    d = max(30, min(int(duration_sec), 90))
    en = (
        f"# 9:16 Executive Video Script ({d}s) — {topic}\n"
        f"**Soundtrack:** {track_name} (100% owned · Ad Lib Records, Mauritius)\n\n"
        f"**0–6s [HOOK]**\n"
        f"Most businesses in Mauritius overpay by 40% on {topic}.\n\n"
        f"**6–22s [THE REAL PROBLEM]**\n"
        f"Agencies sell 6-month custom builds and lock you into their servers.\n\n"
        f"You don't need more code. You need clean ownership.\n\n"
        f"**22–44s [THE AIDEVEN PLAY]**\n"
        f"With aiDeven — the first 100% Mauritian-first sovereign AI — we audit your stack in 48 hours.\n\n"
        f"Then we deploy proven white-label systems in 14 days. Full code ownership. DPA 2017 compliant.\n\n"
        f"**44–{d}s [CTA]**\n"
        f"{offer_cta}.\n\n"
        f"Direct WhatsApp: {DEVEN_BRAND['whatsapp']} · {DEVEN_BRAND['beacons_url']}\n"
    )
    fr = (
        f"# Script Vidéo 9:16 ({d}s) — {topic}\n"
        f"**Musique :** {track_name} (100 % originale · Ad Lib Records, Maurice)\n\n"
        f"**0–6s [ACCROCHE]**\n"
        f"La plupart des entreprises à Maurice paient 40 % trop cher sur {topic}.\n\n"
        f"**6–22s [LE VRAI PROBLÈME]**\n"
        f"Les agences vendent 6 mois de développement sur mesure et vous enferment chez elles.\n\n"
        f"Vous n'avez pas besoin de plus de code. Vous avez besoin de souveraineté.\n\n"
        f"**22–44s [LA MÉTHODE AIDEVEN]**\n"
        f"Avec aiDeven — la première IA souveraine 100 % mauricienne — nous auditons vos risques en 48h.\n\n"
        f"Puis nous déployons en marque blanche sous 14 jours. Propriété totale. Conforme DPA 2017.\n\n"
        f"**44–{d}s [CTA]**\n"
        f"{offer_cta}.\n\n"
        f"WhatsApp direct : {DEVEN_BRAND['whatsapp']} · {DEVEN_BRAND['beacons_url']}\n"
    )
    out: dict[str, Any] = {
        "topic": topic,
        "duration_sec": d,
        "cta": offer_cta,
        "soundtrack": track_name,
        "style": "Minimalist · Short Paragraphs · 100% aiDeven",
    }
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

def generate_board_briefing_pdf(
    title: str,
    subtitle: str = "Minimalist Executive Playbook & ROI Brief",
    strategic_points_csv: str = "Current Risk Baseline,Technical Debt Consolidation,14-Day Deployment Roadmap,Financial ROI & Payback Period",
    contact_url: str = "https://beacons.ai/powerray",
    theme: str = "obsidian_gold",
    output_pdf: str = "",
) -> dict[str, Any]:
    """(/board-briefing) Generate a minimalist, short-paragraph luxury PDF ebook/briefing in Deven's obsidian-gold-cyan style (or executive_paper)."""
    import pymupdf

    out_dir = OUTPUT_DIR / "deal_assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = Path(output_pdf) if output_pdf else (out_dir / f"{_slug(title)}_{int(time.time())}.pdf")
    chapters = [c.strip() for c in strategic_points_csv.split(",") if c.strip()]

    dark = theme != "executive_paper"
    fg_hex = "#F1F5F9" if dark else "#0F172A"
    sub_hex = "#94A3B8" if dark else "#475569"
    accent = "#D4AF37" if dark else "#09315D"
    cyan = "#00F5D4" if dark else "#0F766E"
    quote_bg = "#111827" if dark else "#F8FAFC"

    chapters_html = "".join(
        f"<div style='page-break-before:always;'>"
        f"<p style='font-size:9pt;letter-spacing:2.5px;color:{cyan};text-transform:uppercase;margin:0;'>Chapter {i:02d}</p>"
        f"<h2 style='font-size:19pt;margin:6px 0 14px;color:{accent};border-left:4px solid {accent};padding-left:12px;'>{html.escape(ch)}</h2>"
        f"<p style='font-size:11pt;line-height:1.65;color:{fg_hex};margin:0 0 12px;'>"
        f"<strong>{html.escape(ch)}</strong> is built for speed, clarity, and total ownership.</p>"
        f"<p style='font-size:11pt;line-height:1.65;color:{fg_hex};margin:0 0 14px;'>"
        f"Skip 6-month agency lock-in. Deploy proven architecture in 14 days with full Mauritius Data Protection Act 2017 compliance.</p>"
        f"<div style='background:{quote_bg};border-left:3px solid {cyan};padding:12px 14px;margin:14px 0;color:{sub_hex};'>"
        f"<strong style='color:{accent};'>Executive Rule:</strong> Own your repo, your data, and your margin from Day 1.</div>"
        f"<ul style='font-size:10.5pt;line-height:1.7;color:{fg_hex};margin:12px 0 0 18px;'>"
        f"<li>48-hour flat-fee audit — zero surprise hourly bills.</li>"
        f"<li>White-label ready (`tenant.config.json`) — build once, license repeatedly.</li>"
        f"<li>100% sovereign local-first stack powered by aiDeven.</li>"
        f"</ul></div>"
        for i, ch in enumerate(chapters, start=1)
    )

    doc_html = f"""
    <html><body style="font-family:Helvetica,Arial,sans-serif;color:{fg_hex};">
      <div style="padding-top:96px;">
        <p style="font-size:9.5pt;letter-spacing:3px;color:{cyan};text-transform:uppercase;margin:0;">aiDeven · First 100% Mauritian-First Sovereign AI</p>
        <h1 style="font-size:26pt;margin:10px 0 12px;color:{accent};border-bottom:2px solid {accent};padding-bottom:10px;">{html.escape(title)}</h1>
        <p style="font-size:12.5pt;color:{sub_hex};margin:0 0 28px;">{html.escape(subtitle)}</p>
        <p style="font-size:11pt;color:{fg_hex};margin:0 0 8px;"><strong>Author:</strong> {DEVEN_BRAND['creator']}</p>
        <p style="font-size:10pt;color:{sub_hex};margin:0 0 32px;">{DEVEN_BRAND['title']} · Mauritius (EN · FR · Kreol Morisien)</p>
        <div style="margin-top:24px;padding:16px;background:{quote_bg};border:1px solid {accent};text-align:center;">
          <p style="margin:0;font-size:10.5pt;color:{fg_hex};"><strong>Storefront &amp; Direct Licensing:</strong> <span style="color:{cyan};">{html.escape(contact_url)}</span></p>
          <p style="margin:6px 0 0;font-size:9.5pt;color:{sub_hex};">Email: {DEVEN_BRAND['email']} · WhatsApp: {DEVEN_BRAND['whatsapp']} · Spotify: The Hypercubes</p>
        </div>
      </div>
      {chapters_html}
    </body></html>
    """

    story = pymupdf.Story(html=doc_html)
    writer = pymupdf.DocumentWriter(str(target))
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (50, 50, -50, -50)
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
            page.draw_rect(page.rect, color=None, fill=(0.031, 0.043, 0.071), overlay=False)
        doc.saveIncr()
        doc.close()

    return {
        "ok": True,
        "title": title,
        "theme": theme,
        "chapters_count": len(chapters),
        "output_pdf": str(target),
        "size_bytes": target.stat().st_size,
        "ready_for": "Beacons (beacons.ai/powerray) direct upload",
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

def build_b2b_sales_sequence(
    target_role: str = "CTO / Director of Operations",
    pain_point: str = "High technical debt and vendor lock-in",
    language: str = "both",
) -> dict[str, Any]:
    """(/b2b-sales-sequence) Generate a multi-step LinkedIn and Email outbound sequence focused on BANT qualification."""
    kw = target_role.strip()
    en = {
        "step_1_linkedin_connection": f"Hi {{FirstName}}, reviewing your profile at {{Company}}. I work with {kw}s in Mauritius to eliminate {pain_point}. Let's connect.",
        "step_2_email_day_1": f"Hi {{FirstName}},\n\nAs a {kw}, I imagine {pain_point} is a growing concern.\n\nI specialize in deploying proven, zero-lock-in architectures in 14 days for Mauritian operators. Would you be open to a 15-min technical sync this week?",
        "step_3_email_day_4": f"Hi {{FirstName}}, following up on my previous note. We recently helped a similar operator cut their deployment time by 80% while ensuring full DPA 2017 compliance. Let me know if you have 15 minutes to review the architecture.",
        "step_4_email_day_7": f"Hi {{FirstName}}, I'll leave this here. If {pain_point} becomes a priority this quarter, you can review my Executive Playbook or book an audit directly here: [Link]. Best, Deven.",
    }
    fr = {
        "step_1_linkedin_connection": f"Bonjour {{FirstName}}, je travaille avec des {kw}s à Maurice pour résoudre {pain_point}. Ravi de me connecter.",
        "step_2_email_day_1": f"Bonjour {{FirstName}},\n\nEn tant que {kw}, j'imagine que {pain_point} est un enjeu majeur.\n\nJe déploie des architectures éprouvées en 14 jours, sans dépendance prestataire, pour les opérateurs mauriciens. Seriez-vous ouvert à un échange de 15 minutes cette semaine ?",
        "step_3_email_day_4": f"Bonjour {{FirstName}}, pour faire suite à mon e-mail : nous avons récemment permis à un opérateur similaire de réduire ses délais de 80 % tout en garantissant la conformité DPA 2017. Avez-vous 15 minutes pour voir l'architecture ?",
        "step_4_email_day_7": f"Bonjour {{FirstName}}, je n'insiste pas. Si {pain_point} devient une priorité ce trimestre, vous pouvez réserver un audit technique ici : [Lien]. Bien à vous, Deven.",
    }

    out: dict[str, Any] = {"target_role": kw, "pain_point": pain_point}
    if language in ("en", "both"):
        out["flow_en"] = en
    if language in ("fr", "both"):
        out["flow_fr"] = fr
    return out

TOOLS = {
    "write_b2b_vsl_script": write_b2b_vsl_script,
    "render_local_video": render_local_video,
    "generate_board_briefing_pdf": generate_board_briefing_pdf,
    "package_whitelabel_skill_pack": package_whitelabel_skill_pack,
    "build_b2b_sales_sequence": build_b2b_sales_sequence,
}
