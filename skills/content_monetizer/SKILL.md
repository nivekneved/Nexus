# SKILL 10: `enterprise_asset_monetizer` (High-Ticket B2B VSL, Board Briefings & MSA Generator)

## PURPOSE
Turn Karuna Deven Pawaray's 20+ years of IT Operations experience into **High-Ticket B2B Commercial Assets**. Replaces low-value B2C concepts (TikToks, ebooks, Beacons links) with enterprise-grade conversion materials designed to close Rs 100k+ software deployments and Rs 60k/mo Fractional CTO retainers.

## HARDWARE & COST CONSTRAINTS
- **Environment:** Windows 11 (MateBook D 16, i9-13900H, 16GB RAM) — uses local `FFmpeg` for 9:16 vertical MP4 rendering, `ReportLab` for executive Board Briefing PDFs, and `zipfile` for secure Data Room IP handoffs.
- **Audience:** C-Level Executives, Board of Directors, SME Founders.

## TRIGGER COMMANDS & TOOLS
1. `/b2b-vsl-script` → `write_b2b_vsl_script(topic, offer_cta, duration_sec=60, language="both")`
2. `/render-video` → `render_local_video(title, caption_text, audio_path="", output_mp4="", duration_sec=15)`
3. `/board-briefing` → `generate_board_briefing_pdf(title, subtitle, strategic_points_csv, output_pdf="")`
4. `/deal-room-zip` → `package_whitelabel_skill_pack(pack_name, output_zip="")`
5. `/b2b-sales-sequence` → `build_b2b_sales_sequence(target_role, pain_point, language="both")`
