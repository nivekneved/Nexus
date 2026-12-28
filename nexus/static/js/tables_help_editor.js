function initSearchBarAutocomplete() {
  document.querySelectorAll('input').forEach(_attachAutocompleteToInput);
  if (!window._acDelegated) {
    window._acDelegated = true;
    document.addEventListener('focusin', (e) => {
      if (e.target && e.target.tagName === 'INPUT') {
        _attachAutocompleteToInput(e.target);
      }
    });
  }
}

function _safeInit(fn) {
  try { fn(); } catch (err) { console.warn('[aiDeven init]', err); }
}

function openPaymentEditor() {
  showWorkspace('ws-payment-editor');
  const tDate = document.getElementById('newTxDate');
  if (tDate && !tDate.value) tDate.value = new Date().toISOString().split('T')[0];
  setTimeout(() => document.getElementById('newTxClientName')?.focus(), 50);
}

function filterHtmlTable(tableId, query) {
  const q = String(query || '').trim().toLowerCase();
  const table = document.getElementById(tableId);
  if (!table) return;
  table.querySelectorAll('tbody tr').forEach((tr) => {
    const txt = (tr.textContent || '').toLowerCase();
    tr.style.display = !q || txt.includes(q) ? '' : 'none';
  });
}

async function loadPageHelpRegistry() {
  if (window._pageHelpRegistry) return window._pageHelpRegistry;
  try {
    const [coreRes, addonRes] = await Promise.all([
      fetch('/static/data/ui_help.json'),
      fetch('/api/addons/help'),
    ]);
    const coreHelp = coreRes.ok ? await coreRes.json() : {};
    const addonHelp = addonRes.ok ? await addonRes.json() : {};
    window._pageHelpRegistry = { ...coreHelp, ...addonHelp };
  } catch (_) {
    window._pageHelpRegistry = {};
  }
  return window._pageHelpRegistry;
}

function initPageHelpButtons() {
  const greet = document.getElementById('greeting');
  if (greet && greet.parentElement && !document.getElementById('globalPageHelpBtn')) {
    const btn = document.createElement('button');
    btn.id = 'globalPageHelpBtn';
    btn.type = 'button';
    btn.className = 'btn-primary';
    btn.style.cssText = 'background:rgba(255,255,255,0.08); color:var(--text); border:1px solid var(--border); font-weight:bold; font-size:0.74rem; padding:4px 10px; white-space:nowrap;';
    btn.textContent = '❓ Help';
    btn.setAttribute('onclick', "openPageHelp(window._activeWorkspaceId || 'ws-executive-briefing')");
    greet.parentElement.appendChild(btn);
  }
}

async function openPageHelp(wsId) {
  const registry = await loadPageHelpRegistry();
  const entry = registry[wsId] || null;
  const titleEl = document.getElementById('pageHelpTitle');
  const cardTitleEl = document.getElementById('pageHelpCardTitle');
  const bodyEl = document.getElementById('pageHelpBody');
  const allEl = document.getElementById('pageHelpAllList');

  if (entry) {
    if (titleEl) titleEl.textContent = `Help: ${entry.title}`;
    if (cardTitleEl) cardTitleEl.textContent = `💡 ${entry.title} — Purpose, What It Does & How to Run`;
    if (bodyEl) {
      const featHtml = Array.isArray(entry.features) && entry.features.length
        ? `<div style="margin-top:10px;"><strong>Key Features &amp; Data Sources:</strong><ul style="margin:4px 0 0 18px; padding:0;">${entry.features.map(f => `<li style="margin-bottom:3px;">${escHtml(f)}</li>`).join('')}</ul></div>`
        : '';
      const stepsHtml = Array.isArray(entry.steps) && entry.steps.length
        ? `<div style="margin-top:10px;"><strong>Step-by-Step Workflow:</strong><div style="margin-top:4px; display:grid; gap:4px;">${entry.steps.map(s => `<div>${escHtml(s)}</div>`).join('')}</div></div>`
        : '';
      const notesHtml = entry.notes
        ? `<div style="margin-top:10px; padding:8px 10px; border-left:3px solid var(--accent); background:rgba(56,189,248,0.06); border-radius:4px;"><strong>Notes &amp; Safeguards:</strong> ${escHtml(entry.notes)}</div>`
        : '';
      bodyEl.innerHTML = `
        <div><strong>What it is for:</strong> ${escHtml(entry.purpose)}</div>
        <div style="margin-top:6px;"><strong>What it does:</strong> ${escHtml(entry.does)}</div>
        ${featHtml}
        ${stepsHtml}
        <div style="margin-top:8px;"><strong>Quick Run:</strong> ${escHtml(entry.how)}</div>
        ${notesHtml}
      `;
    }
  } else {
    if (titleEl) titleEl.textContent = 'Page Help & Operating Guide';
    if (cardTitleEl) cardTitleEl.textContent = '💡 Purpose, What It Does & How to Run';
  }

  if (allEl) {
    allEl.innerHTML = Object.entries(registry).map(([id, g]) => `
      <div style="padding:12px; border:1px solid var(--border); border-radius:8px; background:rgba(128,128,128,0.05);">
        <div style="font-weight:700; color:var(--accent); margin-bottom:4px;">${escHtml(g.title)} <span class="mono" style="font-size:0.72rem; color:var(--muted);">(${escHtml(id)})</span></div>
        <div><strong>What it is for:</strong> ${escHtml(g.purpose)}</div>
        <div><strong>What it does:</strong> ${escHtml(g.does)}</div>
        <div><strong>How to run:</strong> ${escHtml(g.how)}</div>
      </div>
    `).join('');
  }
  showWorkspace('ws-page-help');
}

function _restoreTableColWidths(table, ths) {
  if (!table.id || table.dataset.colWidthsRestored) return;
  table.dataset.colWidthsRestored = '1';
  try {
    const saved = JSON.parse(localStorage.getItem(`aideven_col_widths_${table.id}`) || 'null');
    if (!Array.isArray(saved) || saved.length !== ths.length || !saved.some(w => Number(w) > 0)) return;
    table.style.tableLayout = 'fixed';
    ths.forEach((th, idx) => {
      const w = Number(saved[idx]);
      if (w > 24) {
        th.style.width = `${w}px`;
        th.style.minWidth = `${w}px`;
      }
    });
  } catch (_) {}
}

function _attachColResizeHandle(table, th, ths) {
  if (th.dataset.resizeBound === '1') return;
  th.dataset.resizeBound = '1';
  if (th.querySelector('input[type="checkbox"]') && ths.indexOf(th) === 0) return;
  if (getComputedStyle(th).position === 'static') th.style.position = 'relative';
  const handle = document.createElement('span');
  handle.className = 'col-resize-handle';
  handle.title = 'Drag to resize column';
  handle.addEventListener('click', (e) => { e.stopPropagation(); e.preventDefault(); });
  handle.addEventListener('mousedown', (e) => {
    e.stopPropagation();
    e.preventDefault();
    const widths = ths.map((cell) => Math.max(36, Math.round(cell.getBoundingClientRect().width)));
    table.style.tableLayout = 'fixed';
    ths.forEach((cell, idx) => { cell.style.width = `${widths[idx]}px`; cell.style.minWidth = `${widths[idx]}px`; });
    const startX = e.clientX;
    const startW = widths[ths.indexOf(th)];
    handle.classList.add('resizing');
    document.body.style.cursor = 'col-resize';
    const onMove = (mv) => {
      const nextW = Math.max(44, startW + (mv.clientX - startX));
      th.style.width = `${nextW}px`;
      th.style.minWidth = `${nextW}px`;
    };
    const onUp = () => {
      handle.classList.remove('resizing');
      document.body.style.cursor = '';
      document.removeEventListener('mousemove', onMove);
      document.removeEventListener('mouseup', onUp);
      if (!table.id) return;
      try {
        localStorage.setItem(`aideven_col_widths_${table.id}`, JSON.stringify(ths.map((c) => Math.round(c.getBoundingClientRect().width))));
      } catch (_) {}
    };
    document.addEventListener('mousemove', onMove);
    document.addEventListener('mouseup', onUp);
  });
  th.appendChild(handle);
}

function _ensureResizableTablesObserver() {
  if (window._resizableTablesObserver) return;
  window._resizableTablesObserver = true;
  const root = document.querySelector('main') || document.body;
  let timer = null;
  new MutationObserver(() => {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      if (typeof initResizableTables === 'function') initResizableTables();
    }, 150);
  }).observe(root, { childList: true, subtree: true });
}

function initResizableTables() {
  document.querySelectorAll('table').forEach((table) => {
    if (table.closest('#finDocPreviewSheet')) return;
    const ths = Array.from(table.querySelectorAll('thead th'));
    if (!ths.length) return;
    _restoreTableColWidths(table, ths);
    ths.forEach((th) => _attachColResizeHandle(table, th, ths));
  });
  _ensureResizableTablesObserver();
}

function initClickableTableRows() {
  if (window._clickableRowsWired) return;
  window._clickableRowsWired = true;
  document.addEventListener('click', (e) => {
    if (!e.target) return;
    if (e.target.closest('a, button, input, select, textarea, label')) return;
    const tr = e.target.closest('section[id^="ws-"] table tbody tr');
    if (!tr || tr.hasAttribute('onclick')) return;
    if (tr.closest('#storefrontTableTbody')) return;
    const btns = Array.from(tr.querySelectorAll('button')).filter(b => {
      const txt = (b.textContent || '').trim();
      return txt && !/delete|remove|✕|🗑/i.test(txt);
    });
    if (!btns.length) return;
    const preferred = btns.find(b => /view|detail|edit|read|▶/i.test(b.textContent || '')) || btns[0];
    preferred.click();
  });
}

function bootAiDevenApp() {
  if (window._aiDevenBooted) return;
  window._aiDevenBooted = true;
  _safeInit(loadTenantConfig);
  _safeInit(restoreActiveWorkspaceOnLoad);
  _safeInit(_restoreCollapsedSections);
  _safeInit(_initAllDatesOnBoot);
  _safeInit(loadStorefrontProductsFromDb);
  _safeInit(loadMorningBrief);
  _safeInit(loadSkillLibrary);
  if ((localStorage.getItem('aideven_ai_provider') || 'ollama') !== 'ollama') {
    _safeInit(loadNewsTicker);
  }
  _safeInit(loadRubriqueTelemetry);
  _safeInit(refreshOfflineSignal);
  if (!window._offlineSignalTimer) {
    window._offlineSignalTimer = setInterval(() => { if (!document.hidden) refreshOfflineSignal(); }, 60000);
  }
  _safeInit(loadVerifiedTransactionsTable);
  _safeInit(initCollapsibleCards);
  _safeInit(loadLocalOllamaModels);
  _safeInit(initPartnerDockDrag);
  _safeInit(initWorkspaceBackButtons);
  _safeInit(initWorkspaceFormRetention);
  _safeInit(initStorefrontRowClicks);
  _safeInit(initSearchBarAutocomplete);
  _safeInit(initClickableTableRows);
  _safeInit(initResizableTables);
  _safeInit(initPageHelpButtons);
  _safeInit(syncAddonSidebarVisibility);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', bootAiDevenApp);
} else {
  bootAiDevenApp();
}

function initStorefrontRowClicks() {
  const tbody = document.getElementById('storefrontTableTbody');
  if (!tbody || tbody.dataset.clickWired === '1') return;
  tbody.dataset.clickWired = '1';
  const rowIds = [
    'ennrevennsourir',
    'travellounge',
    'whatsapp_flight_enquiry_booking',
    'med360',
    'hypercubes_album_vol1',
    'hypercubes_album_vol2',
    'lose_weight_or_stay_fat',
    'human_operating_manual',
    'nine_swallow_nutrition_guide',
    'swallow_recipe_vault',
    'baking_cup_cheat_sheet',
  ];
  tbody.querySelectorAll('tr.sf-row').forEach((tr, idx) => {
    const pid = tr.dataset.productId || rowIds[idx] || '';
    if (!pid) return;
    tr.dataset.productId = pid;
    tr.style.cursor = 'pointer';
    tr.title = 'Click row to open Client 360 Detail';
  });
  tbody.addEventListener('click', (e) => {
    if (e.target && e.target.closest('a, button, input, select')) return;
    const tr = e.target ? e.target.closest('tr.sf-row') : null;
    if (tr && tr.dataset.productId) {
      openProductClientDetail(null, tr.dataset.productId);
    }
  });
}

function initWorkspaceBackButtons() {
  document.querySelectorAll('section[id^="ws-"]').forEach(sec => {
    if (sec.id === 'ws-executive-briefing') return;
    if (sec.id === 'ws-product-client-detail') {
      const existingBack = sec.querySelector('button[onclick*="ws-executive-briefing"]');
      if (existingBack) existingBack.setAttribute('onclick', 'goBackWorkspace()');
      return;
    }
    const existingBack = Array.from(sec.querySelectorAll('button, a')).find(
      el => (el.textContent || '').includes('← Back')
    );
    if (existingBack) return;

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn-primary';
    btn.style.cssText = 'background:rgba(255,255,255,0.08); color:var(--text); border:1px solid var(--border); font-weight:bold; font-size:0.82rem; padding:8px 16px;';
    btn.textContent = '← Back to Overview';
    btn.setAttribute('onclick', 'goBackWorkspace()');

    const header = sec.querySelector('.hero, .ws-header');
    if (header) {
      let actions = Array.from(header.children).find(
        el => el !== header.firstElementChild && (el.style.display === 'flex' || el.className.includes('actions'))
      );
      if (!actions) {
        actions = document.createElement('div');
        actions.style.cssText = 'display:flex; gap:10px; align-items:center; flex-wrap:wrap;';
        header.appendChild(actions);
      }
      actions.appendChild(btn);
    } else {
      const bar = document.createElement('div');
      bar.className = 'ws-universal-back-bar';
      bar.style.cssText = 'display:flex; align-items:center; justify-content:flex-end; margin-bottom:10px;';
      bar.appendChild(btn);
      sec.insertBefore(bar, sec.firstChild);
    }
  });
}

function initWorkspaceFormRetention() {
  document.querySelectorAll('section[id^="ws-"]').forEach(sec => {
    const wsId = sec.id;
    const fields = sec.querySelectorAll('input, select, textarea');
    fields.forEach((el, idx) => {
      const type = (el.type || '').toLowerCase();
      if (type === 'password' || type === 'file' || type === 'submit' || type === 'button') return;
      const hint = `${el.id || ''} ${el.placeholder || ''}`.toLowerCase();
      if (type === 'search' || hint.includes('search') || hint.includes('filter')) return;
      const key = `aideven_field_${wsId}_${el.id || idx}`;
      try {
        const raw = localStorage.getItem(key);
        if (raw !== null) {
          const parsed = JSON.parse(raw);
          if (type === 'checkbox' || type === 'radio') {
            el.checked = Boolean(parsed.checked);
          } else if (typeof parsed.value === 'string') {
            el.value = parsed.value;
            if (el.id === 'clientDirRowsPerPageSelect') {
              const v = parseInt(parsed.value, 10);
              if (!isNaN(v) && v > 0) clientDirRowsPerPage = v;
            }
          }
        }
      } catch (_) {}

      const persist = () => {
        try {
          const payload = (type === 'checkbox' || type === 'radio')
            ? { checked: Boolean(el.checked) }
            : { value: String(el.value ?? '') };
          localStorage.setItem(key, JSON.stringify(payload));
        } catch (_) {}
      };
      el.addEventListener('input', persist);
      el.addEventListener('change', persist);
    });
  });
}

async function loadAiModeSelector() {
  const sel = document.getElementById('partnerProviderSelect');
  if (!sel) return;
  try {
    const saved = localStorage.getItem('aideven_ai_provider') || '';
    const r = await fetch('/api/system/ai-mode');
    if (!r.ok) return;
    const d = await r.json();
    const target = saved || d.active_provider || 'ollama';
    sel.value = target;
    if (saved && saved !== d.active_provider) {
      await selectAiModeProvider(saved, true);
    }
  } catch (_) {}
}

async function selectAiModeProvider(provider, silent = false) {
  const chosen = (provider || 'ollama').trim().toLowerCase();
  const localOnly = chosen === 'ollama';
  try { localStorage.setItem('aideven_ai_provider', chosen); } catch (_) {}
  try {
    const r = await fetch('/api/system/ai-mode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ local_only: localOnly, active_provider: chosen }),
    });
    const d = await r.json();
    if (!silent && d.ok && typeof showToast === 'function') {
      showToast(d.local_only ? 'AI Mode: Local Only (Ollama)' : `AI Mode: Cloud (${d.active_provider})`, 'info');
    }
  } catch (_) {}
}

