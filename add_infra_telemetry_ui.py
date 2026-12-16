import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Clean up duplicate comment line above stage 2
c = c.replace("<!-- STAGE 2: DEAL & CASHFLOW DESK -->\n    \n    <!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->", "<!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->")
c = c.replace("<!-- STAGE 2: DEAL & CASHFLOW DESK -->", "")

# 2. Define Card HTML for Active Projects & Cloud Infrastructure Telemetry
infra_card_html = """
        <!-- 3b. Active Projects & Cloud Infrastructure Telemetry -->
        <div class="card span-12" style="grid-column: span 12;">
          <div class="card-head">
            <span class="card-title">Active Projects &amp; Infrastructure Telemetry (TravelLounge, Med360, Enn Revenn Sourir)</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">3 Core Projects Online</span>
          </div>
          <div id="activeProjectsInfraGrid" style="display:grid; grid-template-columns: repeat(3, 1fr); gap:12px;">
            <div style="font-size:0.86rem; color:var(--muted); font-style:italic;">Loading infrastructure telemetry...</div>
          </div>
        </div>
"""

pos_card3 = c.find('<!-- 3. Creator Business Brief (Bandwidth Shield) -->')
if pos_card3 != -1:
    pos_card3_end = c.find('</div>\n        </div>', pos_card3)
    if pos_card3_end != -1:
        insert_pos = pos_card3_end + len('</div>\n        </div>')
        c = c[:insert_pos] + "\n\n" + infra_card_html + c[insert_pos:]

# 3. Add JS snippet in loadMorningBrief to populate activeProjectsInfraGrid
infra_js = """
      // Infrastructure Telemetry for 3 Core Projects
      if (briefData.active_projects_infra) {
        const grid = document.getElementById('activeProjectsInfraGrid');
        if (grid) {
          grid.innerHTML = '';
          for (const p of briefData.active_projects_infra) {
            const box = document.createElement('div');
            box.style.cssText = 'padding:14px; border-radius:10px; border:1px solid var(--border); background:rgba(128,128,128,0.04); display:flex; flex-direction:column; justify:space-between;';

            const sb = p.supabase || {};
            const neon = p.neon_postgres || {};
            const host = p.hosting || {};

            box.innerHTML = `
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; border-bottom:1px solid var(--border); padding-bottom:6px;">
                <div>
                  <strong style="font-size:1.05rem; color:var(--accent);">${escHtml(p.name)}</strong>
                  <div style="font-size:0.78rem; color:var(--muted);">${escHtml(p.domain)}</div>
                </div>
                <span class="badge" style="background:var(--emerald-soft); color:var(--emerald);">${escHtml(host.status_label || 'Live')}</span>
              </div>

              <div style="display:grid; gap:6px; font-size:0.82rem;">
                <div class="stat-row">
                  <span class="stat-k">Supabase DB</span>
                  <span class="stat-v" style="color:var(--emerald);">${sb.db_used_mb} MB / ${sb.db_limit_mb} MB (${sb.usage_pct}%)</span>
                </div>
                <div class="stat-row">
                  <span class="stat-k">Storage Buckets</span>
                  <span class="stat-v">${sb.storage_mb} MB Files</span>
                </div>
                <div class="stat-row">
                  <span class="stat-k">Neon Lakebase</span>
                  <span class="stat-v">${neon.compute_gb} GB (${neon.scale_to_zero})</span>
                </div>
                <div class="stat-row">
                  <span class="stat-k">Stack</span>
                  <span class="stat-v" style="font-size:0.75rem; color:var(--muted);">${escHtml(p.tech_stack)}</span>
                </div>
              </div>
            `;
            grid.appendChild(box);
          }
        }
      }
"""

pos_load_brief = c.find('async function loadMorningBrief()')
if pos_load_brief != -1:
    pos_mau_alert = c.find('// Mauritius Weather Alerts', pos_load_brief)
    if pos_mau_alert != -1:
        c = c[:pos_mau_alert] + infra_js + "\n\n      " + c[pos_mau_alert:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added Active Projects Infrastructure Telemetry card successfully!")
