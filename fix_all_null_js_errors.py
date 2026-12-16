import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Fix setContentTab null-check
c = c.replace(
    "function setContentTab(tab, btn) {\n      btn.parentElement.querySelectorAll('.tab-btn')",
    "function setContentTab(tab, btn) {\n      if (!btn) return;\n      if (btn.parentElement) btn.parentElement.querySelectorAll('.tab-btn')"
)

# 2. Fix renderAssetPortfolio null-check
c = c.replace(
    "function renderAssetPortfolio() {\n      const list = document.getElementById('assetPortfolioList');\n      const assets = briefData?.owned_assets || [];\n      if (!assets.length || list.children.length) return;",
    "function renderAssetPortfolio() {\n      const list = document.getElementById('assetPortfolioList');\n      if (!list) return;\n      const assets = briefData?.owned_assets || [];\n      if (!assets.length || (list.children && list.children.length)) return;"
)

# 3. Fix loadAutopilotStatus null-check
c = c.replace(
    "async function loadAutopilotStatus() {\n      const r = await fetch('/api/deals/autopilot/status');\n      const d = await r.json();\n      document.getElementById('apStartBtn').style.display = d.running ? 'none' : 'inline-block';",
    "async function loadAutopilotStatus() {\n      const startBtn = document.getElementById('apStartBtn');\n      if (!startBtn) return;\n      const r = await fetch('/api/deals/autopilot/status');\n      const d = await r.json();\n      startBtn.style.display = d.running ? 'none' : 'inline-block';"
)

# 4. Fix searchProspects null-check
c = c.replace(
    "async function searchProspects() {\n      prospectsLoaded = true;\n      const q = document.getElementById('prospectSearch').value.trim();",
    "async function searchProspects() {\n      const qInp = document.getElementById('prospectSearch');\n      if (!qInp) return;\n      prospectsLoaded = true;\n      const q = qInp.value.trim();"
)

# 5. Fix generateDealDraft null-check
c = c.replace(
    "function generateDealDraft() {\n      const company = document.getElementById('dealCompany').value.trim() || 'Mauritius SME';",
    "function generateDealDraft() {\n      const compInp = document.getElementById('dealCompany');\n      if (!compInp) return;\n      const company = compInp.value.trim() || 'Mauritius SME';"
)

# 6. Make loadMorningBrief elements null-safe
c = c.replace(
    "document.getElementById('dateLabel').textContent = `${briefData.date_label} · ${briefData.local_time} MUT`;",
    "const dl = document.getElementById('dateLabel'); if (dl) dl.textContent = `${briefData.date_label} · ${briefData.local_time} MUT`;"
)
c = c.replace(
    "document.getElementById('greeting').textContent = briefData.greeting;",
    "const gr = document.getElementById('greeting'); if (gr) gr.textContent = briefData.greeting;"
)
c = c.replace(
    "document.getElementById('capClients').textContent =",
    "const cc = document.getElementById('capClients'); if (cc) cc.textContent ="
)
c = c.replace(
    "document.getElementById('capHours').textContent =",
    "const ch = document.getElementById('capHours'); if (ch) ch.textContent ="
)
c = c.replace(
    "document.getElementById('capMrr').textContent =",
    "const cm = document.getElementById('capMrr'); if (cm) cm.textContent ="
)
c = c.replace(
    "document.getElementById('capSlots').textContent =",
    "const cs = document.getElementById('capSlots'); if (cs) cs.textContent ="
)
c = c.replace(
    "document.getElementById('capArc').style.strokeDashoffset =",
    "const ca = document.getElementById('capArc'); if (ca) ca.style.strokeDashoffset ="
)
c = c.replace(
    "document.getElementById('approvalBadge').textContent =",
    "const ab = document.getElementById('approvalBadge'); if (ab) ab.textContent ="
)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Applied null-checks across all JS functions successfully!")
