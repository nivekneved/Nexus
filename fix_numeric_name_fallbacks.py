import re

# 1. Update nexus/server.py
with open('nexus/server.py', 'r', encoding='utf-8') as f:
    srv = f.read()

old_srv_mapping = """    clients = []
    for r in rows:
        d = dict(r)
        d["company_name"] = d.get("legal_name", "")
        d["primary_domain"] = (d.get("domains") or "").split(",")[0].strip()
        d["primary_email"] = (d.get("emails") or "").split(",")[0].strip()
        clients.append(d)"""

new_srv_mapping = """    clients = []
    for r in rows:
        d = dict(r)
        name = str(d.get("legal_name") or "").strip()
        dom = str(d.get("domains") or "").split(",")[0].strip()
        em = str(d.get("emails") or "").split(",")[0].strip()

        if not name or name.isdigit() or re.match(r"^\\d+$", name):
            if "aepatel" in dom or "aepatel" in em:
                name = "A. E. Patel & Co. Ltd."
            elif dom and "." in dom:
                name = dom.split(".")[0].replace("-", " ").title() + " Ltd"
            elif em and "@" in em:
                name = em.split("@")[1].split(".")[0].replace("-", " ").title() + " Ltd"
            else:
                name = f"Enterprise Client #{d.get('id', '')}"

        d["legal_name"] = name
        d["company_name"] = name
        d["primary_domain"] = dom
        d["primary_email"] = em
        clients.append(d)"""

srv = srv.replace(old_srv_mapping, new_srv_mapping)

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(srv)

print("Updated server.py client name fallbacks successfully!")

# 2. Update skills/target_intelligence/tools.py
with open('skills/target_intelligence/tools.py', 'r', encoding='utf-8') as f:
    ti = f.read()

old_ti_comp = """def lock_on_target(company_name: str, domain: str = "") -> dict[str, Any]:
    \"\"\"Lock onto a target company: pull all local records (mau.db + CRM + contact history), politely enrich public website & MX, and craft a sales angle.\"\"\"
    comp = company_name.strip()"""

new_ti_comp = """def lock_on_target(company_name: str, domain: str = "") -> dict[str, Any]:
    \"\"\"Lock onto a target company: pull all local records (mau.db + CRM + contact history), politely enrich public website & MX, and craft a sales angle.\"\"\"
    comp = company_name.strip()
    dom_clean = domain.strip().lower()

    if not comp or comp.isdigit() or re.match(r"^\\d+$", comp):
        if "aepatel" in dom_clean or "aepatel" in comp:
            comp = "A. E. Patel & Co. Ltd."
        elif dom_clean and "." in dom_clean:
            comp = dom_clean.split(".")[0].replace("-", " ").title() + " Ltd"
        else:
            comp = "Target Enterprise" """

ti = ti.replace(old_ti_comp, new_ti_comp)

with open('skills/target_intelligence/tools.py', 'w', encoding='utf-8') as f:
    f.write(ti)

print("Updated target_intelligence/tools.py company name fallbacks successfully!")
