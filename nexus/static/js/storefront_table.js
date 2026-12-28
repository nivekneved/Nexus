function toggleSelectAllStorefrontRows(masterCb) {
  const cbs = document.querySelectorAll('.sf-row-cb');
  cbs.forEach(cb => cb.checked = masterCb.checked);
}

function filterStorefrontCategory(cat, btn) {
  currentStorefrontCategory = cat;
  document.querySelectorAll('.sf-cat-tab').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');

  const rows = document.querySelectorAll('.sf-row');
  let visibleCount = 0;
  rows.forEach((row, idx) => {
    const rowCat = row.getAttribute('data-cat') || '';
    if (cat === 'all' || rowCat === cat) {
      row.style.display = '';
      visibleCount++;
    } else {
      row.style.display = 'none';
    }
  });

  const badge = document.getElementById('storefrontRecordBadge');
  if (badge) badge.textContent = `${visibleCount} Product Lines`;

  const summary = document.getElementById('sfPaginationSummary');
  if (summary) summary.textContent = `Showing 1-${visibleCount} of ${visibleCount} records`;
}

function searchStorefrontTable() {
  const q = (document.getElementById('storefrontSearchInput')?.value || '').toLowerCase().trim();
  const rows = document.querySelectorAll('.sf-row');
  let visibleCount = 0;

  rows.forEach(row => {
    const text = row.textContent.toLowerCase();
    const rowCat = row.getAttribute('data-cat') || '';
    const matchCat = (currentStorefrontCategory === 'all' || rowCat === currentStorefrontCategory);

    if (matchCat && (!q || text.includes(q))) {
      row.style.display = '';
      visibleCount++;
    } else {
      row.style.display = 'none';
    }
  });

  const badge = document.getElementById('storefrontRecordBadge');
  if (badge) badge.textContent = `${visibleCount} Product Lines`;

  const summary = document.getElementById('sfPaginationSummary');
  if (summary) summary.textContent = `Showing 1-${visibleCount} of ${visibleCount} records`;
}

function changeStorefrontPageSize() {
  searchStorefrontTable();
}

function prevStorefrontPage() {
  // Single page fits all 8 rows
}

function nextStorefrontPage() {
  // Single page fits all 8 rows
}

var _workspaceHistory = _workspaceHistory || [];
var _activeWorkspaceId = _activeWorkspaceId || 'ws-executive-briefing';

function goBackWorkspace() {
  let prev = _workspaceHistory.pop();
  while (prev && prev === _activeWorkspaceId) {
    prev = _workspaceHistory.pop();
  }
  showWorkspace(prev || 'ws-executive-briefing', null, { isBack: true });
}

function showWorkspace(wsId, btn, opts) {
  if (!wsId) wsId = 'ws-executive-briefing';
  if (!Array.isArray(window._workspaceHistory)) window._workspaceHistory = [];
  const prevActive = window._activeWorkspaceId || 'ws-executive-briefing';
  if (!(opts && opts.isBack) && prevActive && prevActive !== wsId) {
    window._workspaceHistory.push(prevActive);
    if (window._workspaceHistory.length > 30) window._workspaceHistory.shift();
  }
  window._activeWorkspaceId = wsId;
  _activeWorkspaceId = wsId;
  document.querySelectorAll('section[id^="ws-"]').forEach(sec => sec.style.display = 'none');
  const target = document.getElementById(wsId);
  if (target) {
    target.style.display = 'block';
  } else {
    const brief = document.getElementById('ws-executive-briefing');
    if (brief) brief.style.display = 'block';
    wsId = 'ws-executive-briefing';
  }

  // Preserve Workspace State via URL Hash & LocalStorage
  if (location.hash !== '#' + wsId) {
    history.replaceState(null, null, '#' + wsId);
  }
  try { localStorage.setItem('activeWorkspace', wsId); } catch(e) {}

  // Highlight Sidebar Menu Link
  if (btn) {
    document.querySelectorAll('.sidebar-menu .menu-link').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  } else {
    document.querySelectorAll('.sidebar-menu .menu-link').forEach(b => {
      const onclickAttr = b.getAttribute('onclick') || '';
      if (onclickAttr.includes(wsId)) {
        b.classList.add('active');
      } else {
        b.classList.remove('active');
      }
    });
  }

  if (wsId === 'ws-settings' && typeof loadSettingsWorkspace === 'function') {
    loadSettingsWorkspace();
  }
  if (wsId === 'ws-safe-contacts' && typeof initSafeContactsView === 'function') {
    initSafeContactsView();
  }
  if (wsId === 'ws-client-directory' && typeof loadClientDirectoryTable === 'function') {
    loadClientDirectoryTable();
  } else if (wsId === 'ws-ebook-storefront' && typeof loadEbookStorefrontWorkspace === 'function') {
    loadEbookStorefrontWorkspace();
  } else if (wsId === 'ws-music-catalog' && typeof loadMusicCatalogWorkspace === 'function') {
    loadMusicCatalogWorkspace();
  } else if (wsId === 'ws-site-monitor' && typeof loadSiteMonitorWorkspace === 'function') {
    loadSiteMonitorWorkspace();
  } else if (wsId === 'ws-skills-hub' && typeof loadSkillsHubWorkspace === 'function') {
    loadSkillsHubWorkspace();
  } else if (wsId === 'ws-addons-hub' && typeof loadAddonsHubPage === 'function') {
    loadAddonsHubPage();
  } else if (wsId === 'ws-skill-detail' && typeof openSkillDetailWorkspace === 'function') {
    const savedSkill = localStorage.getItem('activeSkillDetail') || '';
    if (savedSkill && (!window._skillDetailState || window._skillDetailState.name !== savedSkill)) {
      openSkillDetailWorkspace(savedSkill, true);
    }
  } else if (wsId === 'ws-record-payment' && typeof loadVerifiedTransactionsTable === 'function') {
    loadVerifiedTransactionsTable();
  } else if (wsId === 'ws-whatsapp-brief' && typeof loadWhatsAppBriefData === 'function') {
    loadWhatsAppBriefData();
  } else if ((wsId === 'ws-create-quote' || wsId === 'ws-create-invoice' || wsId === 'ws-quote-editor' || wsId === 'ws-invoice-editor') && typeof populateQuoteClientsAndProducts === 'function') {
    populateQuoteClientsAndProducts();
    if (wsId !== 'ws-quote-editor' && wsId !== 'ws-invoice-editor' && typeof loadFinDocsTable === 'function') loadFinDocsTable(wsId === 'ws-create-quote' ? 'quote' : 'invoice');
  }
}

let allManagementProducts = [];

const _apiGetCache = new Map();
const _inFlightGets = new Map();

async function apiGetCached(url, ttlMs = 15000) {
  const now = Date.now();
  const cached = _apiGetCache.get(url);
  if (cached && (now - cached.ts) < ttlMs) return cached.data;
  if (_inFlightGets.has(url)) return _inFlightGets.get(url);
  const p = fetch(url)
    .then(r => r.json())
    .then(data => {
      _apiGetCache.set(url, { ts: Date.now(), data });
      _inFlightGets.delete(url);
      return data;
    })
    .catch(err => {
      _inFlightGets.delete(url);
      throw err;
    });
  _inFlightGets.set(url, p);
  return p;
}

function invalidateApiCache(prefix = '') {
  if (!prefix) { _apiGetCache.clear(); return; }
  for (const k of Array.from(_apiGetCache.keys())) {
    if (k.startsWith(prefix)) _apiGetCache.delete(k);
  }
}

async function loadStorefrontProductsFromDb() {
  try {
    const d = await apiGetCached('/api/products/list', 15000);
    if (!d.ok || !Array.isArray(d.products)) return;
    const products = d.products;
    allManagementProducts = products.map((p, i) => ({
      id: i + 1,
      product_id: p.id,
      name: p.name || p.id,
      client: p.client || 'Deven Pawaray',
      type: p.type || 'Product',
      setup: Number(p.setup_fee_mur || 0) > 0 ? `Rs ${Number(p.setup_fee_mur).toLocaleString()}` : 'Rs 0 (FOC)',
      sla: Number(p.retainer_mur || 0) > 0 ? `Rs ${Number(p.retainer_mur).toLocaleString()}/mo` : 'Pay-As-You-Go',
      buyout: Number(p.buyout_mur || 0) > 0 ? `Rs ${Number(p.buyout_mur).toLocaleString()}` : '—',
      url: p.domain && p.domain.startsWith('http') ? p.domain : `https://${p.domain || ''}`
    }));
    const sfAllEl = document.getElementById('sfAllCount');
    if (sfAllEl) sfAllEl.textContent = String(products.length);
    const sfBadgeEl = document.getElementById('storefrontRecordBadge');
    if (sfBadgeEl) sfBadgeEl.textContent = `${products.length} Active Lines`;
    const sfSummaryEl = document.getElementById('sfPaginationSummary');
    if (sfSummaryEl) sfSummaryEl.textContent = `Showing 1-${products.length} of ${products.length} records`;
    const tbody = document.getElementById('storefrontTableTbody');
    if (tbody) {
      tbody.innerHTML = products.map((p, idx) => {
        const t = (p.type || '').toLowerCase();
        const cat = t.includes('web') ? 'turnkey' : (t.includes('music') || t.includes('cd') || t.includes('last.fm')) ? 'album' : 'ebook';
        const dom = p.domain || '';
        const href = dom.startsWith('http') ? dom : (dom ? `https://${dom}` : '#');
        const domLabel = dom.replace(/^https?:\/\//, '').split('/')[0] || p.id;
        const setup = Number(p.setup_fee_mur || 0);
        const ret = Number(p.retainer_mur || 0);
        const setupStr = setup > 0 ? `Rs ${setup.toLocaleString()}` : (cat === 'turnkey' ? 'Rs 0 (FOC)' : 'Rs 0 (Free)');
        const retStr = ret > 0 ? `Rs ${ret.toLocaleString()}/mo` : (cat === 'turnkey' ? 'Pay-As-You-Go' : '—');
        return `
          <tr style="border-bottom:1px solid var(--border); cursor:pointer;" class="sf-row" data-cat="${cat}" onclick="openProductClientDetail(event, '${escHtml(p.id)}')">
            <td style="padding:6px 4px; text-align:center;" onclick="event.stopPropagation()"><input type="checkbox" class="sf-row-cb" /></td>
            <td style="padding:6px 6px; color:var(--muted); font-family:monospace;">${idx + 1}</td>
            <td style="padding:6px 8px; line-height:1.3;">
              <div style="font-weight:700; color:var(--accent);">${escHtml(p.name || p.id)}</div>
              <div style="font-size:0.78rem; color:var(--muted);">${escHtml(p.client || 'Deven Pawaray')}</div>
            </td>
            <td style="padding:6px 8px; font-family:monospace;" onclick="event.stopPropagation()"><a href="${escHtml(href)}" target="_blank" rel="noopener" style="color:var(--accent); text-decoration:none;">${escHtml(domLabel)} ↗</a></td>
            <td style="padding:6px 8px; color:var(--muted);">${escHtml(p.type || '')}</td>
            <td style="padding:6px 8px; text-align:right;">${setupStr}</td>
            <td style="padding:6px 8px; text-align:right;">—</td>
            <td style="padding:6px 8px; text-align:right; font-weight:700; color:var(--gold);">${setupStr}</td>
            <td style="padding:6px 8px; text-align:right; color:var(--emerald);">${retStr}</td>
            <td style="padding:6px 8px; text-align:right;" onclick="event.stopPropagation()">
              <button type="button" class="chip" style="background:var(--accent-soft); color:var(--accent); border:1px solid var(--border); cursor:pointer; font-size:0.7rem;" onclick="openProductClientDetail(null, '${escHtml(p.id)}')">Detail Page ↗</button>
            </td>
          </tr>
        `;
      }).join('');
    }
    renderStorefrontMgmtRows(allManagementProducts);
  } catch (_) {}
}



async function toggleNewProductForm(force) {
  const form = document.getElementById('newProductRowForm');
  if (!form) return;
  const show = typeof force === 'boolean' ? force : form.style.display === 'none';
  form.style.display = show ? 'block' : 'none';
  if (!show) return;
  const dl = document.getElementById('npClientList');
  if (dl) {
    const names = new Set();
    if (Array.isArray(allManagementProducts)) allManagementProducts.forEach(p => { if (p.client) names.add(p.client); });
    if (Array.isArray(allLoadedClients) && allLoadedClients.length) {
      allLoadedClients.slice(0, 200).forEach(c => { if (c.legal_name) names.add(c.legal_name); });
    } else {
      try {
        const r = await fetch('/api/clients/list?limit=100');
        const d = await r.json();
        (d.clients || []).forEach(c => { if (c.legal_name) names.add(c.legal_name); });
      } catch (_) {}
    }
    dl.innerHTML = Array.from(names).sort().map(n => `<option value="${escHtml(n)}"></option>`).join('');
  }
  document.getElementById('npClient')?.focus();
}

async function saveNewProductRow() {
  const client = (document.getElementById('npClient')?.value || '').trim();
  const name = (document.getElementById('npName')?.value || '').trim();
  if (!client || !name) return alert('Client Name and Product / Service Name are required.');
  const pid = name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
  const type = document.getElementById('npType')?.value || 'Web App';
  const domain = (document.getElementById('npDomain')?.value || '').trim();
  const registerSite = Boolean(document.getElementById('npMonitorSite')?.checked && domain);
  const r = await fetch('/api/products/row-upsert', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      product_id: pid,
      name,
      type,
      domain,
      client,
      setup_fee_mur: Number(document.getElementById('npSetup')?.value || 0),
      retainer_mur: Number(document.getElementById('npRetainer')?.value || 0),
      buyout_mur: Number(document.getElementById('npBuyout')?.value || 0),
      status: 'Online',
      register_site: registerSite,
    }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error saving product');
  toggleNewProductForm(false);
  ['npClient', 'npName', 'npDomain', 'npSetup', 'npRetainer', 'npBuyout'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });
  await loadStorefrontProductsFromDb();
  if (typeof showToast === 'function') showToast(`✅ Added "${name}" for ${client} in mau.db`, 'success');
}

function loadStorefrontManagementTable() {
  return loadEbookStorefrontWorkspace();
}

let _ebooksCatalog = [];

async function loadEbookStorefrontWorkspace(force = false) {
  const tbody = document.getElementById('ebooksCatalogTbody');
  if (!tbody) return;
  if (force && typeof invalidateApiCache === 'function') invalidateApiCache('/api/addons/ebooks_hub/catalog');
  try {
    const d = await apiGetCached('/api/addons/ebooks_hub/catalog', 15000);
    if (!d.ok) throw new Error('Failed to load ebooks catalog');
    _ebooksCatalog = d.ebooks || [];
    const tEl = document.getElementById('ebKpiTotal');
    const sEl = document.getElementById('ebKpiSplit');
    const pEl = document.getElementById('ebKpiPdfs');
    const cEl = document.getElementById('ebKpiCheckout');
    if (tEl) tEl.textContent = String(d.count || _ebooksCatalog.length);
    if (sEl) sEl.textContent = `${d.paid_count || 0} Paid / ${d.free_count || 0} Free`;
    if (pEl) pEl.textContent = `${d.pdf_ready_count || 0} / ${d.count || _ebooksCatalog.length}`;
    if (cEl) cEl.textContent = `Rs ${Number(d.total_revenue_mur || 0).toLocaleString()} MUR`;
    renderEbookStorefrontRows();
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8" style="padding:16px; color:#ff6b6b;">Error loading ebooks: ${escHtml(e.message)}</td></tr>`;
  }
}

function renderEbookStorefrontRows() {
  const tbody = document.getElementById('ebooksCatalogTbody');
  const badge = document.getElementById('ebookCountBadge');
  if (!tbody) return;
  const q = (document.getElementById('ebookSearchInput')?.value || '').trim().toLowerCase();
  const cat = (document.getElementById('ebookCategoryFilter')?.value || 'ALL').toUpperCase();
  const filtered = _ebooksCatalog.filter(e => {
    if (cat === 'PAID' && e.is_free) return false;
    if (cat === 'FREE' && !e.is_free) return false;
    if (q && !`${e.name || ''} ${e.type || ''} ${e.id || ''}`.toLowerCase().includes(q)) return false;
    return true;
  });
  if (badge) badge.textContent = `${filtered.length} / ${_ebooksCatalog.length} Ebooks`;
  if (!filtered.length) {
    tbody.innerHTML = '<tr><td colspan="8" style="padding:18px; text-align:center; color:var(--muted);">No matching ebooks found.</td></tr>';
    return;
  }
  tbody.innerHTML = filtered.map((e, idx) => {
    const priceTxt = e.is_free ? 'FREE' : `Rs ${Number(e.price_mur || 0).toLocaleString()}`;
    const salesTxt = `${Number(e.sales_count || 0)} sold · Rs ${Number(e.revenue_mur || 0).toLocaleString()}`;
    const st = String(e.status || 'Online');
    const isOk = st.toLowerCase().startsWith('online');
    const stBadge = `<span class="badge mono" style="color:${isOk ? 'var(--emerald)' : '#ff6b6b'}; border:1px solid ${isOk ? 'var(--emerald)' : '#ff6b6b'};">${isOk ? '🟢' : '🚨'} ${escHtml(st)}</span>`;
    const pdfBtn = e.pdf_url ? `<a href="${escHtml(e.pdf_url)}" target="_blank" class="chip" style="text-decoration:none; background:rgba(46,213,115,0.12); color:var(--emerald); font-size:0.7rem;">📄 PDF ↗</a>` : '';
    const pageBtn = e.sales_page_url ? `<a href="${escHtml(e.sales_page_url)}" target="_blank" class="chip" style="text-decoration:none; font-size:0.7rem;">🌐 Page ↗</a>` : '';
    const buyBtn = e.checkout_url ? `<a href="${safeUrl(e.checkout_url)}" target="_blank" class="chip" style="text-decoration:none; background:var(--accent-soft); color:var(--accent); font-size:0.7rem;">🛒 Buy ↗</a>` : '';
    const priceUsd = Math.max(0, Math.round((Number(e.price_mur || 0) / 46) * 100) / 100);
    return `
      <tr style="border-bottom:1px solid var(--border);">
        <td style="padding:10px 6px; text-align:center;"><input type="checkbox" class="row-select-cb" /></td>
        <td style="padding:10px 6px; color:var(--muted);" class="mono">${idx + 1}</td>
        <td style="padding:10px;">
          <div style="font-weight:700; color:var(--accent);">${escHtml(e.name)}</div>
          <div class="mono" style="font-size:0.72rem; color:var(--muted);">${escHtml(e.type || 'Ebook')}</div>
        </td>
        <td style="padding:10px;">${stBadge}</td>
        <td style="padding:10px; text-align:right; font-weight:700; color:var(--emerald);" class="mono num-col">${escHtml(priceTxt)}</td>
        <td style="padding:10px; text-align:right;" class="mono num-col">${escHtml(salesTxt)}</td>
        <td style="padding:10px;"><div style="display:flex; gap:5px; flex-wrap:wrap;">${pdfBtn}${pageBtn}${buyBtn}</div></td>
        <td style="padding:10px; text-align:right;">
          <div style="display:flex; gap:4px; justify-content:flex-end; flex-wrap:nowrap;">
            <button type="button" class="chip" style="background:#38bdf8; color:#090a0f; font-weight:700; font-size:0.7rem;" onclick="checkSingleEbookLive('${escHtml(e.id)}')">🔍 Live</button>
            <button type="button" class="chip" style="background:rgba(236,204,104,0.16); color:var(--gold); font-size:0.7rem;" onclick="runEbookFunnelFromHub('${escHtml(e.name)}', ${priceUsd})">📧 Funnel</button>
            <button type="button" class="chip" style="font-size:0.7rem;" onclick="editEbookRow('${escHtml(e.id)}')">✏️ Edit</button>
            <button type="button" class="chip" style="color:#ff6b6b; font-size:0.7rem;" onclick="deleteEbookRow('${escHtml(e.id)}')">🗑️</button>
          </div>
        </td>
      </tr>`;
  }).join('');
}

function toggleEbookAddForm(force) {
  const card = document.getElementById('ebookAddCard');
  if (!card) return;
  const show = typeof force === 'boolean' ? force : card.style.display === 'none';
  if (!show) {
    const idEl = document.getElementById('ebEditId'); if (idEl) idEl.value = '';
    const tEl = document.getElementById('ebookFormTitle'); if (tEl) tEl.textContent = '➕ Register New Ebook / Lead Magnet';
  }
  card.style.display = show ? 'block' : 'none';
}

function editEbookRow(ebookId) {
  const eb = _ebooksCatalog.find(x => x.id === ebookId);
  if (!eb) return;
  const idEl = document.getElementById('ebEditId'); if (idEl) idEl.value = eb.id;
  const titleEl = document.getElementById('ebNewTitle'); if (titleEl) titleEl.value = eb.name || '';
  const catEl = document.getElementById('ebNewCategory'); if (catEl) catEl.value = eb.type || 'Proprietary Ebook Product';
  const priceEl = document.getElementById('ebNewPriceMur'); if (priceEl) priceEl.value = String(eb.price_mur || 0);
  const urlEl = document.getElementById('ebNewCheckoutUrl'); if (urlEl) urlEl.value = eb.checkout_url || '';
  const formTitle = document.getElementById('ebookFormTitle'); if (formTitle) formTitle.textContent = `✏️ Edit Ebook: ${eb.name}`;
  toggleEbookAddForm(true);
}

async function deleteEbookRow(ebookId) {
  if (!confirm(`Delete ebook '${ebookId}' from catalog?`)) return;
  const r = await fetch(`/api/addons/ebooks_hub/${encodeURIComponent(ebookId)}`, { method: 'DELETE' });
  const d = await r.json();
  if (d.ok) {
    if (typeof showToast === 'function') showToast(`🗑️ Deleted ${ebookId}`, 'info');
    await loadEbookStorefrontWorkspace(true);
  }
}

async function checkSingleEbookLive(ebookId) {
  return _runEbookLiveCheck(ebookId);
}

async function checkAllEbooksLive() {
  return _runEbookLiveCheck('');
}

async function _runEbookLiveCheck(ebookId) {
  const banner = document.getElementById('ebookLiveBanner');
  if (banner) {
    banner.style.display = 'block';
    banner.textContent = ebookId ? `🔍 Checking live purchase URL for ${ebookId}...` : '🔍 Checking live purchase URLs for all ebooks...';
  }
  try {
    const r = await fetch('/api/addons/ebooks_hub/check-live', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ebook_id: ebookId || '' }),
    });
    const d = await r.json();
    if (banner && d.ok) {
      const lines = (d.results || []).map(x => `${x.live ? '🟢' : '🚨'} ${x.name}: HTTP ${x.http_status} (${x.latency_ms}ms) · ${x.note}`).join('\n');
      banner.innerHTML = `<pre class="mono" style="margin:0; white-space:pre-wrap;">Checked ${d.checked} ebook(s): ${d.live_count}/${d.checked} live &amp; purchasable\n${escHtml(lines)}</pre>`;
    }
    await loadEbookStorefrontWorkspace(true);
  } catch (e) {
    if (banner) banner.textContent = `❌ Live check error: ${e.message}`;
  }
}

async function saveNewEbookProduct() {
  const editId = (document.getElementById('ebEditId')?.value || '').trim();
  const title = (document.getElementById('ebNewTitle')?.value || '').trim();
  const category = (document.getElementById('ebNewCategory')?.value || 'Proprietary Ebook Product').trim();
  const priceMur = Number(document.getElementById('ebNewPriceMur')?.value || 0);
  const checkoutUrl = (document.getElementById('ebNewCheckoutUrl')?.value || '').trim();
  if (!title) { alert('Ebook Title is required.'); return; }
  const r = await fetch('/api/addons/ebooks_hub/create', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: editId, title, category, price_mur: priceMur, checkout_url: checkoutUrl }),
  });
  const d = await r.json();
  if (d.ok) {
    if (typeof showToast === 'function') showToast(`📚 Saved ${d.title}`, 'success');
    toggleEbookAddForm(false);
    await loadEbookStorefrontWorkspace(true);
  }
}

async function runEbookFunnelFromHub(ebookTitle, priceUsd) {
  const card = document.getElementById('ebookFunnelOutputCard');
  const titleEl = document.getElementById('ebookFunnelTitle');
  const bodyEl = document.getElementById('ebookFunnelBody');
  if (card) card.style.display = 'block';
  if (titleEl) titleEl.textContent = `📧 5-Day Sales Funnel · ${ebookTitle}`;
  if (bodyEl) bodyEl.textContent = 'Generating 5-day email funnel & checkout links...';
  const r = await fetch('/api/addons/ebooks_hub/funnel', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ebook_title: ebookTitle, price_usd: Number(priceUsd || 15) }),
  });
  const d = await r.json();
  if (bodyEl && d.ok) {
    const days = (d.email_funnel_5day || []).map(s => `Day ${s.day}: ${s.subject}`).join('\n');
    bodyEl.textContent =
      `Title: ${d.ebook_title} ($${d.price_usd} USD / Rs ${d.price_mur} MUR)\n` +
      `Gumroad: ${d.checkout_links.gumroad}\n` +
      `${d.checkout_links.mcb_juice ? 'MCB Juice: ' + d.checkout_links.mcb_juice + '\n' : ''}` +
      `MCB Bank: ${d.mcb_settlement}\n\n` +
      `5-Day Sequence:\n${days}`;
  }
}

function renderStorefrontMgmtRows(products) {
  const tbody = document.getElementById('storefrontMgmtTableBody');
  const countBadge = document.getElementById('storefrontMgmtCountBadge');
  if (!tbody) return;

  if (countBadge) {
    countBadge.innerText = `${products.length} Active Products`;
  }

  if (!products || products.length === 0) {
    tbody.innerHTML = '<tr><td colspan="8" style="padding:20px; text-align:center; color:var(--muted);">No matching product records found.</td></tr>';
    return;
  }

  let html = '';
  products.forEach((p, idx) => {
    html += `<tr style="border-bottom:1px solid var(--border);">
      <td style="padding:10px 6px; text-align:center;"><input type="checkbox" class="sfm-cb" /></td>
      <td style="padding:10px; font-family:monospace; color:var(--muted); font-size:0.78rem;">${p.id}</td>
      <td style="padding:10px;">
        <div style="font-weight:700; color:var(--accent); font-size:0.88rem;">${p.name}</div>
        <div style="font-size:0.75rem; color:var(--gold); font-weight:600;" class="mono">👤 ${p.client}</div>
      </td>
      <td style="padding:10px; color:var(--text);">${p.type}</td>
      <td style="padding:10px; font-family:monospace; color:var(--emerald); text-align:right; font-variant-numeric:tabular-nums;">${p.setup}</td>
      <td style="padding:10px; font-family:monospace; color:var(--gold); text-align:right; font-variant-numeric:tabular-nums;">${p.sla}</td>
      <td style="padding:10px; font-family:monospace; color:var(--text); text-align:right; font-variant-numeric:tabular-nums;">${p.buyout}</td>
      <td style="padding:10px; text-align:right;">
        <div style="display:flex; gap:4px; justify-content:flex-end; flex-wrap:wrap;">
          <button type="button" class="chip" style="background:var(--accent-soft); color:var(--accent); border:1px solid var(--border); cursor:pointer; font-size:0.68rem;" onclick="openProductClientDetail(null, '${escHtml(p.id)}')" title="Open Client 360 Detail Page">👁️ Detail Page</button>
          <button class="chip" style="background:var(--emerald-soft); color:var(--emerald); font-size:0.68rem;" onclick="showWorkspace('ws-create-quote')" title="Draft Quote">📝 Quote</button>
          <button class="chip" style="background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.68rem;" onclick="showWorkspace('ws-create-invoice')" title="Draft Invoice">🧾 Invoice</button>
        </div>
      </td>
    </tr>`;
  });

  tbody.innerHTML = html;
}

function filterStorefrontManagementTable() {
  const q = (document.getElementById('storefrontTableSearchInput')?.value || '').toLowerCase().trim();
  if (!q) {
    renderStorefrontMgmtRows(allManagementProducts);
    return;
  }
  const filtered = allManagementProducts.filter(p =>
    p.name.toLowerCase().includes(q) ||
    p.client.toLowerCase().includes(q) ||
    p.type.toLowerCase().includes(q)
  );
  renderStorefrontMgmtRows(filtered);
}

function restoreActiveWorkspaceOnLoad() {
  const hash = (location.hash || '').replace(/^#/, '').trim();
  const saved = (function(){ try { return localStorage.getItem('activeWorkspace'); } catch(e) { return null; } })();
  const targetWs = hash || saved || 'ws-executive-briefing';
  showWorkspace(targetWs);
}

// Backward compatibility alias for showStage
function showStage(stageNum, btn) {
  const stageMap = {
    1: 'ws-executive-briefing', 2: 'ws-client-directory',
    4: 'ws-turnkey-platforms', 7: 'ws-job-applications',
    9: 'ws-target-intel', 10: 'ws-create-quote',
    11: 'ws-create-invoice', 12: 'ws-record-payment', 13: 'ws-opportunity-scorer',
    14: 'ws-overdue-chaser', 15: 'ws-ebook-storefront', 16: 'ws-music-catalog',
    17: 'ws-security-policy', 18: 'ws-disaster-recovery', 19: 'ws-windows-packaging',
    20: 'ws-self-improvement', 21: 'ws-qa-audit'
  };
  const wsId = stageMap[stageNum] || 'ws-executive-briefing';
  showWorkspace(wsId, btn);
}

// OPTIMIZATION 2: 1-Click Quote to Invoice Conversion
function convertQuoteToInvoice() {
  // Move from Quote Editor to Invoice Editor
  showWorkspace('ws-invoice-editor');

  // Copy over Client Name
  const quoteClient = document.getElementById('quoteExistingClientSelect')?.value || document.getElementById('quoteNewClientName')?.value;
  const invClientSel = document.getElementById('invExistingClientSelect');
  if (invClientSel && quoteClient) {
    invClientSel.value = quoteClient;
  }

  // Copy over Line Items
  const quoteItems = document.querySelectorAll('.quote-item-row');
  const invContainer = document.getElementById('invLineItemsContainer');
  if (invContainer && quoteItems.length > 0) {
    invContainer.innerHTML = ''; // Clear default
    quoteItems.forEach(row => {
      const desc = row.querySelector('.q-desc').value;
      const amt = row.querySelector('.q-amt').value;

      const newRow = document.createElement('div');
      newRow.className = 'inv-item-row';
      newRow.style.display = 'grid';
      newRow.style.gridTemplateColumns = '2fr 1fr 30px';
      newRow.style.gap = '6px';
      newRow.style.alignItems = 'center';
      newRow.innerHTML = `<input class="field-input i-desc" style="font-size:0.8rem;" value="${escHtml(desc)}" /><input class="field-input i-amt" type="number" style="font-size:0.8rem;" value="${escHtml(amt)}" oninput="calcLiveInvoiceTotal()" /><button class="chip" style="color:var(--rose); padding:2px; font-size:0.75rem;" onclick="removeInvRow(this)">✕</button>`;
      invContainer.appendChild(newRow);
    });
    if (typeof calcLiveInvoiceTotal === 'function') calcLiveInvoiceTotal();
  }

  alert('⚡ Quote successfully converted to Tax Invoice! You can now generate the PDF.');
  logAiThought('Converted approved quote to tax invoice with 1 click.', 'revenue.quote_to_invoice');
}

// OPTIMIZATION 3: Autonomous Background Lead Harvester (Runs every 60 mins silently)
async function launchAiSwarmEmailHarvestBackground() {
  try {
    const r = await fetch('/api/swarm/email-harvest', { method: 'POST' });
    const d = await r.json();
    if (d.ok && d.new_added_to_mau_db > 0) {
      logAiThought(`[AUTO-HARVESTER]: Discovered ${d.new_added_to_mau_db} new leads in background. Total mau.db records: ${d.total_mau_db_records}.`, 'swarm.background_harvest', {}, d);
      if (typeof loadClientDirectoryTable === 'function') loadClientDirectoryTable();
    }
  } catch (err) {
    console.warn('Background Swarm Harvester Failed', err);
  }
}

// Email harvester runs on button click only (no automatic background polling)


// 1. Autonomous SLA Watchdog (Runs every 4 hours)
async function slaWatchdogCron() {
  try {
    const r = await fetch('/api/watchdog/sla-check', { method: 'POST' });
    const d = await r.json();
    if (d.ok) {
      console.log(`[SLA WATCHDOG]: ${d.message}`);
    }
  } catch(e) {
    console.warn("SLA Watchdog Ping Failed");
  }
}

// 3. Quarterly Ebook Drip
