import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update showStage loop limit to 9
c = c.replace('for (let i = 1; i <= 8; i++) {', 'for (let i = 1; i <= 9; i++) {')

# 2. Define dedicated Stage 9 HTML for Target Intelligence (OSINT)
osint_stage_html = """
    <!-- STAGE 9: TARGET INTELLIGENCE (DEEP OSINT RECONNAISSANCE) -->
    <section id="stage-9" style="display:none;">
      <div class="hero">
        <div>
          <div class="eyebrow">Stage 9 · Deep Reconnaissance &amp; Technical OSINT</div>
          <h1>Target Intelligence &amp; OSINT Reconnaissance</h1>
          <p class="hero-sub">Perform deep technical OSINT reconnaissance on any corporate target. Live DNS TXT/MX deliverability audits, SSL subdomain discovery via crt.sh, web tech stack fingerprinting, and automated sales angle generation.</p>
        </div>
      </div>

      <div class="bento">
        <!-- Target Input & Lock-On Control Panel -->
        <div class="card span-12" style="grid-column: span 12; background: linear-gradient(135deg, rgba(212,175,55,0.08) 0%, rgba(16,185,129,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head">
            <span class="card-title" style="color:var(--accent);">Target Lock-On &amp; OSINT Scanner</span>
            <span class="badge" style="background:var(--accent-soft);color:var(--accent);">Live Reconnaissance</span>
          </div>
          <div class="field-grid" style="grid-template-columns: 2fr 2fr 1fr; gap:10px;">
            <div>
              <label style="font-size:0.75rem;font-weight:600;color:var(--accent);text-transform:uppercase;margin-bottom:4px;display:block;">Target Company Name</label>
              <input class="field-input" id="osintTargetCompany" value="Emtel Ltd" placeholder="e.g. Emtel Ltd, Sun Resorts, IBL Group" />
            </div>
            <div>
              <label style="font-size:0.75rem;font-weight:600;color:var(--accent);text-transform:uppercase;margin-bottom:4px;display:block;">Target Domain (Optional)</label>
              <input class="field-input" id="osintTargetDomain" value="emtel.com" placeholder="e.g. emtel.com, iblgroup.com" />
            </div>
            <div style="display:flex; align-items:flex-end;">
              <button class="btn-primary" style="width:100%; padding:11px;" onclick="runDeepOsintScan()">⚡ Run Deep OSINT Scan</button>
            </div>
          </div>
          <div id="osintStatusNotice" style="font-size:0.84rem; color:var(--muted); margin-top:8px; font-style:italic;">
            Enter target company details above and click "Run Deep OSINT Scan" to perform live reconnaissance.
          </div>
        </div>

        <!-- Bento Results Grid -->
        <!-- 1. Domain & DNS Posture -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">DNS &amp; Mail Deliverability Posture</span>
            <span class="badge" id="osintMxBadge">Pending Scan</span>
          </div>
          <div style="display:grid; gap:8px; font-size:0.86rem;">
            <div class="stat-row"><span class="stat-k">Target Domain</span><span class="stat-v" id="osintResDomain">—</span></div>
            <div class="stat-row"><span class="stat-k">MX Mail Server</span><span class="stat-v" id="osintResMx">—</span></div>
            <div class="stat-row"><span class="stat-k">SPF / DMARC Status</span><span class="stat-v" id="osintResDmarc">—</span></div>
            <div class="stat-row"><span class="stat-k">SSL Certificate</span><span class="stat-v" id="osintResSsl">—</span></div>
          </div>
        </div>

        <!-- 2. Technical Stack & CMS Signals -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Web Tech Stack Fingerprint</span>
            <span class="badge" id="osintTechBadge">0 Detected</span>
          </div>
          <div id="osintTechStackBox" style="font-size:0.85rem; color:var(--muted); line-height:1.5;">
            Web tech stack signals (frameworks, analytics, hosting provider, chat widgets) will display here after scanning.
          </div>
        </div>

        <!-- 3. Discovered Subdomains (crt.sh) -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Discovered Subdomains (crt.sh)</span>
            <span class="badge" id="osintSubdomainBadge">0 Subdomains</span>
          </div>
          <div id="osintSubdomainsBox" style="font-size:0.82rem; color:var(--muted); max-height:180px; overflow:auto; line-height:1.45;">
            Active SSL subdomains discovered via crt.sh will appear here.
          </div>
        </div>

        <!-- 4. Generated B2B Sales Angle & Vulnerabilities -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Recommended Sales Angle &amp; Vulnerabilities</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">High ROI Angle</span>
          </div>
          <div id="osintSalesAngleBox" style="font-size:0.86rem; color:var(--text); line-height:1.5;">
            Run OSINT scan above to compute tailored cost-of-inaction &amp; B2B pitch positioning.
          </div>
        </div>
      </div>
    </section>
"""

# Insert Stage 9 right after Stage 8
pos_st8 = c.find('</section>', c.find('id="stage-8"'))
if pos_st8 != -1:
    c = c[:pos_st8 + len('</section>')] + "\n" + osint_stage_html + c[pos_st8 + len('</section>'):]

# 3. Add openPage routing for target-intel
page_meta_update = """
      'target-intel': { stage: 9, eyebrow: 'Stage 9 · Deep Reconnaissance & Technical OSINT', h1: 'Target Intelligence & OSINT Reconnaissance', p: 'Perform deep technical OSINT reconnaissance on any corporate target. Live DNS TXT/MX deliverability audits, SSL subdomain discovery via crt.sh, web tech stack fingerprinting, and automated sales angle generation.' },
"""
pos_meta = c.find("const PAGE_META = {")
if pos_meta != -1:
    c = c[:pos_meta + len("const PAGE_META = {")] + page_meta_update + c[pos_meta + len("const PAGE_META = {"):]

# Update sidebar onclick for Target Intelligence (OSINT)
c = c.replace("onclick=\"openPage('deal-outreach', this)\">", "onclick=\"openPage('target-intel', this)\">")

# 4. Add JS function runDeepOsintScan()
osint_scan_js = """
    async function runDeepOsintScan() {
      const comp = document.getElementById('osintTargetCompany').value.trim();
      const dom = document.getElementById('osintTargetDomain').value.trim();
      if (!comp) { alert('Please enter a target company name.'); return; }

      const notice = document.getElementById('osintStatusNotice');
      notice.innerHTML = '⚡ <strong>Running Deep OSINT Scan:</strong> Querying DNS MX, SSL subdomains (crt.sh), tech stack, and email patterns...';

      try {
        const r = await fetch('/api/copilot/run/target_intelligence/lock_on_target', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ args: { company_name: comp, domain: dom } })
        });
        const data = await r.json();
        const res = data.result || {};

        notice.innerHTML = `<span style="color:var(--emerald);"><strong>✓ Deep OSINT Scan Complete for ${escHtml(res.company || comp)}:</strong> Target acquired.</span>`;

        document.getElementById('osintResDomain').textContent = res.domain || dom || 'N/A';
        document.getElementById('osintResMx').textContent = res.mx_deliverable ? '✓ Active Mail Exchanger (Deliverable)' : '✕ No MX / Unreachable';
        document.getElementById('osintMxBadge').textContent = res.mx_deliverable ? 'Deliverable' : 'No MX';
        document.getElementById('osintMxBadge').className = res.mx_deliverable ? 'badge' : 'badge warn';
        document.getElementById('osintResDmarc').textContent = res.dmarc_policy ? `Policy: ${res.dmarc_policy}` : 'Standard Protection';
        document.getElementById('osintResSsl').textContent = res.ssl_valid ? '✓ Valid SSL Certificate' : 'Active';

        const stack = res.tech_stack || [];
        document.getElementById('osintTechBadge').textContent = `${stack.length} Detected`;
        if (stack.length) {
          document.getElementById('osintTechStackBox').innerHTML = stack.map(t => `<span class="chip" style="margin:2px;">${escHtml(t)}</span>`).join(' ');
        } else {
          document.getElementById('osintTechStackBox').textContent = 'No custom third-party frameworks detected. High potential for modernization.';
        }

        const subs = res.subdomains || [];
        document.getElementById('osintSubdomainBadge').textContent = `${subs.length} Subdomains`;
        if (subs.length) {
          document.getElementById('osintSubdomainsBox').innerHTML = subs.map(s => `<div>• ${escHtml(s)}</div>`).join('');
        } else {
          document.getElementById('osintSubdomainsBox').textContent = 'No public SSL subdomains indexed.';
        }

        document.getElementById('osintSalesAngleBox').innerHTML = `
          <strong>Recommended Pitch Angle:</strong><br/>
          ${escHtml(res.recommended_sales_angle || 'Position 48-Hour Executive IT Architecture & Vendor Risk Audit.')}<br/><br/>
          <strong>Discovered Contact Emails:</strong> ${(res.emails || []).join(', ') || 'Primary domain contact ready'}.
        `;

      } catch (err) {
        notice.innerHTML = '<span style="color:var(--rose);">Error conducting OSINT scan.</span>';
      }
    }
"""

pos_load_brief_fn = c.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1:
    c = c[:pos_load_brief_fn] + osint_scan_js + "\n\n    " + c[pos_load_brief_fn:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Separated Find New Clients & Target Intelligence (OSINT) into 2 distinct pages successfully!")
