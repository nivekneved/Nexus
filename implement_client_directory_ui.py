import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Update stage 4 or dedicated page for Client Detail Sheet
client_dir_html = """
    <!-- STAGE 4: CLIENT DETAIL SHEET & OSINT OPERATIONS -->
    <section id="stage-4" style="display:none;">
      <div class="hero">
        <div>
          <div class="eyebrow">Stage 4 · Corporate Directory &amp; OSINT Command</div>
          <h1>Client Detail Sheet &amp; OSINT Operations</h1>
          <p class="hero-sub">Search, sort, edit, and launch background OSINT intelligence scans on individual, selected, or all 36,524 Mauritian enterprise client records.</p>
        </div>
      </div>

      <div class="bento">
        <!-- Control Bar & Multi-Select OSINT Launcher -->
        <div class="card span-12" style="grid-column: span 12;">
          <div class="card-head">
            <span class="card-title">Client Directory Controls &amp; Batch OSINT Launcher</span>
            <span class="badge" id="clientCountBadge">Loading Clients...</span>
          </div>
          <div class="field-grid" style="grid-template-columns: 2fr 1fr 1fr 1fr; gap:10px; margin-bottom:12px;">
            <input class="field-input" id="clientSearchInput" placeholder="Search Company Name, BRN, Domain, or Email..." onkeyup="debounceLoadClients()" />
            <select class="field-select" id="clientDistrictFilter" onchange="loadClientsDirectory()">
              <option value="">All Districts</option>
              <option value="Port Louis">Port Louis</option>
              <option value="Ebene">Ebene / Cybercity</option>
              <option value="Grand Baie">Grand Baie / North</option>
              <option value="Plaines Wilhems">Plaines Wilhems</option>
              <option value="Black River">Black River / Tamarin</option>
              <option value="Moka">Moka</option>
              <option value="Flacq">Flacq / East</option>
            </select>
            <select class="field-select" id="clientSortBy" onchange="loadClientsDirectory()">
              <option value="legal_name">Sort: Name (A–Z)</option>
              <option value="district">Sort: District</option>
              <option value="enriched_at">Sort: Last OSINT Scan</option>
              <option value="id">Sort: Added Date</option>
            </select>
            <button class="btn-primary" style="background:var(--emerald);color:#fff;" onclick="launchBatchOsint(false)">⚡ Launch OSINT on Selected</button>
          </div>

          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; font-size:0.84rem; color:var(--muted);">
            <div>
              <label style="cursor:pointer; display:inline-flex; align-items:center; gap:6px;">
                <input type="checkbox" id="selectAllClientsCb" onchange="toggleSelectAllClients(this)" />
                <strong>Select All Listed Clients</strong>
              </label>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="chip" onclick="launchBatchOsint(true)">⚡ Run OSINT on All (Top 20)</button>
              <button class="chip" onclick="loadClientsDirectory()">Refresh Table</button>
            </div>
          </div>

          <!-- Clients Table List -->
          <div style="max-height:520px; overflow:auto; border:1px solid var(--border); border-radius:10px;">
            <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.86rem;">
              <thead style="background:rgba(128,128,128,0.08); position:sticky; top:0; z-index:2;">
                <tr>
                  <th style="padding:10px 12px; width:40px;">Select</th>
                  <th style="padding:10px 12px;">Company Name</th>
                  <th style="padding:10px 12px;">District</th>
                  <th style="padding:10px 12px;">Primary Email</th>
                  <th style="padding:10px 12px;">Phone</th>
                  <th style="padding:10px 12px;">OSINT Status</th>
                  <th style="padding:10px 12px; text-align:right;">Actions</th>
                </tr>
              </thead>
              <tbody id="clientDirectoryTbody">
                <tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">Loading client directory...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>

    <!-- CLIENT DETAIL SHEET MODAL / DRAWER -->
    <div id="clientDetailModal" style="display:none; position:fixed; top:0; left:0; width:100vw; height:100vh; background:rgba(0,0,0,0.75); backdrop-filter:blur(4px); z-index:9999; justify-content:center; align-items:center;">
      <div style="background:var(--bg-card); border:1px solid var(--border-strong); border-radius:14px; width:90%; max-width:760px; max-height:90vh; overflow:auto; padding:24px; box-shadow:0 20px 40px rgba(0,0,0,0.5);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid var(--border); padding-bottom:12px;">
          <div>
            <div class="eyebrow">Client Detail Sheet &amp; OSINT Signals</div>
            <h2 id="modalCompName" style="margin:0; font-size:1.4rem;">Company Name</h2>
          </div>
          <button class="chip" onclick="closeClientDetailModal()" style="font-size:1rem; padding:4px 12px;">✕ Close</button>
        </div>

        <input type="hidden" id="modalCid" />

        <div class="field-grid" style="grid-template-columns: 1fr 1fr; gap:12px; margin-bottom:14px;">
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Company Legal Name</label>
            <input class="field-input" id="modalLegalName" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">District / Location</label>
            <input class="field-input" id="modalDistrict" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Verified Emails (comma-separated)</label>
            <input class="field-input" id="modalEmails" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Phones / Contacts</label>
            <input class="field-input" id="modalPhones" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Web Domain(s)</label>
            <input class="field-input" id="modalDomains" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">WhatsApp Contact Number</label>
            <input class="field-input" id="modalWhatsapp" />
          </div>
        </div>

        <div style="background:rgba(128,128,128,0.06); padding:14px; border-radius:10px; border:1px solid var(--border); margin-bottom:16px;">
          <div style="font-weight:700; font-size:0.9rem; color:var(--accent); margin-bottom:6px;">OSINT Technical Signals &amp; Sales Angle</div>
          <div id="modalOsintSignals" style="font-size:0.84rem; color:var(--text); line-height:1.5;">
            Click "Run Live OSINT Scan" below to gather web tech stack, DMARC security posture, and DNS TXT records.
          </div>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center;">
          <button class="btn-primary" style="background:var(--emerald); color:#fff;" onclick="runSingleOsintScan()">🎯 Run Live OSINT Scan Now</button>
          <div style="display:flex; gap:10px;">
            <button class="chip" onclick="closeClientDetailModal()">Cancel</button>
            <button class="btn-primary" onclick="saveClientDetailChanges()">Save Changes</button>
          </div>
        </div>
      </div>
    </div>
"""

# Replace stage 4 section in index.html
pos_st4 = c.find('<section id="stage-4"')
if pos_st4 != -1:
    end_st4 = c.find('</section>', pos_st4) + len('</section>')
    c = c[:pos_st4] + client_dir_html + c[end_st4:]

# Add Client Directory JavaScript functions
client_dir_js = """
    let loadedClientsList = [];
    let debounceTimer = null;

    function debounceLoadClients() {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(loadClientsDirectory, 300);
    }

    async function loadClientsDirectory() {
      const tbody = document.getElementById('clientDirectoryTbody');
      if (!tbody) return;

      const q = (document.getElementById('clientSearchInput')?.value || '').trim();
      const dist = document.getElementById('clientDistrictFilter')?.value || '';
      const sort = document.getElementById('clientSortBy')?.value || 'legal_name';

      tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">Loading clients...</td></tr>';

      try {
        const url = `/api/clients/list?q=${encodeURIComponent(q)}&district=${encodeURIComponent(dist)}&sort_by=${encodeURIComponent(sort)}&limit=100`;
        const r = await fetch(url);
        const d = await r.json();

        if (!d.ok || !d.clients || !d.clients.length) {
          tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">No client records found matching search filters.</td></tr>';
          document.getElementById('clientCountBadge').textContent = '0 Clients';
          return;
        }

        loadedClientsList = d.clients;
        document.getElementById('clientCountBadge').textContent = `${d.total} Clients Found`;

        tbody.innerHTML = '';
        for (const c of d.clients) {
          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid var(--border)';

          const isEnriched = !!c.enriched_at;
          const statusBadge = isEnriched
            ? `<span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">Enriched (${c.enriched_at.split(' ')[0]})</span>`
            : `<span class="badge" style="background:rgba(128,128,128,0.1);color:var(--muted);">Not Scanned</span>`;

          tr.innerHTML = `
            <td style="padding:10px 12px;"><input type="checkbox" class="client-cb" value="${c.id}" /></td>
            <td style="padding:10px 12px; font-weight:600;">${escHtml(c.legal_name || 'Unnamed Entity')}</td>
            <td style="padding:10px 12px; color:var(--muted);">${escHtml(c.district || 'Mauritius')}</td>
            <td style="padding:10px 12px; color:var(--text);">${escHtml(c.primary_email || '—')}</td>
            <td style="padding:10px 12px; color:var(--muted);">${escHtml(c.phones || '—')}</td>
            <td style="padding:10px 12px;">${statusBadge}</td>
            <td style="padding:10px 12px; text-align:right;">
              <button class="chip" onclick="openClientDetailModal(${c.id})">Inspect Detail Sheet</button>
            </td>
          `;
          tbody.appendChild(tr);
        }
      } catch (err) {
        tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--rose);">Error loading client directory.</td></tr>';
      }
    }

    function toggleSelectAllClients(masterCb) {
      document.querySelectorAll('.client-cb').forEach(cb => cb.checked = masterCb.checked);
    }

    async function launchBatchOsint(runAll = false) {
      const selectedIds = [];
      if (!runAll) {
        document.querySelectorAll('.client-cb:checked').forEach(cb => selectedIds.push(parseInt(cb.value)));
        if (!selectedIds.length) {
          alert('Please select at least one client checkbox to run OSINT on.');
          return;
        }
      }

      const badge = document.getElementById('clientCountBadge');
      badge.textContent = '⚡ Running OSINT Scan...';
      try {
        const r = await fetch('/api/clients/osint-batch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ company_ids: selectedIds, run_all: runAll })
        });
        const d = await r.json();
        if (d.ok) {
          alert(`⚡ OSINT Batch Scan Complete: Enriched ${d.processed} client record(s).`);
          loadClientsDirectory();
        } else {
          alert('OSINT batch run failed: ' + (d.error || 'Unknown error'));
        }
      } catch (err) {
        alert('Error launching OSINT batch run.');
      }
    }

    function openClientDetailModal(id) {
      const c = loadedClientsList.find(x => x.id === id);
      if (!c) return;

      document.getElementById('modalCid').value = c.id;
      document.getElementById('modalCompName').textContent = c.legal_name || 'Client Detail Sheet';
      document.getElementById('modalLegalName').value = c.legal_name || '';
      document.getElementById('modalDistrict').value = c.district || '';
      document.getElementById('modalEmails').value = c.emails || '';
      document.getElementById('modalPhones').value = c.phones || '';
      document.getElementById('modalDomains').value = c.domains || '';
      document.getElementById('modalWhatsapp').value = c.whatsapp || '';

      const dom = (c.domains || '').split(',')[0].strip || c.domains || '';
      document.getElementById('modalOsintSignals').innerHTML = `
        <strong>Domain:</strong> ${escHtml(dom || 'None')}<br/>
        <strong>MX Deliverable:</strong> ${c.mx_valid ? '✓ Yes (Active Mail Exchanger)' : 'Unknown / Pending Scan'}<br/>
        <strong>Last OSINT Scan:</strong> ${c.enriched_at || 'Never'}<br/>
        <strong>Recommended Offer:</strong> 48-Hour Executive IT Architecture &amp; Vendor Risk Audit (Rs 35,000 flat fee).
      `;

      const modal = document.getElementById('clientDetailModal');
      modal.style.display = 'flex';
    }

    function closeClientDetailModal() {
      document.getElementById('clientDetailModal').style.display = 'none';
    }

    async function saveClientDetailChanges() {
      const id = parseInt(document.getElementById('modalCid').value);
      const req = {
        id,
        legal_name: document.getElementById('modalLegalName').value,
        district: document.getElementById('modalDistrict').value,
        emails: document.getElementById('modalEmails').value,
        phones: document.getElementById('modalPhones').value,
        domains: document.getElementById('modalDomains').value,
        whatsapp: document.getElementById('modalWhatsapp').value,
      };

      try {
        const r = await fetch('/api/clients/update', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(req)
        });
        const d = await r.json();
        if (d.ok) {
          closeClientDetailModal();
          loadClientsDirectory();
        } else {
          alert('Failed to update client details.');
        }
      } catch (err) {
        alert('Error saving client changes.');
      }
    }

    async function runSingleOsintScan() {
      const id = parseInt(document.getElementById('modalCid').value);
      if (!id) return;
      document.getElementById('modalOsintSignals').innerHTML = '⚡ <em>Running deep OSINT scan...</em>';
      try {
        const r = await fetch('/api/clients/osint-batch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ company_ids: [id], run_all: false })
        });
        const d = await r.json();
        if (d.ok && d.results && d.results.length) {
          const res = d.results[0];
          document.getElementById('modalOsintSignals').innerHTML = `
            <span style="color:var(--emerald);"><strong>✓ OSINT Scan Complete:</strong></span><br/>
            <strong>Domain:</strong> ${escHtml(res.domain)}<br/>
            <strong>Verified Emails Found:</strong> ${res.emails_found}<br/>
            <strong>MX Deliverable:</strong> ${res.mx_valid ? '✓ Yes (Active Mail Server)' : 'No / Unreachable'}<br/>
            <strong>Sales Angle:</strong> ${escHtml(res.sales_angle)}
          `;
          loadClientsDirectory();
        }
      } catch (err) {
        document.getElementById('modalOsintSignals').innerHTML = '<span style="color:var(--rose);">OSINT scan error.</span>';
      }
    }
"""

pos_load_brief = c.find('async function loadMorningBrief()')
if pos_load_brief != -1:
    c = c[:pos_load_brief] + client_dir_js + "\n\n    " + c[pos_load_brief:]

# Hook loadClientsDirectory into showStage for stage 4 or page opening
c = c.replace("if (num === 8) loadSkillLibrary();", "if (num === 8) loadSkillLibrary();\n      if (num === 4) loadClientsDirectory();")

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Implemented Client Directory & OSINT Operations UI successfully!")
