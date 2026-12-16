import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Rethought Stage 2 HTML: 2-Column Executive Layout
rethought_stage2_html = """    <!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->
    <section id="stage-2" style="display:none;">
      <div class="hero">
        <div>
          <div class="eyebrow">Stage 2 · Client Database Overview &amp; Multi-Input Intake</div>
          <h1>Client Status &amp; Multi-Input Intake</h1>
        </div>
      </div>

      <div class="bento">
        <!-- LEFT COLUMN (Span 5): Database Overview & Multi-Input Intake Engine -->
        <div class="card span-5" style="grid-column: span 5; background: linear-gradient(135deg, rgba(16,185,129,0.08) 0%, rgba(212,175,55,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head">
            <span class="card-title">Database Overview &amp; Intake Engine</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);" id="statusLedgerCountBadge">Loading...</span>
          </div>

          <!-- Overview Stat Tiles -->
          <div style="display:grid; grid-template-columns: 1fr 1fr; gap:8px; margin-bottom:12px;">
            <div style="padding:8px 10px; background:rgba(128,128,128,0.06); border-radius:8px; border:1px solid var(--border);">
              <div style="font-size:0.75rem; color:var(--muted);">Total Database</div>
              <div style="font-size:1.1rem; font-weight:700; color:var(--accent);" id="stTotalClients">36,524</div>
            </div>
            <div style="padding:8px 10px; background:rgba(128,128,128,0.06); border-radius:8px; border:1px solid var(--border);">
              <div style="font-size:0.75rem; color:var(--muted);">OSINT Enriched</div>
              <div style="font-size:1.1rem; font-weight:700; color:var(--emerald);" id="stEnrichedClients">0</div>
            </div>
          </div>

          <!-- Intake Method Selector Tabs -->
          <div class="tab-row" style="margin-bottom:10px;">
            <button class="tab-btn active" id="tabIntakePasteBtn" onclick="switchIntakeTab('paste')">📋 CSV Paste</button>
            <button class="tab-btn" id="tabIntakeFileBtn" onclick="switchIntakeTab('file')">📁 File</button>
            <button class="tab-btn" id="tabIntakeHarvBtn" onclick="switchIntakeTab('harv')">🌐 Harvester</button>
            <button class="tab-btn" id="tabIntakeFormBtn" onclick="switchIntakeTab('form')">✏️ Form</button>
          </div>

          <!-- Pane 1: Batch CSV / TSV Paste -->
          <div id="paneIntakePaste">
            <label style="font-size:0.72rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Paste Client Data (Company, Domain, Email, Phone)</label>
            <textarea class="field-input" id="intakeRawText" rows="4" style="font-family:monospace; font-size:0.82rem; padding:8px 10px;" placeholder="Sun Resorts, sunresorts.mu, info@sunresorts.mu, +230 402 0000&#10;Lux Island Resorts, luxresorts.com&#10;Alteo Limited, alteogroup.com"></textarea>
          </div>

          <!-- Pane 2: File Upload Dropzone -->
          <div id="paneIntakeFile" style="display:none;">
            <div style="border:2px dashed var(--border-strong); border-radius:8px; padding:16px; text-align:center; background:rgba(128,128,128,0.04); cursor:pointer;" onclick="document.getElementById('intakeFileInput').click()">
              <div style="font-size:1rem; font-weight:700; color:var(--accent); margin-bottom:4px;">📁 Drop CSV / TSV / TXT File</div>
              <div style="font-size:0.78rem; color:var(--muted);">Click to browse files (.csv, .tsv, .txt)</div>
              <input type="file" id="intakeFileInput" accept=".csv,.tsv,.txt" style="display:none;" onchange="handleIntakeFileUpload(this)" />
            </div>
            <div id="intakeFileStatus" style="font-size:0.78rem; color:var(--emerald); margin-top:6px; font-weight:600;"></div>
          </div>

          <!-- Pane 3: Live Sector Harvester -->
          <div id="paneIntakeHarv" style="display:none;">
            <label style="font-size:0.72rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Select Mauritius Directory Sector</label>
            <select class="field-select" id="intakeSectorSelect" style="font-size:0.82rem;">
              <option value="hotels">Hotels &amp; Resort DMCs</option>
              <option value="clinics">Medical Clinics &amp; Hospitals</option>
              <option value="financial">Financial &amp; IT Offices</option>
              <option value="sme">Mauritius SMEs &amp; Retailers</option>
              <option value="all">All Enterprise Operating Sectors</option>
            </select>
          </div>

          <!-- Pane 4: Enterprise Single Form -->
          <div id="paneIntakeForm" style="display:none;">
            <div style="display:grid; gap:6px;">
              <input class="field-input" id="intakeFormComp" placeholder="Company Legal Name *" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormDom" placeholder="Domain (e.g. rogers.mu)" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormEmail" placeholder="Email Address" style="padding:6px 10px; font-size:0.82rem;" />
              <input class="field-input" id="intakeFormPhone" placeholder="Phone (+230...)" style="padding:6px 10px; font-size:0.82rem;" />
            </div>
          </div>

          <!-- Action Bar -->
          <div style="margin-top:12px; border-top:1px solid var(--border); padding-top:10px;">
            <label style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; font-size:0.8rem; margin-bottom:8px;">
              <input type="checkbox" id="intakeAutoEnrichCb" checked />
              <span>Auto-fill missing emails, phone numbers &amp; MX deliverability</span>
            </label>
            <button class="btn-primary" style="width:100%; background:var(--emerald); color:#fff; padding:9px;" onclick="submitClientIntakeHub()">⚡ Ingest &amp; Auto-Fill Missing Fields</button>
          </div>

          <div id="intakeNoticeBox" style="font-size:0.8rem; color:var(--muted); margin-top:8px; font-style:italic;">Ready for client intake...</div>
        </div>

        <!-- RIGHT COLUMN (Span 7): Client Directory Table & Detail Sheet CRUD -->
        <div class="card span-7" style="grid-column: span 7;">
          <div class="card-head">
            <span class="card-title">Client Directory &amp; Detail Sheet Workbench</span>
            <div style="display:flex; gap:6px;">
              <input class="field-input" id="statusLedgerSearch" placeholder="Search Company, Domain..." style="padding:4px 8px; font-size:0.8rem; width:160px;" onkeyup="loadClientStatusLedger()" />
              <button class="chip" onclick="loadClientStatusLedger()">Refresh</button>
            </div>
          </div>

          <!-- Clients Table List -->
          <div style="max-height:520px; overflow:auto; border:1px solid var(--border); border-radius:10px;">
            <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.84rem;">
              <thead style="background:rgba(128,128,128,0.08); position:sticky; top:0; z-index:2;">
                <tr>
                  <th style="padding:8px 10px;">Company Name</th>
                  <th style="padding:8px 10px;">District</th>
                  <th style="padding:8px 10px;">Primary Email</th>
                  <th style="padding:8px 10px;">Updated Phone</th>
                  <th style="padding:8px 10px; text-align:right;">Actions</th>
                </tr>
              </thead>
              <tbody id="clientStatusTbody">
                <tr><td colspan="5" style="padding:16px; text-align:center; color:var(--muted);">Loading client directory...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>"""

st2_pos = c.find('<!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->')
st3_pos = c.find('<!-- STAGE 3: ADVISORY & RETAINERS -->')
if st3_pos == -1:
    st3_pos = c.find('<!-- STAGE 3: TARGET INTELLIGENCE')
if st3_pos == -1:
    st3_pos = c.find('<section id="stage-3"')

if st2_pos != -1 and st3_pos != -1:
    c = c[:st2_pos] + rethought_stage2_html + "\n\n    " + c[st3_pos:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Rewrote Stage 2 into clean 2-column executive layout successfully!")
