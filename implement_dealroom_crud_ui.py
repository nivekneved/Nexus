import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# CSS print styles
print_css = """
    @media print {
      body * { visibility: hidden; }
      #printableOfferArea, #printableOfferArea * { visibility: visible; }
      #printableOfferArea { position: absolute; left: 0; top: 0; width: 100%; padding: 20px; background: #ffffff !important; color: #000000 !important; font-family: sans-serif; }
      .sidebar, .topbar-mini, button, .chip { display: none !important; }
    }
"""

pos_css = c.find('</style>')
if pos_css != -1:
    c = c[:pos_css] + print_css + c[pos_css:]

# Deal Room Table HTML block inside Stage 4 / Deal Room card
dealroom_table_card = """
        <!-- EN/FR Commercial Deal Room Table & CRUD Workbench -->
        <div class="card span-12" style="grid-column: span 12; margin-top:14px;">
          <div class="card-head">
            <span class="card-title">EN/FR Commercial Deal Room (MUR / USD / EUR Pricing Workbench)</span>
            <div style="display:flex; gap:8px;">
              <button class="btn-primary" style="background:var(--emerald); color:#fff; padding:6px 12px; font-size:0.82rem;" onclick="openDealRoomModal(0)">➕ Create New Commercial Offer</button>
              <button class="chip" onclick="loadDealRoomOffers()">Refresh Table</button>
            </div>
          </div>

          <!-- Commercial Offers Table -->
          <div style="max-height:460px; overflow:auto; border:1px solid var(--border); border-radius:10px;">
            <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.86rem;">
              <thead style="background:rgba(128,128,128,0.08); position:sticky; top:0; z-index:2;">
                <tr>
                  <th style="padding:10px 12px;">Asset / Product</th>
                  <th style="padding:10px 12px;">Target Client</th>
                  <th style="padding:10px 12px;">14-Day Setup (MUR)</th>
                  <th style="padding:10px 12px;">Monthly Retainer (MUR)</th>
                  <th style="padding:10px 12px;">Full IP Buyout (MUR)</th>
                  <th style="padding:10px 12px;">Created Date</th>
                  <th style="padding:10px 12px; text-align:right;">Actions</th>
                </tr>
              </thead>
              <tbody id="dealRoomTbody">
                <tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">Loading Commercial Deal Room offers...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
"""

pos_st4_bento = c.find('<div class="bento">', c.find('id="stage-4"'))
if pos_st4_bento != -1:
    pos_insert = c.find('</section>', pos_st4_bento)
    pos_end_div = c.rfind('</div>', pos_st4_bento, pos_insert)
    if pos_end_div != -1:
        c = c[:pos_end_div] + "\n" + dealroom_table_card + c[pos_end_div:]

# Add Deal Room Modal & Printable Area
dealroom_modal_html = """
    <!-- DEAL ROOM OFFER EDIT/CREATE MODAL -->
    <div id="dealRoomOfferModal" style="display:none; position:fixed; top:0; left:0; width:100vw; height:100vh; background:rgba(0,0,0,0.75); backdrop-filter:blur(4px); z-index:9999; justify-content:center; align-items:center;">
      <div style="background:var(--bg-card); border:1px solid var(--border-strong); border-radius:14px; width:90%; max-width:760px; max-height:90vh; overflow:auto; padding:24px; box-shadow:0 20px 40px rgba(0,0,0,0.5);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; border-bottom:1px solid var(--border); padding-bottom:12px;">
          <div>
            <div class="eyebrow">EN/FR Commercial Deal Room</div>
            <h2 id="modalDrTitle" style="margin:0; font-size:1.4rem;">Create Commercial Offer</h2>
          </div>
          <button class="chip" onclick="closeDealRoomModal()" style="font-size:1rem; padding:4px 12px;">✕ Close</button>
        </div>

        <input type="hidden" id="drOfferId" value="0" />

        <div class="field-grid" style="grid-template-columns: 1fr 1fr; gap:12px; margin-bottom:14px;">
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Asset / Product Name *</label>
            <input class="field-input" id="drAssetName" placeholder="e.g. TravelTech Suite, Med360" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Target Client Name *</label>
            <input class="field-input" id="drClientName" placeholder="e.g. Sun Resorts, Rogers Ltd" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">14-Day Setup Fee (MUR) *</label>
            <input class="field-input" type="number" id="drSetupFee" value="85000" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Monthly Retainer (MUR) *</label>
            <input class="field-input" type="number" id="drRetainerFee" value="25000" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Full IP Buyout Fee (MUR)</label>
            <input class="field-input" type="number" id="drBuyoutFee" value="2500000" />
          </div>
          <div>
            <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Operating Vertical</label>
            <select class="field-select" id="drVertical">
              <option value="travel_dmc">Travel &amp; Hospitality (DMC)</option>
              <option value="clinic">Medical Clinics &amp; Healthcare</option>
              <option value="sme">Enterprise SME</option>
              <option value="financial">Financial &amp; IT Services</option>
            </select>
          </div>
        </div>

        <div style="margin-bottom:14px;">
          <label style="font-size:0.75rem; font-weight:600; color:var(--accent); text-transform:uppercase; margin-bottom:4px; display:block;">Commercial Pitch (EN / FR Notes)</label>
          <textarea class="field-input" id="drPitchEn" rows="3" placeholder="14-Day Turnkey Deployment pitch notes..."></textarea>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center;">
          <button class="btn-primary" style="background:var(--accent); color:#0b0e14;" onclick="printSingleDealRoomOffer()">🖨️ Print Commercial Sheet (PDF)</button>
          <div style="display:flex; gap:10px;">
            <button class="chip" onclick="closeDealRoomModal()">Cancel</button>
            <button class="btn-primary" onclick="saveDealRoomOffer()">Save Offer</button>
          </div>
        </div>
      </div>
    </div>

    <!-- PRINTABLE OFFER AREA FOR BROWSER PRINT/PDF EXPORT -->
    <div id="printableOfferArea" style="display:none;"></div>
"""

pos_body_end = c.find('</body>')
if pos_body_end != -1:
    c = c[:pos_body_end] + dealroom_modal_html + "\n\n" + c[pos_body_end:]

# Add JS functions for Deal Room CRUD & Printing
dealroom_js = """
    let loadedDealRoomOffers = [];

    async function loadDealRoomOffers() {
      const tbody = document.getElementById('dealRoomTbody');
      if (!tbody) return;
      tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">Loading Commercial Deal Room offers...</td></tr>';

      try {
        const r = await fetch('/api/dealroom/list');
        const d = await r.json();
        if (!d.ok || !d.offers) {
          tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">No commercial offers found. Click "Create New Commercial Offer" to add one.</td></tr>';
          return;
        }

        loadedDealRoomOffers = d.offers;
        if (!d.offers.length) {
          tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">No commercial offers found. Click "Create New Commercial Offer" to add one.</td></tr>';
          return;
        }

        tbody.innerHTML = '';
        for (const o of d.offers) {
          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid var(--border)';

          const setupMur = Number(o.setup_fee_mur || 85000).toLocaleString();
          const retainerMur = Number(o.retainer_mur || 25000).toLocaleString();
          const buyoutMur = Number(o.buyout_mur || 2500000).toLocaleString();

          tr.innerHTML = `
            <td style="padding:10px 12px; font-weight:600; color:var(--accent);">${escHtml(o.asset_name)}</td>
            <td style="padding:10px 12px; font-weight:600;">${escHtml(o.client_name)}</td>
            <td style="padding:10px 12px; color:var(--emerald);">Rs ${setupMur}</td>
            <td style="padding:10px 12px; color:var(--text);">Rs ${retainerMur} / mo</td>
            <td style="padding:10px 12px; color:var(--muted);">Rs ${buyoutMur}</td>
            <td style="padding:10px 12px; color:var(--muted); font-size:0.8rem;">${(o.created_at || '').split(' ')[0]}</td>
            <td style="padding:10px 12px; text-align:right;">
              <button class="chip" style="margin-right:4px;" onclick="openDealRoomModal(${o.id})">Edit</button>
              <button class="chip" style="margin-right:4px; color:var(--accent);" onclick="printOfferById(${o.id})">🖨️ Print</button>
              <button class="chip" style="color:var(--rose);" onclick="deleteDealRoomOffer(${o.id})">Delete</button>
            </td>
          `;
          tbody.appendChild(tr);
        }
      } catch (err) {
        tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--rose);">Error loading Deal Room offers.</td></tr>';
      }
    }

    function openDealRoomModal(id = 0) {
      document.getElementById('drOfferId').value = id;
      if (id > 0) {
        const o = loadedDealRoomOffers.find(x => x.id === id);
        if (o) {
          document.getElementById('modalDrTitle').textContent = `Edit Commercial Offer: ${o.asset_name}`;
          document.getElementById('drAssetName').value = o.asset_name || '';
          document.getElementById('drClientName').value = o.client_name || '';
          document.getElementById('drSetupFee').value = o.setup_fee_mur || 85000;
          document.getElementById('drRetainerFee').value = o.retainer_mur || 25000;
          document.getElementById('drBuyoutFee').value = o.buyout_mur || 2500000;
          document.getElementById('drVertical').value = o.vertical || 'travel_dmc';
          document.getElementById('drPitchEn').value = o.pitch_en || '';
        }
      } else {
        document.getElementById('modalDrTitle').textContent = 'Create Commercial Offer';
        document.getElementById('drAssetName').value = 'TravelTech Suite';
        document.getElementById('drClientName').value = 'Enterprise Client';
        document.getElementById('drSetupFee').value = 85000;
        document.getElementById('drRetainerFee').value = 25000;
        document.getElementById('drBuyoutFee').value = 2500000;
        document.getElementById('drPitchEn').value = '';
      }
      document.getElementById('dealRoomOfferModal').style.display = 'flex';
    }

    function closeDealRoomModal() {
      document.getElementById('dealRoomOfferModal').style.display = 'none';
    }

    async function saveDealRoomOffer() {
      const id = parseInt(document.getElementById('drOfferId').value) || 0;
      const asset = document.getElementById('drAssetName').value.trim();
      const client = document.getElementById('drClientName').value.trim();
      if (!asset || !client) { alert('Please enter both Asset Name and Target Client Name.'); return; }

      const req = {
        id: id,
        asset_name: asset,
        client_name: client,
        setup_fee_mur: parseInt(document.getElementById('drSetupFee').value) || 85000,
        retainer_mur: parseInt(document.getElementById('drRetainerFee').value) || 25000,
        buyout_mur: parseInt(document.getElementById('drBuyoutFee').value) || 2500000,
        vertical: document.getElementById('drVertical').value,
        pitch_en: document.getElementById('drPitchEn').value,
      };

      try {
        const r = await fetch('/api/dealroom/save', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(req)
        });
        const d = await r.json();
        if (d.ok) {
          closeDealRoomModal();
          loadDealRoomOffers();
        } else {
          alert('Failed to save offer.');
        }
      } catch (err) {
        alert('Error saving offer.');
      }
    }

    async function deleteDealRoomOffer(id) {
      if (!confirm('Are you sure you want to delete this commercial offer?')) return;
      try {
        const r = await fetch('/api/dealroom/' + id, { method: 'DELETE' });
        const d = await r.json();
        if (d.ok) loadDealRoomOffers();
      } catch (err) {
        alert('Error deleting offer.');
      }
    }

    function printOfferById(id) {
      const o = loadedDealRoomOffers.find(x => x.id === id);
      if (!o) return;

      const printArea = document.getElementById('printableOfferArea');
      printArea.innerHTML = `
        <div style="font-family:sans-serif; max-width:800px; margin:0 auto; padding:24px; color:#111;">
          <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid #111; padding-bottom:12px; margin-bottom:20px;">
            <div>
              <h1 style="margin:0; font-size:1.8rem; color:#0f172a;">COMMERCIAL PITCH &amp; LICENSING TERMS</h1>
              <div style="font-size:0.9rem; color:#475569; margin-top:4px;">Author &amp; IP Architect: Karuna Deven Pawaray · Mauritius</div>
            </div>
            <div style="text-align:right;">
              <strong style="font-size:1.1rem; color:#0284c7;">${escHtml(o.asset_name)}</strong>
              <div style="font-size:0.85rem; color:#64748b;">Target: ${escHtml(o.client_name)}</div>
            </div>
          </div>

          <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:16px; margin-bottom:20px;">
            <h3 style="margin-top:0; color:#0f172a; border-bottom:1px solid #cbd5e1; padding-bottom:6px;">COMMERCIAL LICENSING TIERS</h3>
            <table style="width:100%; border-collapse:collapse; margin-top:10px;">
              <tr>
                <td style="padding:8px 0; font-weight:600;">Tier 1: 14-Day Turnkey White-Label Setup</td>
                <td style="text-align:right; font-weight:700; color:#059669;">Rs ${Number(o.setup_fee_mur).toLocaleString()} MUR</td>
              </tr>
              <tr>
                <td style="padding:8px 0; font-weight:600;">Tier 2: Monthly Retainer &amp; IP Maintenance</td>
                <td style="text-align:right; font-weight:700; color:#0284c7;">Rs ${Number(o.retainer_mur).toLocaleString()} MUR / month</td>
              </tr>
              <tr>
                <td style="padding:8px 0; font-weight:600;">Tier 3: Full Enterprise IP Buyout &amp; Source Code Transfer</td>
                <td style="text-align:right; font-weight:700; color:#475569;">Rs ${Number(o.buyout_mur).toLocaleString()} MUR</td>
              </tr>
            </table>
          </div>

          <div style="margin-bottom:20px;">
            <h3 style="color:#0f172a; border-bottom:1px solid #cbd5e1; padding-bottom:6px;">PROPOSAL EXECUTIVE SUMMARY</h3>
            <div style="white-space:pre-wrap; font-size:0.9rem; line-height:1.6; color:#334155;">${escHtml(o.pitch_en || o.pitch_fr || '14-Day Turnkey Deployment with zero routine coding.')}</div>
          </div>

          <div style="border-top:1px solid #e2e8f0; padding-top:12px; font-size:0.8rem; color:#64748b; text-align:center;">
            Confidential B2B Commercial Proposal · Generated via aiDeven Executive Command Center · ${new Date().toLocaleDateString()}
          </div>
        </div>
      `;

      printArea.style.display = 'block';
      window.print();
      setTimeout(() => { printArea.style.display = 'none'; }, 1000);
    }

    function printSingleDealRoomOffer() {
      const id = parseInt(document.getElementById('drOfferId').value);
      if (id > 0) printOfferById(id);
    }
"""

pos_load_brief_fn = c.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1:
    c = c[:pos_load_brief_fn] + dealroom_js + "\n\n    " + c[pos_load_brief_fn:]

# Call loadDealRoomOffers when Stage 4 opens
c = c.replace("if (num === 4) loadClientsDirectory();", "if (num === 4) { loadClientsDirectory(); loadDealRoomOffers(); }")

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Implemented Commercial Deal Room CRUD & Print Workbench successfully!")
