import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update sidebar item 2 button text
c = c.replace(
    '<button class="menu-link" onclick="showStage(2, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">\n        Find New Clients\n      </button>',
    '<button class="menu-link" onclick="showStage(2, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">\n        Client Status\n      </button>'
)

# 2. Define dedicated Stage 2 HTML for Client Status & Multi-Input Intake
stage2_client_status_html = """
    <!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->
    <section id="stage-2">
      <div class="hero">
        <div>
          <div class="eyebrow">Stage 2 · Client Intake &amp; Auto-Enrichment</div>
          <h1>Client Status &amp; Multi-Input Intake</h1>
          <p class="hero-sub">Upload client lists via CSV text, batch paste, or form intake. <strong>aiDeven</strong> automatically auto-fills missing fields (updated phone numbers, verified emails, DMARC posture) and tracks delivery status.</p>
        </div>
      </div>

      <div class="bento">
        <!-- Top: Multi-Method Intake & Auto-Filler -->
        <div class="card span-12" style="grid-column: span 12; background: linear-gradient(135deg, rgba(16,185,129,0.08) 0%, rgba(212,175,55,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head">
            <span class="card-title">Multi-Method Client Intake &amp; Auto-Fill Engine</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">Auto-Enrich Missing Fields</span>
          </div>

          <div style="display:grid; grid-template-columns: 2fr 1fr; gap:14px; margin-bottom:12px;">
            <div>
              <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Option A: Batch Paste Client CSV / Lines (Company, Domain, Email, Phone)</label>
              <textarea class="field-input" id="intakeRawText" rows="4" style="font-family:monospace; font-size:0.84rem; padding:8px 10px;" placeholder="Sun Resorts, sunresorts.mu, info@sunresorts.mu, +230 402 0000&#10;Lux Island Resorts, luxresorts.com, hr@luxresorts.com&#10;Alteo Limited, alteogroup.com"></textarea>
            </div>
            <div>
              <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Option B: Single Form Intake</label>
              <div style="display:grid; gap:6px;">
                <input class="field-input" id="intakeSingleComp" placeholder="Company Name (e.g. Rogers Ltd)" style="padding:6px 10px; font-size:0.82rem;" />
                <input class="field-input" id="intakeSingleDom" placeholder="Domain (e.g. rogers.mu)" style="padding:6px 10px; font-size:0.82rem;" />
                <input class="field-input" id="intakeSingleEmail" placeholder="Email (Optional)" style="padding:6px 10px; font-size:0.82rem;" />
              </div>
            </div>
          </div>

          <div style="display:flex; justify-content:space-between; align-items:center;">
            <label style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; font-size:0.85rem;">
              <input type="checkbox" id="intakeAutoEnrichCb" checked />
              <strong>Auto-detect &amp; fill missing elements (Updated Phone Numbers, Verified Emails, MX deliverability)</strong>
            </label>
            <button class="btn-primary" style="background:var(--emerald); color:#fff;" onclick="submitClientIntake()">⚡ Intake &amp; Auto-Fill Missing Fields</button>
          </div>

          <div id="intakeNoticeBox" style="font-size:0.84rem; color:var(--muted); margin-top:10px; font-style:italic;">
            Paste client lines or fill the quick form above to intake and auto-enrich missing fields...
          </div>
        </div>

        <!-- Live Client Status Table -->
        <div class="card span-12" style="grid-column: span 12;">
          <div class="card-head">
            <span class="card-title">Client Status Ledger</span>
            <div style="display:flex; gap:8px;">
              <input class="field-input" id="statusSearchInp" placeholder="Filter status..." style="padding:4px 8px; font-size:0.8rem; width:160px;" onkeyup="loadClientStatusLedger()" />
              <button class="chip" onclick="loadClientStatusLedger()">Refresh</button>
            </div>
          </div>

          <div style="max-height:460px; overflow:auto; border:1px solid var(--border); border-radius:10px;">
            <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.86rem;">
              <thead style="background:rgba(128,128,128,0.08); position:sticky; top:0; z-index:2;">
                <tr>
                  <th style="padding:10px 12px;">Company Name</th>
                  <th style="padding:10px 12px;">District</th>
                  <th style="padding:10px 12px;">Primary Email</th>
                  <th style="padding:10px 12px;">Updated Phone</th>
                  <th style="padding:10px 12px;">MX Status</th>
                  <th style="padding:10px 12px;">Intake Status</th>
                  <th style="padding:10px 12px; text-align:right;">Actions</th>
                </tr>
              </thead>
              <tbody id="clientStatusTbody">
                <tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">Loading client status ledger...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
"""

# Replace stage 2 section in index.html
pos_st2 = c.find('<section id="stage-2"')
if pos_st2 != -1:
    end_st2 = c.find('</section>', pos_st2) + len('</section>')
    c = c[:pos_st2] + stage2_client_status_html + c[end_st2:]

# 3. Add Client Status JavaScript functions
client_status_js = """
    async function submitClientIntake() {
      const rawText = document.getElementById('intakeRawText').value;
      const comp = document.getElementById('intakeSingleComp').value.trim();
      const dom = document.getElementById('intakeSingleDom').value.trim();
      const email = document.getElementById('intakeSingleEmail').value.trim();
      const autoEnrich = document.getElementById('intakeAutoEnrichCb').checked;

      const items = [];
      if (comp) {
        items.push({ legal_name: comp, domains: dom, emails: email });
      }

      if (!rawText.trim() && !items.length) {
        alert('Please paste CSV client lines or enter a company name in the quick form.');
        return;
      }

      const notice = document.getElementById('intakeNoticeBox');
      notice.innerHTML = '⚡ <strong>Intaking &amp; Auto-Filling Missing Fields:</strong> Discovering updated phone numbers, verified emails, and MX deliverability...';

      try {
        const r = await fetch('/api/clients/intake', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ raw_text: rawText, items: items, auto_enrich: autoEnrich })
        });
        const d = await r.json();

        if (d.ok) {
          notice.innerHTML = `<span style="color:var(--emerald);"><strong>✓ Intake Complete:</strong> Processed ${d.intaken_count} client(s). Auto-filled missing fields for ${d.enriched_count} records.</span>`;
          document.getElementById('intakeRawText').value = '';
          document.getElementById('intakeSingleComp').value = '';
          document.getElementById('intakeSingleDom').value = '';
          document.getElementById('intakeSingleEmail').value = '';
          loadClientStatusLedger();
        } else {
          notice.innerHTML = '<span style="color:var(--rose);">Client intake failed.</span>';
        }
      } catch (err) {
        notice.innerHTML = '<span style="color:var(--rose);">Error submitting client intake.</span>';
      }
    }

    async function loadClientStatusLedger() {
      const tbody = document.getElementById('clientStatusTbody');
      if (!tbody) return;

      const filter = (document.getElementById('statusSearchInp')?.value || '').trim();
      tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">Loading status ledger...</td></tr>';

      try {
        const r = await fetch(`/api/clients/list?q=${encodeURIComponent(filter)}&limit=50`);
        const d = await r.json();

        if (!d.ok || !d.clients || !d.clients.length) {
          tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">No intaken clients found. Use the Intake box above to add clients.</td></tr>';
          return;
        }

        tbody.innerHTML = '';
        for (const c of d.clients) {
          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid var(--border)';

          const isEnriched = !!c.enriched_at;
          const statusBadge = isEnriched
            ? `<span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">Fields Auto-Filled</span>`
            : `<span class="badge" style="background:rgba(128,128,128,0.1);color:var(--muted);">Pending Auto-Fill</span>`;

          const mxBadge = c.mx_valid
            ? `<span style="color:var(--emerald);font-weight:600;">✓ Deliverable</span>`
            : `<span style="color:var(--muted);">Check MX</span>`;

          tr.innerHTML = `
            <td style="padding:10px 12px; font-weight:600;">${escHtml(c.legal_name || 'Unnamed Entity')}</td>
            <td style="padding:10px 12px; color:var(--muted);">${escHtml(c.district || 'Mauritius')}</td>
            <td style="padding:10px 12px; color:var(--text);">${escHtml(c.primary_email || '—')}</td>
            <td style="padding:10px 12px; color:var(--emerald); font-weight:500;">${escHtml(c.phones || '—')}</td>
            <td style="padding:10px 12px;">${mxBadge}</td>
            <td style="padding:10px 12px;">${statusBadge}</td>
            <td style="padding:10px 12px; text-align:right;">
              <button class="chip" onclick="openPage('target-intel'); document.getElementById('osintTargetCompany').value='${escHtml(c.legal_name)}'; document.getElementById('osintTargetDomain').value='${escHtml(c.primary_domain || '')}';">Inspect OSINT</button>
            </td>
          `;
          tbody.appendChild(tr);
        }
      } catch (err) {
        tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--rose);">Error loading status ledger.</td></tr>';
      }
    }
"""

pos_load_brief_fn = c.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1:
    c = c[:pos_load_brief_fn] + client_status_js + "\n\n    " + c[pos_load_brief_fn:]

# Ensure showStage calls loadClientStatusLedger when num === 2
c = c.replace("if (num === 4) loadClientsDirectory();", "if (num === 4) loadClientsDirectory();\n      if (num === 2) loadClientStatusLedger();")

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated Stage 2 to Client Status & Multi-Input Intake successfully!")
