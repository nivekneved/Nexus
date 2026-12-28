async function _fetchPcdDossier(productId) {
  const r = await fetch(`/api/products/client-detail?product_id=${encodeURIComponent(productId)}`);
  const d = await r.json();
  if (!d.ok) throw new Error(d.detail || 'Failed to load client dossier');
  return d;
}

function _initPcdState(productId, d, pp) {
  window._pcdLastDossier = d;
  window._pcdState = {
    productId,
    clientName: d.client || productId,
    primaryProduct: pp,
    products: d.products || [],
    transactions: d.transactions || [],
    totalContractMur: Number(d.total_contract_mur || d.total_paid_mur || 0),
    prodSearch: '', prodSortKey: 'name', prodSortDir: 'asc',
    txSearch: '', txSortKey: 'tx_date', txSortDir: 'desc',
    editingProdId: null, editingTxId: null,
  };
  return window._pcdState;
}

function _renderPcdTopSection(statusStripHtml, overviewStoryCardHtml, proposalsCardHtml, nextPaymentCardHtml) {
  const topCollapsed = localStorage.getItem('pcdTopSummaryCollapsed') === '1';
  return `
    <div style="padding:4px 0;">
      <div style="display:flex; justify-content:space-between; align-items:center; cursor:pointer; user-select:none; padding:6px 2px;" onclick="pcdToggleSection('pcdTopSummaryBody','pcdTopSummaryChevron','pcdTopSummaryCollapsed','grid')">
        <span class="mono" style="font-size:0.8rem; font-weight:700; color:var(--accent); letter-spacing:0.06em;">CLIENT 360 · STATUS, STORY &amp; PROPOSALS</span>
        <span id="pcdTopSummaryChevron" class="mono" style="font-size:0.85rem; color:var(--muted);">${topCollapsed ? '▸' : '▾'}</span>
      </div>
      <div id="pcdTopSummaryBody" style="display:${topCollapsed ? 'none' : 'grid'}; gap:12px; margin-top:8px;">
        ${statusStripHtml}
        <div style="display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px; align-items:stretch;">
          ${overviewStoryCardHtml}
          ${proposalsCardHtml}
          ${nextPaymentCardHtml}
        </div>
      </div>
    </div>`;
}

function _renderPcdProductsSection(d) {
  const prodCollapsed = localStorage.getItem('pcdSecProdCollapsed') === '1';
  return `
    <div class="card" style="padding:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; cursor:pointer; user-select:none;" onclick="if(!event.target.closest('input,button,select')) pcdToggleSection('pcdSecProdBody','pcdSecProdChev','pcdSecProdCollapsed','block')">
        <span style="font-weight:700; font-size:0.85rem; color:var(--accent);" class="mono">PRODUCTS &amp; SERVICES BOUGHT (<span id="pcdProdCount">${(d.products || []).length}</span>)</span>
        <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
          <input id="pcdProdSearch" class="field-input" placeholder="🔍 Search products..." style="width:170px; padding:4px 8px; font-size:0.75rem;" oninput="window._pcdState.prodSearch=this.value; renderPcdProductsTable();" />
          <button type="button" class="chip" style="background:var(--accent); color:#090a0f; font-weight:700; font-size:0.72rem; padding:4px 10px; cursor:pointer;" onclick="pcdToggleAddProdForm()">+ Add Product</button>
          <span id="pcdSecProdChev" class="mono" style="font-size:0.85rem; color:var(--muted); margin-left:4px;">${prodCollapsed ? '▸' : '▾'}</span>
        </div>
      </div>
      <div id="pcdSecProdBody" style="display:${prodCollapsed ? 'none' : 'block'}; margin-top:10px;">
        <div id="pcdAddProdForm" style="display:none; margin-bottom:10px; padding:10px; border:1px solid var(--border); border-radius:8px; background:rgba(0,0,0,0.28);">
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(130px, 1fr)); gap:8px;">
            <input id="pcdNewProdId" class="field-input" placeholder="Slug ID (e.g. site_addon)" style="font-size:0.76rem;" />
            <input id="pcdNewProdName" class="field-input" placeholder="Product Name *" style="font-size:0.76rem;" />
            <input id="pcdNewProdType" class="field-input" value="Web App" placeholder="Type" style="font-size:0.76rem;" />
            <input id="pcdNewProdSetup" class="field-input" type="number" value="0" placeholder="Setup MUR" style="font-size:0.76rem;" />
            <input id="pcdNewProdRet" class="field-input" type="number" value="0" placeholder="Retainer/mo" style="font-size:0.76rem;" />
            <input id="pcdNewProdStatus" class="field-input" value="Online" placeholder="Status" style="font-size:0.76rem;" />
          </div>
          <div style="display:flex; gap:6px; margin-top:8px; justify-content:flex-end;">
            <button type="button" class="chip" style="font-size:0.72rem;" onclick="pcdToggleAddProdForm(false)">Cancel</button>
            <button type="button" class="chip" style="background:var(--emerald); color:#090a0f; font-weight:700; font-size:0.72rem;" onclick="pcdSaveNewProduct()">Save Product</button>
          </div>
        </div>
        <div style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; font-size:0.8rem; text-align:left;">
            <thead><tr style="border-bottom:1px solid var(--border); color:var(--muted);">
              <th style="padding:6px 4px; width:24px; text-align:center;"><input type="checkbox" onclick="toggleTableSelectAll(this)" /></th>
              <th style="padding:6px 6px; width:28px;">#</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortProducts('name')">Product ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortProducts('type')">Type ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortProducts('setup_fee_mur')">Setup ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortProducts('retainer_mur')">Retainer ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortProducts('status')">Status ↕</th>
              <th style="padding:6px 8px; text-align:right;">Actions</th>
            </tr></thead>
            <tbody id="pcdProdTbody"></tbody>
          </table>
        </div>
      </div>
    </div>`;
}

function _renderPcdAddTxForm() {
  return `
    <div id="pcdAddTxForm" style="display:none; margin-bottom:10px; padding:10px; border:1px solid var(--border); border-radius:8px; background:rgba(0,0,0,0.28);">
      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:8px;">
        <input id="pcdNewTxDate" class="field-input" type="date" style="font-size:0.76rem;" />
        <input id="pcdNewTxDesc" class="field-input" placeholder="Description (what it is for) *" style="font-size:0.76rem;" />
        <input id="pcdNewTxAmt" class="field-input" type="number" placeholder="Amount MUR *" style="font-size:0.76rem;" />
        <input id="pcdNewTxProv" class="field-input" value="MCB Bank" placeholder="Provider" style="font-size:0.76rem;" />
        <input id="pcdNewTxRef" class="field-input" placeholder="Ref # (optional)" style="font-size:0.76rem;" />
      </div>
      <div style="display:flex; gap:6px; margin-top:8px; justify-content:flex-end;">
        <button type="button" class="chip" style="font-size:0.72rem;" onclick="pcdToggleAddTxForm(false)">Cancel</button>
        <button type="button" class="chip" style="background:var(--emerald); color:#090a0f; font-weight:700; font-size:0.72rem;" onclick="pcdSaveNewTx()">Save Payment</button>
      </div>
    </div>`;
}

function _renderPcdTxSection(d) {
  const txCollapsed = localStorage.getItem('pcdSecTxCollapsed') === '1';
  return `
    <div class="card" style="padding:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; cursor:pointer; user-select:none;" onclick="if(!event.target.closest('input,button,select')) pcdToggleSection('pcdSecTxBody','pcdSecTxChev','pcdSecTxCollapsed','block')">
        <div>
          <span style="font-weight:700; font-size:0.85rem; color:var(--emerald);" class="mono">ITEMIZED PAYMENTS MADE (<span id="pcdTxCount">${(d.transactions || []).length}</span>)</span>
          <span id="pcdTxTotal" class="mono" style="color:var(--text); margin-left:10px; font-size:0.8rem;">Total: Rs ${Number(d.total_contract_mur || d.total_paid_mur || 0).toLocaleString()} · <strong style="color:var(--emerald);">Paid: Rs ${Number(d.total_paid_mur || 0).toLocaleString()}</strong> · <strong style="color:${Number(d.balance_left_mur || 0) > 0 ? 'var(--gold)' : 'var(--emerald)'};">Left: Rs ${Number(d.balance_left_mur || 0).toLocaleString()} MUR</strong></span>
        </div>
        <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
          <input id="pcdTxSearch" class="field-input" placeholder="🔍 Search payments..." style="width:170px; padding:4px 8px; font-size:0.75rem;" oninput="window._pcdState.txSearch=this.value; renderPcdTxTable();" />
          <button type="button" class="chip" style="background:var(--emerald); color:#090a0f; font-weight:700; font-size:0.72rem; padding:4px 10px; cursor:pointer;" onclick="pcdToggleAddTxForm()">+ Add Payment</button>
          <span id="pcdSecTxChev" class="mono" style="font-size:0.85rem; color:var(--muted); margin-left:4px;">${txCollapsed ? '▸' : '▾'}</span>
        </div>
      </div>
      <div id="pcdSecTxBody" style="display:${txCollapsed ? 'none' : 'block'}; margin-top:10px;">
        ${_renderPcdAddTxForm()}
        <div style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; font-size:0.8rem; text-align:left;">
            <thead><tr style="border-bottom:1px solid var(--border); color:var(--muted);">
              <th style="padding:6px 4px; width:24px; text-align:center;"><input type="checkbox" onclick="toggleTableSelectAll(this)" /></th>
              <th style="padding:6px 6px; width:28px;">#</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortTx('tx_ref')">Ref # ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortTx('tx_date')">Date ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortTx('description')">Description ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortTx('amount_mur')">Amount ↕</th>
              <th style="padding:6px 8px; cursor:pointer;" onclick="pcdSortTx('provider')">Provider ↕</th>
              <th style="padding:6px 8px; text-align:right;">Actions</th>
            </tr></thead>
            <tbody id="pcdTxTbody"></tbody>
          </table>
        </div>
      </div>
    </div>`;
}

function _renderPcdBottomSections(d, docsHtml) {
  const chatCollapsed = localStorage.getItem('pcdSecChatCollapsed') === '1';
  const docsCollapsed = localStorage.getItem('pcdSecDocsCollapsed') === '1';
  return `
    <div class="card" style="padding:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; cursor:pointer; user-select:none;" onclick="pcdToggleSection('pcdSecChatBody','pcdSecChatChev','pcdSecChatCollapsed','block')">
        <span style="font-weight:700; font-size:0.82rem; color:var(--accent);" class="mono">💬 CHAT &amp; INTERACTION BRIEF (${Number((d.chat_brief && d.chat_brief.whatsapp_count) || 0)} WhatsApp · ${Number((d.chat_brief && d.chat_brief.email_count) || 0)} Email(s))</span>
        <span id="pcdSecChatChev" class="mono" style="font-size:0.85rem; color:var(--muted);">${chatCollapsed ? '▸' : '▾'}</span>
      </div>
      <div id="pcdSecChatBody" style="display:${chatCollapsed ? 'none' : 'block'}; margin-top:8px;">
        ${_buildPcdChatBriefHtml(d)}
      </div>
    </div>
    <div class="card" style="padding:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; cursor:pointer; user-select:none;" onclick="pcdToggleSection('pcdSecDocsBody','pcdSecDocsChev','pcdSecDocsCollapsed','block')">
        <span style="font-weight:700; font-size:0.82rem;" class="mono">QUOTES &amp; INVOICES (${(d.financial_documents || []).length})</span>
        <span id="pcdSecDocsChev" class="mono" style="font-size:0.85rem; color:var(--muted);">${docsCollapsed ? '▸' : '▾'}</span>
      </div>
      <div id="pcdSecDocsBody" style="display:${docsCollapsed ? 'none' : 'block'}; margin-top:8px;">
        ${docsHtml}
      </div>
    </div>`;
}

function _renderPcdLayout(box, d, pp, productId) {
  if (!box) return;
  const { docsHtml, crmHtml } = _buildPcdCrmAndDocsHtml(d);
  const { statusStripHtml, overviewStoryCardHtml, proposalsCardHtml, nextPaymentCardHtml } = _buildPcdTopSummaryHtml(d, pp, productId, crmHtml);
  const resumeBar = `<div id="pcdHistoryResumeBox" style="display:none; margin-bottom:12px;"></div>`;
  box.innerHTML = [
    resumeBar,
    _renderPcdTopSection(statusStripHtml, overviewStoryCardHtml, proposalsCardHtml, nextPaymentCardHtml),
    _renderPcdProductsSection(d),
    _renderPcdTxSection(d),
    _renderPcdBottomSections(d, docsHtml),
  ].join('');
  renderPcdProductsTable();
  renderPcdTxTable();
}

async function openProductClientDetail(ev, productId) {
  if (ev && ev.target && ev.target.closest('a, button, input, select')) return;
  showWorkspace('ws-product-client-detail');
  const titleEl = document.getElementById('pcdTitle');
  const box = document.getElementById('pcdContent');
  if (titleEl) titleEl.textContent = `Loading ${productId}...`;
  if (box) box.innerHTML = '<div class="card" style="padding:16px; color:var(--muted);">Loading full client &amp; product history from mau.db...</div>';
  try {
    const d = await _fetchPcdDossier(productId);
    if (titleEl) titleEl.textContent = d.client || productId;
    const pp = d.primary_product || (d.products && d.products[0]) || {};
    _initPcdState(productId, d, pp);
    _renderPcdLayout(box, d, pp, productId);
  } catch (e) {
    if (box) box.innerHTML = `<div class="card" style="padding:16px; color:#ff6b6b;">Error loading detail: ${escHtml(e.message)}</div>`;
  }
}

function toggleTableSelectAll(masterCb) {
  const tbl = masterCb && masterCb.closest('table');
  if (!tbl) return;
  tbl.querySelectorAll('tbody input.row-select-cb').forEach(cb => { cb.checked = masterCb.checked; });
}

function sortHtmlTable(thEl, colIndex) {
  const table = thEl && thEl.closest('table');
  const tbody = table && table.querySelector('tbody');
  if (!tbody) return;
  const rows = Array.from(tbody.querySelectorAll('tr'));
  if (rows.length <= 1 && rows[0] && rows[0].cells.length <= 1) return;
  const curDir = thEl.dataset.sortDir === 'asc' ? 'desc' : 'asc';
  thEl.dataset.sortDir = curDir;
  const dir = curDir === 'asc' ? 1 : -1;
  const parseVal = (cell) => {
    const raw = (cell ? cell.textContent : '').replace(/\s+/g, ' ').trim();
    const numMatch = raw.replace(/,/g, '').match(/-?\d+(?:\.\d+)?/);
    if (numMatch && /^(?:Rs|MUR|\$|\d|#)/i.test(raw)) return parseFloat(numMatch[0]);
    return raw.toLowerCase();
  };
  rows.sort((a, b) => {
    const va = parseVal(a.cells[colIndex]);
    const vb = parseVal(b.cells[colIndex]);
    if (typeof va === 'number' && typeof vb === 'number') return (va - vb) * dir;
    return String(va).localeCompare(String(vb)) * dir;
  });
  rows.forEach(r => tbody.appendChild(r));
}

function pcdToggleSection(bodyId, chevId, storageKey, openDisplay = 'block') {
  const body = document.getElementById(bodyId);
  const chev = document.getElementById(chevId);
  if (!body) return;
  const hide = body.style.display !== 'none';
  body.style.display = hide ? 'none' : openDisplay;
  if (chev) chev.textContent = hide ? '▸' : '▾';
  try { localStorage.setItem(storageKey, hide ? '1' : '0'); } catch (_) {}
}

function pcdSortProducts(key) {
  const st = window._pcdState;
  if (!st) return;
  st.prodSortDir = (st.prodSortKey === key && st.prodSortDir === 'asc') ? 'desc' : 'asc';
  st.prodSortKey = key;
  renderPcdProductsTable();
}

function pcdSortTx(key) {
  const st = window._pcdState;
  if (!st) return;
  st.txSortDir = (st.txSortKey === key && st.txSortDir === 'asc') ? 'desc' : 'asc';
  st.txSortKey = key;
  renderPcdTxTable();
}

function renderPcdProductsTable() {
  const st = window._pcdState;
  const tbody = document.getElementById('pcdProdTbody');
  if (!st || !tbody) return;
  const q = (st.prodSearch || '').toLowerCase().trim();
  let rows = (st.products || []).filter(p => !q || `${p.name} ${p.type} ${p.status} ${p.id}`.toLowerCase().includes(q));
  const pk = st.prodSortKey || 'name';
  const pdir = st.prodSortDir === 'desc' ? -1 : 1;
  rows.sort((a, b) => {
    if (pk === 'setup_fee_mur' || pk === 'retainer_mur') return (Number(a[pk] || 0) - Number(b[pk] || 0)) * pdir;
    return String(a[pk] || '').localeCompare(String(b[pk] || '')) * pdir;
  });
  const cntEl = document.getElementById('pcdProdCount');
  if (cntEl) cntEl.textContent = `${rows.length}/${(st.products || []).length}`;

  tbody.innerHTML = rows.map((p, idx) => {
    const pid = String(p.id || '');
    const cbCell = `<td style="padding:6px 4px; text-align:center;"><input type="checkbox" class="row-select-cb" /></td><td style="padding:6px 6px; color:var(--muted);" class="mono">${idx + 1}</td>`;
    if (st.editingProdId === pid) {
      return `<tr style="border-bottom:1px solid var(--border); background:rgba(46,213,115,0.06);">
        ${cbCell}
        <td style="padding:6px;"><input id="epName" class="field-input" value="${escHtml(p.name || '')}" style="font-size:0.75rem; padding:4px;" /></td>
        <td style="padding:6px;"><input id="epType" class="field-input" value="${escHtml(p.type || '')}" style="font-size:0.75rem; padding:4px; width:95px;" /></td>
        <td style="padding:6px;"><input id="epSetup" class="field-input" type="number" value="${Number(p.setup_fee_mur || 0)}" style="font-size:0.75rem; padding:4px; width:95px;" /></td>
        <td style="padding:6px;"><input id="epRet" class="field-input" type="number" value="${Number(p.retainer_mur || 0)}" style="font-size:0.75rem; padding:4px; width:95px;" /></td>
        <td style="padding:6px;"><input id="epStatus" class="field-input" value="${escHtml(p.status || 'Online')}" style="font-size:0.75rem; padding:4px; width:85px;" /></td>
        <td style="padding:6px; text-align:right; white-space:nowrap;">
          <button type="button" class="chip" style="background:var(--emerald); color:#090a0f; font-weight:700; font-size:0.7rem;" onclick="pcdSaveProductRow('${escHtml(pid)}')">Save</button>
          <button type="button" class="chip" style="font-size:0.7rem;" onclick="window._pcdState.editingProdId=null; renderPcdProductsTable();">Cancel</button>
        </td>
      </tr>`;
    }
    return `<tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
      ${cbCell}
      <td style="padding:8px; font-weight:700; color:var(--accent);">${escHtml(p.name)}</td>
      <td style="padding:8px;" class="mono">${escHtml(p.type || '')}</td>
      <td style="padding:8px;" class="mono">Rs ${Number(p.setup_fee_mur || 0).toLocaleString()}</td>
      <td style="padding:8px;" class="mono">Rs ${Number(p.retainer_mur || 0).toLocaleString()}/mo</td>
      <td style="padding:8px;" class="mono">${escHtml(p.status || 'Online')}</td>
      <td style="padding:8px; text-align:right; white-space:nowrap;">
        <button type="button" class="chip" style="background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.68rem;" onclick="window._pcdState.editingProdId='${escHtml(pid)}'; renderPcdProductsTable();">✏️ Edit</button>
        <button type="button" class="chip" style="background:rgba(255,107,107,0.15); color:#ff6b6b; font-size:0.68rem;" onclick="pcdDeleteProductRow('${escHtml(pid)}')">🗑️ Delete</button>
      </td>
    </tr>`;
  }).join('') || '<tr><td colspan="8" style="padding:10px; color:var(--muted);">No matching products.</td></tr>';
}

function renderPcdTxTable() {
  const st = window._pcdState;
  const tbody = document.getElementById('pcdTxTbody');
  if (!st || !tbody) return;
  const q = (st.txSearch || '').toLowerCase().trim();
  let rows = (st.transactions || []).filter(t => !q || `${t.tx_ref} ${t.tx_date} ${t.description} ${t.client_name} ${t.provider} ${t.amount_mur}`.toLowerCase().includes(q));
  const tk = st.txSortKey || 'tx_date';
  const tdir = st.txSortDir === 'asc' ? 1 : -1;
  rows.sort((a, b) => {
    if (tk === 'amount_mur') return (Number(a.amount_mur || 0) - Number(b.amount_mur || 0)) * tdir;
    return String(a[tk] || '').localeCompare(String(b[tk] || '')) * tdir;
  });

  const cntEl = document.getElementById('pcdTxCount');
  if (cntEl) cntEl.textContent = `${rows.length}/${(st.transactions || []).length}`;
  const totEl = document.getElementById('pcdTxTotal');
  if (totEl) {
    const paid = rows.reduce((acc, r) => acc + Number(r.amount_mur || 0), 0);
    const totalScope = Math.max(paid, Number(st.totalContractMur || 0));
    const left = Math.max(0, totalScope - paid);
    totEl.innerHTML = `Total: Rs ${totalScope.toLocaleString()} · <strong style="color:var(--emerald);">Paid: Rs ${paid.toLocaleString()}</strong> · <strong style="color:${left > 0 ? 'var(--gold)' : 'var(--emerald)'};">Left: Rs ${left.toLocaleString()} MUR</strong>`;
  }

  tbody.innerHTML = rows.map((t, idx) => {
    const tid = Number(t.id || 0);
    const cbCell = `<td style="padding:6px 4px; text-align:center;"><input type="checkbox" class="row-select-cb" /></td><td style="padding:6px 6px; color:var(--muted);" class="mono">${idx + 1}</td>`;
    if (st.editingTxId === tid) {
      return `<tr style="border-bottom:1px solid var(--border); background:rgba(46,213,115,0.06);">
        ${cbCell}
        <td style="padding:6px;"><input id="etRef" class="field-input" value="${escHtml(t.tx_ref || '')}" style="font-size:0.74rem; padding:4px; width:110px;" /></td>
        <td style="padding:6px;"><input id="etDate" class="field-input" type="date" value="${escHtml(t.tx_date || '')}" style="font-size:0.74rem; padding:4px;" /></td>
        <td style="padding:6px;"><input id="etDesc" class="field-input" value="${escHtml(t.description || t.client_name || '')}" style="font-size:0.74rem; padding:4px; min-width:220px;" /></td>
        <td style="padding:6px;"><input id="etAmt" class="field-input" type="number" value="${Number(t.amount_mur || 0)}" style="font-size:0.74rem; padding:4px; width:95px;" /></td>
        <td style="padding:6px;"><input id="etProv" class="field-input" value="${escHtml(t.provider || '')}" style="font-size:0.74rem; padding:4px; width:110px;" /></td>
        <td style="padding:6px; text-align:right; white-space:nowrap;">
          <button type="button" class="chip" style="background:var(--emerald); color:#090a0f; font-weight:700; font-size:0.7rem;" onclick="pcdSaveTxRow(${tid})">Save</button>
          <button type="button" class="chip" style="font-size:0.7rem;" onclick="window._pcdState.editingTxId=null; renderPcdTxTable();">Cancel</button>
        </td>
      </tr>`;
    }
    return `<tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
      ${cbCell}
      <td style="padding:8px;" class="mono">${escHtml(t.tx_ref || '')}</td>
      <td style="padding:8px;" class="mono">${escHtml(t.tx_date || '')}</td>
      <td style="padding:8px;">${escHtml(t.description || t.client_name || '')}</td>
      <td style="padding:8px; font-weight:700; color:var(--emerald);" class="mono">Rs ${Number(t.amount_mur || 0).toLocaleString()} MUR</td>
      <td style="padding:8px;" class="mono">${escHtml(t.provider || '')}</td>
      <td style="padding:8px; text-align:right; white-space:nowrap;">
        <button type="button" class="chip" style="background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.68rem;" onclick="window._pcdState.editingTxId=${tid}; renderPcdTxTable();">✏️ Edit</button>
        <button type="button" class="chip" style="background:rgba(255,107,107,0.15); color:#ff6b6b; font-size:0.68rem;" onclick="pcdDeleteTxRow(${tid})">🗑️ Delete</button>
      </td>
    </tr>`;
  }).join('') || '<tr><td colspan="8" style="padding:10px; color:var(--muted);">No matching transactions.</td></tr>';
}

function pcdToggleAddProdForm(force) {
  const el = document.getElementById('pcdAddProdForm');
  if (!el) return;
  el.style.display = (typeof force === 'boolean' ? force : el.style.display === 'none') ? 'block' : 'none';
}

async function pcdSaveNewProduct() {
  const st = window._pcdState;
  const pid = (document.getElementById('pcdNewProdId')?.value || '').trim() || `prod_${Date.now()}`;
  const name = (document.getElementById('pcdNewProdName')?.value || '').trim();
  if (!name) return alert('Product Name is required.');
  const r = await fetch('/api/products/row-upsert', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      product_id: pid, name,
      type: document.getElementById('pcdNewProdType')?.value || 'Web App',
      client: st.clientName,
      setup_fee_mur: Number(document.getElementById('pcdNewProdSetup')?.value || 0),
      retainer_mur: Number(document.getElementById('pcdNewProdRet')?.value || 0),
      status: document.getElementById('pcdNewProdStatus')?.value || 'Online',
    }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error adding product');
  openProductClientDetail(null, st.productId);
}

async function pcdSaveProductRow(pid) {
  const st = window._pcdState;
  const orig = (st.products || []).find(p => String(p.id) === pid) || {};
  const r = await fetch('/api/products/row-upsert', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      product_id: pid,
      name: document.getElementById('epName')?.value || orig.name || pid,
      type: document.getElementById('epType')?.value || orig.type || '',
      domain: orig.domain || '',
      client: orig.client || st.clientName,
      setup_fee_mur: Number(document.getElementById('epSetup')?.value || 0),
      retainer_mur: Number(document.getElementById('epRet')?.value || 0),
      status: document.getElementById('epStatus')?.value || 'Online',
    }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error updating product');
  openProductClientDetail(null, st.productId);
}

async function pcdDeleteProductRow(pid) {
  if (!confirm(`Delete product "${pid}" from mau.db?`)) return;
  const r = await fetch('/api/products/delete', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: pid }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error deleting product');
  openProductClientDetail(null, window._pcdState.productId);
}

function pcdToggleAddTxForm(force) {
  const el = document.getElementById('pcdAddTxForm');
  if (!el) return;
  const show = typeof force === 'boolean' ? force : el.style.display === 'none';
  el.style.display = show ? 'block' : 'none';
  if (show && !document.getElementById('pcdNewTxDate').value) {
    document.getElementById('pcdNewTxDate').value = new Date().toISOString().slice(0, 10);
  }
}

async function pcdSaveNewTx() {
  const st = window._pcdState;
  const desc = (document.getElementById('pcdNewTxDesc')?.value || '').trim();
  const amt = Number(document.getElementById('pcdNewTxAmt')?.value || 0);
  if (!desc || amt <= 0) return alert('Description and positive Amount (MUR) are required.');
  const r = await fetch('/api/transactions/add', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      transaction_date: document.getElementById('pcdNewTxDate')?.value || new Date().toISOString().slice(0, 10),
      client_name: st.clientName,
      description: desc,
      amount_mur: amt,
      provider: document.getElementById('pcdNewTxProv')?.value || 'MCB Bank',
      tx_ref: document.getElementById('pcdNewTxRef')?.value || '',
    }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error adding payment');
  openProductClientDetail(null, st.productId);
}

async function pcdSaveTxRow(txId) {
  const st = window._pcdState;
  const orig = (st.transactions || []).find(t => Number(t.id) === txId) || {};
  const r = await fetch('/api/transactions/update', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      tx_id: txId,
      transaction_date: document.getElementById('etDate')?.value || orig.tx_date || '',
      client_name: orig.client_name || st.clientName,
      description: document.getElementById('etDesc')?.value || orig.description || '',
      amount_mur: Number(document.getElementById('etAmt')?.value || 0),
      provider: document.getElementById('etProv')?.value || orig.provider || 'MCB Bank',
      tx_ref: document.getElementById('etRef')?.value || orig.tx_ref || '',
    }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error updating payment');
  openProductClientDetail(null, st.productId);
}

async function pcdDeleteTxRow(txId) {
  if (!confirm(`Delete transaction #${txId} from mau.db?`)) return;
  const r = await fetch('/api/transactions/delete', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tx_id: txId }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error deleting payment');
  openProductClientDetail(null, window._pcdState.productId);
}

function pcdToggleEditClientForm(force) {
  const card = document.getElementById('pcdEditClientCard');
  if (!card) return;
  const show = typeof force === 'boolean' ? force : card.style.display === 'none';
  card.style.display = show ? 'block' : 'none';
  if (show && window._pcdState) {
    const pp = window._pcdState.primaryProduct || {};
    document.getElementById('pcdEditClientName').value = pp.client || window._pcdState.clientName || '';
    document.getElementById('pcdEditProdName').value = pp.name || '';
    document.getElementById('pcdEditDomain').value = pp.domain || '';
    document.getElementById('pcdEditType').value = pp.type || 'Web App';
    document.getElementById('pcdEditSetup').value = Number(pp.setup_fee_mur || 0);
    document.getElementById('pcdEditRetainer').value = Number(pp.retainer_mur || 0);
    document.getElementById('pcdEditBuyout').value = Number(pp.buyout_mur || 0);
    document.getElementById('pcdEditStatus').value = pp.status || 'Online';
    document.getElementById('pcdEditNotes').value = pp.pitch_en || '';
  }
}

async function pcdSaveClientDetails() {
  const st = window._pcdState;
  if (!st) return;
  const clientName = (document.getElementById('pcdEditClientName')?.value || '').trim();
  const prodName = (document.getElementById('pcdEditProdName')?.value || '').trim();
  if (!clientName || !prodName) return alert('Client Name and Product Name are required.');
  const r = await fetch('/api/products/row-upsert', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      product_id: st.productId,
      name: prodName,
      type: document.getElementById('pcdEditType')?.value || 'Web App',
      domain: document.getElementById('pcdEditDomain')?.value || '',
      client: clientName,
      setup_fee_mur: Number(document.getElementById('pcdEditSetup')?.value || 0),
      retainer_mur: Number(document.getElementById('pcdEditRetainer')?.value || 0),
      buyout_mur: Number(document.getElementById('pcdEditBuyout')?.value || 0),
      status: document.getElementById('pcdEditStatus')?.value || 'Online',
      pitch_en: document.getElementById('pcdEditNotes')?.value || '',
    }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error saving client details');
  pcdToggleEditClientForm(false);
  if (typeof showToast === 'function') showToast('✅ Client & Product details saved!', 'success');
  openProductClientDetail(null, st.productId);
}

window._waState = { rows: [], sortKey: 'iso_time', sortDir: 'desc' };

function openWhatsAppBriefPage(btn) {
  showWorkspace('ws-whatsapp-brief', btn);
  loadWhatsAppMessages(false);
  loadWhatsAppQr();
  loadBlockedWhatsAppContacts();
}

async function loadWhatsAppQr() {
  const box = document.getElementById('waQrBox');
  const wrap = document.getElementById('waQrSvgWrap');
  if (!box || !wrap) return;
  try {
    const r = await fetch('/api/whatsapp/qr');
    const d = await r.json();
    if (d.has_qr && d.qr_svg) {
      wrap.innerHTML = d.qr_svg;
      box.style.display = 'block';
    } else {
      box.style.display = 'none';
      wrap.innerHTML = '';
    }
  } catch (_) {}
}

async function startWhatsAppLink() {
  const box = document.getElementById('waQrBox');
  const wrap = document.getElementById('waQrSvgWrap');
  if (box && wrap) {
    box.style.display = 'block';
    wrap.innerHTML = '<div style="color:#090a0f; padding:24px; font-weight:700;">Generating fresh WhatsApp QR code...</div>';
  }
  try {
    const r = await fetch('/api/whatsapp/start-link', { method: 'POST' });
    const d = await r.json();
    if (d.has_qr && d.qr_svg && wrap) {
      wrap.innerHTML = d.qr_svg;
    } else if (d.linked && wrap) {
      wrap.innerHTML = '<div style="color:#059669; padding:20px; font-weight:700;">WhatsApp already linked! Click Sync / Refresh WhatsApp.</div>';
    } else if (wrap) {
      wrap.innerHTML = '<div style="color:#dc2626; padding:20px; font-weight:700;">QR not ready yet — click Link / Refresh QR again in 2 seconds.</div>';
    }
  } catch (_) {}
}

async function loadWhatsAppMessages(triggerSync = false) {
  const badge = document.getElementById('waSyncBadge');
  if (badge) badge.textContent = 'Loading...';
  try {
    const r = await fetch(triggerSync ? '/api/whatsapp/sync' : '/api/whatsapp/messages', {
      method: triggerSync ? 'POST' : 'GET',
    });
    const d = await r.json();
    if (!d.ok) throw new Error(d.detail || 'Failed to load WhatsApp messages');
    window._waState.rows = d.messages || [];
    if (badge) {
      const linkState = d.linked ? 'Linked' : 'Not Linked (run npm run sync)';
      badge.textContent = `${d.total || 0} msgs · ${linkState}`;
    }
    renderWhatsAppTable();
    loadWhatsAppBrief();
    if (triggerSync && typeof showToast === 'function') {
      showToast(`✅ WhatsApp synced (${d.imported || 0} new, ${d.total || 0} total)`, 'success');
    }
  } catch (e) {
    if (badge) badge.textContent = 'Error';
    if (typeof showToast === 'function') showToast(`WhatsApp error: ${e.message}`, 'error');
  }
}

let _waContacts = [];
let _waSelectedChat = '';
let _waSelectedJid = '';
let _waFilterMode = 'all';

function setWhatsAppFilterMode(mode, btn) {
  _waFilterMode = mode || 'all';
  document.querySelectorAll('.wa-filter-chip').forEach(el => {
    el.style.background = '';
    el.style.color = '';
    el.style.fontWeight = '';
  });
  if (btn) {
    btn.style.background = 'var(--accent-soft)';
    btn.style.color = 'var(--accent)';
    btn.style.fontWeight = '700';
  }
  renderWhatsAppContactsList();
}

async function loadWhatsAppBrief() {
  const el = document.getElementById('waBriefContent');
  if (!el) return;
  try {
    const r = await fetch('/api/whatsapp/brief');
    const d = await r.json();
    if (!d.ok) return;
    _waContacts = d.recent_chats || [];
    renderWhatsAppContactsList();
    if (!d.total_messages) {
      el.innerHTML = 'No synced WhatsApp messages yet. Run <code>cd aiCodes\\whatsapp_bridge; npm run sync</code> once to link &amp; sync.';
      return;
    }
    el.innerHTML = `
      <span class="mono" style="color:var(--text);">
        <strong>${d.total_chats}</strong> Contacts · <strong>${Number(d.needs_reply_count || 0)}</strong> Needs Reply · <strong>${d.total_messages}</strong> Messages (<span style="color:var(--emerald);">${d.inbound_count} Inbound</span> · <span style="color:var(--gold);">${d.outbound_count} Outbound</span>)
      </span> — click any contact on the left for their chat summary.
    `;
  } catch (_) {}
}

function renderWhatsAppContactsList() {
  const listEl = document.getElementById('waContactsList');
  const countEl = document.getElementById('waContactsCount');
  if (!listEl) return;
  const q = (document.getElementById('waContactSearch')?.value || '').trim().toLowerCase();
  const filtered = _waContacts.filter(c => {
    if (_waFilterMode === 'needs_reply' && !c.needs_reply) return false;
    if (_waFilterMode === 'direct' && c.is_group) return false;
    if (_waFilterMode === 'groups' && !c.is_group) return false;
    if (q && !`${c.chat_name || ''} ${c.chat_jid || ''} ${c.last_body || ''}`.toLowerCase().includes(q)) return false;
    return true;
  });
  if (countEl) countEl.textContent = `${filtered.length} / ${_waContacts.length}`;
  if (!filtered.length) {
    listEl.innerHTML = '<div style="font-size:0.78rem; color:var(--muted); padding:8px;">No matching WhatsApp contacts yet.</div>';
    return;
  }
  listEl.innerHTML = filtered.map(c => {
    const label = c.chat_name || c.chat_jid || 'Unknown';
    const jid = c.chat_jid || '';
    const active = _waSelectedChat && (_waSelectedChat === label || _waSelectedChat === jid);
    const waitBadge = c.needs_reply ? '<span title="Needs reply" style="font-size:0.68rem;">⏳</span>' : '';
    return `
      <div style="display:flex; gap:8px; align-items:flex-start; background:${active ? 'var(--accent-soft)' : 'rgba(0,0,0,0.22)'}; border:1px solid ${active ? 'var(--accent)' : 'var(--border)'}; border-radius:6px; padding:8px 10px; cursor:pointer; overflow:hidden;" onclick="selectWhatsAppContact('${escHtml(label)}', '${escHtml(jid)}')">
        <input type="checkbox" class="wa-contact-cb" data-jid="${escHtml(jid)}" data-name="${escHtml(label)}" onclick="event.stopPropagation()" style="width:16px; height:16px; flex-shrink:0; margin-top:2px; cursor:pointer;" />
        <div style="flex:1; min-width:0; overflow:hidden;">
          <div style="display:flex; justify-content:space-between; gap:6px; align-items:center;">
            <strong style="color:${active ? 'var(--accent)' : 'var(--text)'}; font-size:0.8rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${waitBadge} ${escHtml(label)}</strong>
            <span style="display:flex; gap:4px; align-items:center; flex-shrink:0;">
              <span class="mono" style="color:var(--gold); font-size:0.7rem;">${Number(c.msg_count || 0)}</span>
              <button type="button" class="chip" style="padding:1px 4px; font-size:0.66rem; color:var(--accent); cursor:pointer;" title="Rename contact" onclick="event.stopPropagation(); renameWhatsAppContact('${escHtml(jid)}', '${escHtml(label)}')">✏️</button>
              <button type="button" class="chip" style="padding:1px 5px; font-size:0.68rem; color:var(--rose); cursor:pointer;" title="Remove / Block contact" onclick="event.stopPropagation(); blockWhatsAppContacts([{chat_jid:'${escHtml(jid)}', chat_name:'${escHtml(label)}'}])">✕</button>
            </span>
          </div>
          <div style="font-size:0.73rem; color:var(--muted); margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escHtml(c.last_body || '')}</div>
        </div>
      </div>
    `;
  }).join('');
}

