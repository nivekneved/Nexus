import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Replace Right Column in Stage 2 with DataTable Workbench (Toolbar, Checkbox Column 1, Actions Column 6, Pagination)
datatable_right_col = """        <!-- RIGHT COLUMN (Span 7): DataTable Client Directory & CRUD Workbench -->
        <div class="card span-7" style="grid-column: span 7;">
          <div class="card-head">
            <span class="card-title">Client Directory DataTable &amp; CRUD Workbench</span>
            <span class="badge" id="statusLedgerCountBadge">0 Clients</span>
          </div>

          <!-- DataTable Toolbar: Search, District Filter, Sort -->
          <div class="field-grid" style="grid-template-columns: 2fr 1fr 1fr; gap:6px; margin-bottom:8px;">
            <input class="field-input" id="statusLedgerSearch" placeholder="Search Company, Domain, BRN..." style="padding:5px 8px; font-size:0.8rem;" onkeyup="debounceStatusLedger()" />
            <select class="field-select" id="statusLedgerDistrict" style="padding:5px 8px; font-size:0.8rem;" onchange="loadClientStatusLedger(0)">
              <option value="">All Districts</option>
              <option value="Port Louis">Port Louis</option>
              <option value="Ebene">Ebene / Cybercity</option>
              <option value="Grand Baie">Grand Baie / North</option>
              <option value="Plaines Wilhems">Plaines Wilhems</option>
              <option value="Black River">Black River / Tamarin</option>
              <option value="Moka">Moka</option>
            </select>
            <select class="field-select" id="statusLedgerSort" style="padding:5px 8px; font-size:0.8rem;" onchange="loadClientStatusLedger(0)">
              <option value="legal_name">Sort: Name (A-Z)</option>
              <option value="district">Sort: District</option>
              <option value="enriched_at">Sort: Last OSINT</option>
              <option value="id">Sort: Added Date</option>
            </select>
          </div>

          <!-- Pagination & Multi-Action Bar -->
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; font-size:0.8rem; color:var(--muted);">
            <div style="display:flex; align-items:center; gap:6px;">
              <span>Rows per page:</span>
              <select class="field-select" id="statusLedgerLimit" style="width:auto; padding:2px 6px; font-size:0.78rem;" onchange="loadClientStatusLedger(0)">
                <option value="15">15</option>
                <option value="25">25</option>
                <option value="50" selected>50</option>
                <option value="100">100</option>
              </select>
            </div>

            <div style="display:flex; align-items:center; gap:6px;">
              <button class="chip" style="padding:2px 8px;" onclick="changeStatusLedgerPage(-1)">‹ Prev</button>
              <span id="statusLedgerPageLabel">Page 1 of 1</span>
              <button class="chip" style="padding:2px 8px;" onclick="changeStatusLedgerPage(1)">Next ›</button>
              <button class="chip" style="padding:2px 8px; background:var(--emerald-soft); color:var(--emerald);" onclick="launchSelectedStatusOsint()">⚡ OSINT Selected</button>
            </div>
          </div>

          <!-- Clients DataTable -->
          <div style="max-height:480px; overflow:auto; border:1px solid var(--border); border-radius:10px;">
            <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.84rem;">
              <thead style="background:rgba(128,128,128,0.08); position:sticky; top:0; z-index:2;">
                <tr>
                  <th style="padding:8px 10px; width:30px;"><input type="checkbox" onchange="toggleSelectAllStatusClients(this)" /></th>
                  <th style="padding:8px 10px;">Company Name</th>
                  <th style="padding:8px 10px;">District</th>
                  <th style="padding:8px 10px;">Primary Email</th>
                  <th style="padding:8px 10px;">Updated Phone</th>
                  <th style="padding:8px 10px; text-align:right;">Actions (CRUD)</th>
                </tr>
              </thead>
              <tbody id="clientStatusTbody">
                <tr><td colspan="6" style="padding:16px; text-align:center; color:var(--muted);">Loading client directory...</td></tr>
              </tbody>
            </table>
          </div>
        </div>"""

pos_right = c.find('<!-- RIGHT COLUMN (Span 7): Client Directory')
if pos_right != -1:
    pos_end_section = c.find('</section>', pos_right)
    pos_end_div = c.rfind('</div>\n      </div>\n    </section>', pos_right, pos_end_section + 20)
    if pos_end_div != -1:
        c = c[:pos_right] + datatable_right_col + c[pos_end_div:]

# 2. Update JavaScript for DataTable Pagination, Checkboxes, and CRUD actions
datatable_js = """
    let statusLedgerCurrentPage = 0;
    let statusLedgerTotalPages = 1;
    let statusLedgerDebounceTimer = null;

    function debounceStatusLedger() {
      clearTimeout(statusLedgerDebounceTimer);
      statusLedgerDebounceTimer = setTimeout(() => loadClientStatusLedger(0), 300);
    }

    function changeStatusLedgerPage(delta) {
      const newPage = statusLedgerCurrentPage + delta;
      if (newPage >= 0 && newPage < statusLedgerTotalPages) {
        loadClientStatusLedger(newPage);
      }
    }

    function toggleSelectAllStatusClients(masterCb) {
      document.querySelectorAll('.status-client-cb').forEach(cb => cb.checked = masterCb.checked);
    }

    async function launchSelectedStatusOsint() {
      const selectedIds = [];
      document.querySelectorAll('.status-client-cb:checked').forEach(cb => selectedIds.push(parseInt(cb.value)));
      if (!selectedIds.length) {
        alert('Please select at least one client checkbox in Column 1 to run OSINT on.');
        return;
      }

      const badge = document.getElementById('statusLedgerCountBadge');
      if (badge) badge.textContent = '⚡ Scanning Selected...';
      try {
        const r = await fetch('/api/clients/osint-batch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ company_ids: selectedIds, run_all: false })
        });
        const d = await r.json();
        if (d.ok) {
          alert(`⚡ OSINT Scan Complete: Enriched ${d.processed} selected client record(s).`);
          loadClientStatusLedger(statusLedgerCurrentPage);
        } else {
          alert('OSINT scan failed: ' + (d.error || 'Unknown error'));
        }
      } catch (err) {
        alert('Error launching OSINT scan.');
      }
    }

    async function loadClientStatusLedger(pageOffset = null) {
      const tbody = document.getElementById('clientStatusTbody');
      if (!tbody) return;

      if (pageOffset !== null) statusLedgerCurrentPage = pageOffset;

      const q = (document.getElementById('statusLedgerSearch')?.value || '').trim();
      const dist = document.getElementById('statusLedgerDistrict')?.value || '';
      const sort = document.getElementById('statusLedgerSort')?.value || 'legal_name';
      const limit = parseInt(document.getElementById('statusLedgerLimit')?.value || '50');
      const offset = statusLedgerCurrentPage * limit;

      tbody.innerHTML = '<tr><td colspan="6" style="padding:16px; text-align:center; color:var(--muted);">Loading client directory...</td></tr>';

      try {
        const url = `/api/clients/list?q=${encodeURIComponent(q)}&district=${encodeURIComponent(dist)}&sort_by=${encodeURIComponent(sort)}&limit=${limit}&offset=${offset}`;
        const r = await fetch(url);
        const d = await r.json();

        if (!d.ok || !d.clients || !d.clients.length) {
          tbody.innerHTML = '<tr><td colspan="6" style="padding:16px; text-align:center; color:var(--muted);">No intaken clients found. Use the Intake box on the left to add clients.</td></tr>';
          document.getElementById('statusLedgerCountBadge').textContent = '0 Clients';
          document.getElementById('statusLedgerPageLabel').textContent = 'Page 1 of 1';
          statusLedgerTotalPages = 1;
          return;
        }

        loadedClientsList = d.clients;
        const totalClients = d.total || d.clients.length;
        statusLedgerTotalPages = Math.ceil(totalClients / limit) || 1;

        const badge = document.getElementById('statusLedgerCountBadge');
        if (badge) badge.textContent = `${totalClients} Total Clients`;

        const pageLabel = document.getElementById('statusLedgerPageLabel');
        if (pageLabel) pageLabel.textContent = `Page ${statusLedgerCurrentPage + 1} of ${statusLedgerTotalPages}`;

        tbody.innerHTML = '';
        for (const c of d.clients) {
          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid var(--border)';

          tr.innerHTML = `
            <td style="padding:8px 10px;"><input type="checkbox" class="status-client-cb" value="${c.id}" /></td>
            <td style="padding:8px 10px; font-weight:600; color:var(--text);">${escHtml(c.legal_name || 'Unnamed Entity')}</td>
            <td style="padding:8px 10px; color:var(--muted);">${escHtml(c.district || 'Mauritius')}</td>
            <td style="padding:8px 10px; color:var(--text);">${escHtml(c.primary_email || '—')}</td>
            <td style="padding:8px 10px; color:var(--emerald); font-weight:500;">${escHtml(c.phones || '—')}</td>
            <td style="padding:8px 10px; text-align:right;">
              <button class="chip" style="margin-right:4px;" onclick="openClientDetailModal(${c.id})">Inspect Detail</button>
              <button class="chip" style="color:var(--accent);" onclick="openPage('target-intel'); document.getElementById('osintTargetCompany').value='${escHtml(c.legal_name)}'; document.getElementById('osintTargetDomain').value='${escHtml(c.primary_domain || '')}';">OSINT</button>
            </td>
          `;
          tbody.appendChild(tr);
        }
      } catch (err) {
        tbody.innerHTML = '<tr><td colspan="6" style="padding:16px; text-align:center; color:var(--rose);">Error loading status ledger.</td></tr>';
      }
    }
"""

pos_load_brief_fn = c.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1:
    c = c[:pos_load_brief_fn] + datatable_js + "\n\n    " + c[pos_load_brief_fn:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Implemented DataTable Toolbar, Checkbox Column 1, Actions Column 6, and Pagination successfully!")
