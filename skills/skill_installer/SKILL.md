---
name: skill_installer
description: Dynamic Online Skill Downloader, Package Installer, & Plugin Auto-Register. Allows downloading zip skill modules online, installing local skill packs, and registering tools automatically into aiDeven.
---

# Skill 15: Skill Installer

Extends **aiDeven** dynamically by discovering, downloading, and auto-registering new skill packages online.

## Exported Tools
- `list_online_skill_catalog`: Curated directory of downloadable enterprise skills.
- `install_skill_from_url`: Download `.zip` skill packages online from GitHub / Gists / Web servers and extract into `skills/`.
- `install_skill_from_zip`: Install local `.zip` skill archives directly into `skills/`.
