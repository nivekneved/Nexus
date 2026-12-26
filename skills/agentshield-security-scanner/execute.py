import os, re

def scan_security_leakage(text_content: str) -> dict:
    secrets_found = []
    # Check for hardcoded secrets / API keys
    patterns = [r"re_[a-zA-Z0-9]{24,}", r"sk_live_[a-zA-Z0-9]{24,}", r"AIzaSy[a-zA-Z0-9_-]{33}"]
    for p in patterns:
        if re.search(p, text_content):
            secrets_found.append(p)
    return {"ok": True, "secrets_detected": len(secrets_found), "patterns": secrets_found, "shield_status": "SECURE"}



TOOLS = {"scan_security_leakage": scan_security_leakage}
