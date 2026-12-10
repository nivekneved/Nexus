# SKILL 10: `content_monetizer` (Zero-Budget Video, Ebook, Music & DM Funnel Engine)

## PURPOSE
Turn Karuna Deven Pawaray's existing creative and technical assets — **The Hypercubes** music catalog, **Beacons** digital storefront, ebooks, and white-label AI Agent Skills — into an automated daily sales funnel without spending a rupee on paid SaaS tools.

## HARDWARE & COST CONSTRAINTS
- **Environment:** Windows 11 (MateBook D 16, i9-13900H, 16GB RAM) — uses local `FFmpeg` for 9:16 vertical MP4 rendering, `PyMuPDF` for minimalist high-contrast PDF ebooks, and `zipfile` for white-label skill packs.
- **Zero-Ad-Spend Rule:** Every asset routes traffic directly to Beacons, music links, or keyword DM triggers.

## TRIGGER COMMANDS & TOOLS
1. `/video-script` → `write_video_script(topic, track_name, offer_cta, duration_sec=45, language="both")`
2. `/render-video` → `render_local_video(title, caption_text, audio_path="", output_mp4="", duration_sec=15)`
3. `/write-ebook` → `generate_ebook_pdf(title, subtitle, chapters_csv, output_pdf="")`
4. `/whitelabel-skills` → `package_whitelabel_skill_pack(pack_name, output_zip="")`
5. `/dm-funnel` → `build_dm_funnel(keyword="HYPER", lead_magnet, beacons_url, language="both")`
