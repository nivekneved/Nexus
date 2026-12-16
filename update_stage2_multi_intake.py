import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Define dedicated Stage 2 HTML for Client Status & Multi-Input Intake Hub
stage2_multi_intake_html = """
    <!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->
    <section id="stage-2">
      <div class="hero">
        <div>
          <div class="eyebrow">Stage 2 · Enterprise Client Intake &amp; Auto-Enrichment</div>
          <h1>Client Status &amp; Multi-Input Intake</h1>
        </div>
      </div>

      <div class="bento">
        <!-- Top: 5-Method Enterprise Client Intake Hub -->
        <div class="card span-12" style="grid-column: span 12; background: linear-gradient(135deg, rgba(16,185,129,0.08) 0%, rgba(212,175,55,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head">
            <span class="card-title">Enterprise Client Intake Hub (5 Ingestion Methods)</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">Auto-Fill Missing Fields</span>
          </div>

          <!-- Method Selector Tabs -->
          <div class="tab-row" style="margin-bottom:12px;">
            <button class="tab-btn active" id="tabIntakePasteBtn" onclick="switchIntakeTab('paste')">📋 1. CSV / TSV Batch Paste</button>
            <button class="tab-btn" id="tabIntakeFileBtn" onclick="switchIntakeTab('file')">📁 2. File Upload Dropzone</button>
            <button class="tab-btn" id="tabIntakeHarvBtn" onclick="switchIntakeTab('harv')">🌐 3. Live Sector Harvester</button>
            <button class="tab-btn" id="tabIntakeFormBtn" onclick="switchIntakeTab('form')">✏️ 4. Enterprise Single Form</button>
            <button class="tab-btn" id="tabIntakeApiBtn" onclick="switchIntakeTab('api')">⚡ 5. REST API &amp; Webhook</button>
          </div>

          <!-- Pane 1: Batch CSV / TSV Paste -->
          <div id="paneIntakePaste">
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Paste Spreadsheet Data (CSV, TSV, Semicolon, or Pipe-delimited: Company, Domain, Email, Phone, District)</label>
            <textarea class="field-input" id="intakeRawText" rows="4" style="font-family:monospace; font-size:0.84rem; padding:8px 10px;" placeholder="Sun Resorts, sunresorts.mu, info@sunresorts.mu, +230 402 0000&#10;Lux Island Resorts&#t;luxresorts.com&#t;hr@luxresorts.com&#10;Alteo Limited; alteogroup.com; info@alteogroup.com; +230 402 3000; Flacq"></textarea>
          </div>

          <!-- Pane 2: File Upload Dropzone -->
          <div id="paneIntakeFile" style="display:none;">
            <div style="border:2px dashed var(--border-strong); border-radius:10px; padding:24px; text-align:center; background:rgba(128,128,128,0.04); cursor:pointer;" onclick="document.getElementById('intakeFileInput').click()">
              <div style="font-size:1.2rem; font-weight:700; color:var(--accent); margin-bottom:6px;">📁 Drop CSV / TSV / TXT File Here</div>
              <div style="font-size:0.84rem; color:var(--muted);">Click to select a file from your computer (.csv, .tsv, .txt)</div>
              <input type="file" id="intakeFileInput" accept=".csv,.tsv,.txt" style="display:none;" onchange="handleIntakeFileUpload(this)" />
            </div>
            <div id="intakeFileStatus" style="font-size:0.82rem; color:var(--emerald); margin-top:8px; font-weight:600;"></div>
          </div>

          <!-- Pane 3: Live Sector Harvester -->
          <div id="paneIntakeHarv" style="display:none;">
            <div style="display:grid; grid-template-columns: 2fr 1fr; gap:10px; align-items:center;">
              <div>
                <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Select Mauritius Operating Sector</label>
                <select class="field-select" id="intakeSectorSelect">
                  <option value="hotels">Hotels &amp; Resort DMCs</option>
                  <option value="clinics">Medical Clinics &amp; Hospitals</option>
                  <option value="financial">Financial &amp; IT Offices</option>
                  <option value="sme">Mauritius SMEs &amp; Retailers</option>
                  <option value="all">All Enterprise Operating Sectors</option>
                </select>
              </div>
              <div style="font-size:0.82rem; color:var(--muted); line-height:1.4;">
                Directly pulls operating business entities in Mauritius from official directory feeds into your intake queue.
              </div>
            </div>
          </div>

          <!-- Pane 4: Enterprise Single Form -->
          <div id="paneIntakeForm" style="display:none;">
            <div class="field-grid" style="grid-template-columns: repeat(3, 1fr); gap:8px;">
              <input class="field-input" id="intakeFormComp" placeholder="Company Legal Name *" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormDom" placeholder="Domain (e.g. rogers.mu)" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormEmail" placeholder="Email Address" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormPhone" placeholder="Phone (+230...)" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormDist" placeholder="District / Location" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormCong" placeholder="Conglomerate / Group" style="padding:6px 10px; font-size:0.82rem;" />
            </div>
          </div>

          <!-- Pane 5: REST API Snippet -->
          <div id="paneIntakeApi" style="display:none;">
            <div style="font-size:0.82rem; color:var(--muted); margin-bottom:6px;">Push clients programmatically via cURL or Python script:</div>
            <pre style="background:rgba(0,0,0,0.4); padding:10px; border-radius:8px; font-size:0.78rem; color:var(--accent); overflow:auto; margin:0;">
curl -X POST "http://127.0.0.1:8000/api/clients/intake" \
  -H "Content-Type: application/json" \
  -d '{"raw_text": "Sun Resorts, sunresorts.mu", "auto_enrich": true}'
            </pre>
          </div>

          <!-- Intake Action Bar -->
          <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; border-top:1px solid var(--border); padding-top:10px;">
            <label style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; font-size:0.85rem;">
              <input type="checkbox" id="intakeAutoEnrichCb" checked />
              <strong>Auto-detect &amp; fill missing elements (Updated Phone Numbers, Verified Emails, MX deliverability)</strong>
            </label>
            <button class="btn-primary" style="background:var(--emerald); color:#fff; padding:9px 18px;" onclick="submitClientIntakeHub()">⚡ Ingest &amp; Auto-Fill Missing Fields</button>
          </div>

          <div id="intakeNoticeBox" style="font-size:0.84rem; color:var(--muted); margin-top:10px; font-style:italic;">
            Select an intake method above to add client lists and auto-fill missing fields...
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
    c = c[:pos_st2] + stage2_multi_intake_html + c[end_st2:]

# Add JS functions for switching intake tabs and submitting multi-method intake
intake_hub_js = """
    let activeIntakeTab = 'paste';

    function switchIntakeTab(tabKey) {
      activeIntakeTab = tabKey;
      ['paste', 'file', 'harv', 'form', 'api'].forEach(k => {
        const btn = document.getElementById('tabIntake' + k.charAt(0).toUpperCase() + k.slice(1) + 'Btn');
        const pane = document.getElementById('paneIntake' + k.charAt(0).toUpperCase() + k.slice(1));
        if (btn) btn.classList.toggle('active', k === tabKey);
        if (pane) pane.style.display = k === tabKey ? 'block' : 'none';
      });
    }

    function handleIntakeFileUpload(input) {
      const file = input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function(e) {
        document.getElementById('intakeRawText').value = e.target.result;
        document.getElementById('intakeFileStatus').textContent = `✓ Loaded ${file.name} (${(file.size/1024).toFixed(1)} KB)`;
        switchIntakeTab('paste');
      };
      reader.readAsText(file);
    }

    async function submitClientIntakeHub() {
      const autoEnrich = document.getElementById('intakeAutoEnrichCb').checked;
      const notice = document.getElementById('intakeNoticeBox');
      notice.innerHTML = '⚡ <strong>Ingesting &amp; Auto-Filling Missing Fields:</strong> Discovering updated phone numbers, verified emails, and MX deliverability...';

      let reqPayload = { auto_enrich: autoEnrich };

      if (activeIntakeTab === 'harv') {
        const sector = document.getElementById('intakeSectorSelect').value;
        reqPayload.harvest_sector = sector;
      } else if (activeIntakeTab === 'form') {
        const comp = document.getElementById('intakeFormComp').value.trim();
        if (!comp) { alert('Please enter a Company Legal Name.'); return; }
        reqPayload.items = [{
          legal_name: comp,
          domains: document.getElementById('intakeFormDom').value.trim(),
          emails: document.getElementById('intakeFormEmail').value.trim(),
          phones: document.getElementById('intakeFormPhone').value.trim(),
          district: document.getElementById('intakeFormDist').value.trim(),
          conglomerate: document.getElementById('intakeFormCong').value.trim(),
        }];
      } else {
        const rawText = document.getElementById('intakeRawText').value;
        if (!rawText.trim()) { alert('Please paste CSV/TSV data or select a file to import.'); return; }
        reqPayload.raw_text = rawText;
      }

      try {
        const r = await fetch('/api/clients/intake', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(reqPayload)
        });
        const d = await r.json();

        if (d.ok) {
          notice.innerHTML = `<span style="color:var(--emerald);"><strong>✓ Ingestion &amp; Auto-Fill Complete:</strong> Processed ${d.intaken_count} client(s). Auto-filled missing fields for ${d.enriched_count} records.</span>`;
          document.getElementById('intakeRawText').value = '';
          loadClientStatusLedger();
        } else {
          notice.innerHTML = '<span style="color:var(--rose);">Client intake failed.</span>';
        }
      } catch (err) {
        notice.innerHTML = '<span style="color:var(--rose);">Error processing client intake.</span>';
      }
    }
"""

pos_load_brief_fn = c.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1:
    c = c[:pos_load_brief_fn] + intake_hub_js + "\n\n    " + c[pos_load_brief_fn:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated Stage 2 into 5-Method Enterprise Client Intake Hub successfully!")
