function _restorePartnerDockPos(dock) {
  try {
    const saved = JSON.parse(localStorage.getItem('partnerDockPos') || 'null');
    if (saved && typeof saved.left === 'number' && typeof saved.top === 'number' && saved.top >= 110) {
      dock.classList.add('free-pos');
      dock.style.left = Math.max(8, Math.min(window.innerWidth - 120, saved.left)) + 'px';
      dock.style.top = Math.max(8, Math.min(window.innerHeight - 60, saved.top)) + 'px';
    } else if (saved && saved.top < 110) {
      localStorage.removeItem('partnerDockPos');
    }
  } catch (_) {}
}

function _bindPartnerDockMove(dock, handle) {
  handle.addEventListener('dblclick', () => {
    dock.classList.remove('free-pos');
    dock.style.left = '';
    dock.style.top = '';
    localStorage.removeItem('partnerDockPos');
  });

  let dragging = false;
  let offsetX = 0;
  let offsetY = 0;
  const startDrag = (e) => {
    if (e.target !== handle && e.target.closest('input, select, button, textarea, a')) return;
    const rect = dock.getBoundingClientRect();
    dock.classList.add('free-pos');
    dock.style.left = rect.left + 'px';
    dock.style.top = rect.top + 'px';
    offsetX = e.clientX - rect.left;
    offsetY = e.clientY - rect.top;
    dragging = true;
    handle.style.cursor = 'grabbing';
    e.preventDefault();
  };
  handle.addEventListener('pointerdown', startDrag);
  dock.addEventListener('pointerdown', startDrag);
  window.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const maxL = Math.max(8, window.innerWidth - dock.offsetWidth - 8);
    const maxT = Math.max(8, window.innerHeight - dock.offsetHeight - 8);
    dock.style.left = Math.max(8, Math.min(maxL, e.clientX - offsetX)) + 'px';
    dock.style.top = Math.max(8, Math.min(maxT, e.clientY - offsetY)) + 'px';
  });
  window.addEventListener('pointerup', () => {
    if (!dragging) return;
    dragging = false;
    handle.style.cursor = 'grab';
    try {
      localStorage.setItem('partnerDockPos', JSON.stringify({
        left: parseFloat(dock.style.left) || 0,
        top: parseFloat(dock.style.top) || 0,
      }));
    } catch (_) {}
  });
}

function _bindPartnerDockResize(dock) {
  const resizeHandle = document.getElementById('dockResizeHandle');
  if (!resizeHandle) return;
  let resizing = false;
  let startX = 0;
  let startW = 0;
  resizeHandle.addEventListener('pointerdown', (e) => {
    const rect = dock.getBoundingClientRect();
    dock.classList.add('free-pos');
    dock.style.left = rect.left + 'px';
    dock.style.top = rect.top + 'px';
    dock.style.maxWidth = 'none';
    resizing = true;
    startX = e.clientX;
    startW = rect.width;
    dock.classList.remove('compact', 'expanded');
    e.stopPropagation();
    e.preventDefault();
  });
  window.addEventListener('pointermove', (e) => {
    if (!resizing) return;
    const maxW = Math.max(360, window.innerWidth - (parseFloat(dock.style.left) || 12) - 12);
    dock.style.width = Math.max(360, Math.min(maxW, startW + (e.clientX - startX))) + 'px';
  });
  window.addEventListener('pointerup', () => { resizing = false; });
}

function initPartnerDockDrag() {
  const dock = document.getElementById('partnerDock');
  const handle = document.getElementById('dockDragHandle');
  if (!dock || !handle) return;
  _restorePartnerDockPos(dock);
  _bindPartnerDockMove(dock, handle);
  _bindPartnerDockResize(dock);
}

function applyAddonVisibility(addonsList) {
  const list = Array.isArray(addonsList) ? addonsList : [];
  const disabledWorkspaces = new Set();
  list.forEach(a => {
    const on = Boolean(a.enabled);
    document.querySelectorAll(`[data-addon="${a.id}"]`).forEach(el => {
      el.style.display = on ? '' : 'none';
    });
    if (!on) {
      (a.workspaces || (a.workspace_id ? [a.workspace_id] : [])).forEach(w => disabledWorkspaces.add(w));
    }
  });
  if (window._activeWorkspaceId && disabledWorkspaces.has(window._activeWorkspaceId) && typeof showWorkspace === 'function') {
    showWorkspace('ws-executive-briefing');
  }
}

async function syncAddonSidebarVisibility() {
  try {
    const d = await apiGetCached('/api/addons/list', 15000);
    if (d && Array.isArray(d.addons)) applyAddonVisibility(d.addons);
  } catch (_) {}
}

async function loadAddonsHubPanel(force = false) {
  const grid = document.getElementById('addonsHubGrid');
  const cnt = document.getElementById('addonsHubCount');
  if (!grid) return;
  if (force && typeof invalidateApiCache === 'function') invalidateApiCache('/api/addons/list');
  try {
    const d = await apiGetCached('/api/addons/list', 15000);
    const list = (d && Array.isArray(d.addons)) ? d.addons : [];
    applyAddonVisibility(list);
    if (cnt) cnt.textContent = String(list.length);
    if (!list.length) {
      grid.innerHTML = '<div style="color:var(--muted);">No addons installed yet.</div>';
      return;
    }
    grid.innerHTML = list.map(a => {
      const on = Boolean(a.enabled);
      return `
        <div class="card" style="padding:12px; border:1px solid ${on ? 'var(--emerald)' : 'var(--border)'};">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
            <strong>${escHtml(a.icon || '🧩')} ${escHtml(a.name)} <span class="mono" style="font-size:0.7rem; color:var(--muted);">v${escHtml(a.version)}</span></strong>
            <button type="button" class="chip" style="background:${on ? 'var(--emerald-soft)' : 'rgba(255,255,255,0.08)'}; color:${on ? 'var(--emerald)' : 'var(--muted)'}; font-weight:700;" onclick="toggleAddonState('${escHtml(a.id)}', ${!on})">${on ? '● Enabled' : '○ Disabled'}</button>
          </div>
          <div style="font-size:0.78rem; color:var(--muted); margin-top:6px;">${escHtml(a.description || a.category)}</div>
        </div>`;
    }).join('');
  } catch (e) {
    grid.innerHTML = `<div style="color:#ff6b6b;">Error loading addons: ${escHtml(e.message)}</div>`;
  }
}

async function toggleAddonState(addonId, enabled) {
  try {
    const r = await fetch(`/api/addons/${encodeURIComponent(addonId)}/toggle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: Boolean(enabled) }),
    });
    const d = await r.json();
    if (!d.ok) throw new Error(d.error || 'Toggle failed');
    if (typeof showToast === 'function') showToast(`🧩 Addon ${addonId} ${d.enabled ? 'activated' : 'deactivated'}`, 'success');
    await loadAddonsHubPanel(true);
    await loadAddonsHubPage(true);
  } catch (e) {
    if (typeof showToast === 'function') showToast(`❌ ${e.message}`, 'error');
  }
}

async function loadAddonsHubPage(force = false) {
  if (force && typeof invalidateApiCache === 'function') invalidateApiCache('/api/addons/list');
  try {
    const d = await apiGetCached('/api/addons/list', 15000);
    const list = (d && Array.isArray(d.addons)) ? d.addons : [];
    window._addonsPageList = list;
    applyAddonVisibility(list);
    const sel = document.getElementById('addonsCategoryFilter');
    if (sel) {
      const prev = sel.value;
      const cats = Array.from(new Set(list.map(a => a.category || 'General'))).sort();
      sel.innerHTML = '<option value="">All Categories</option>' + cats.map(c => `<option value="${escHtml(c)}">${escHtml(c)}</option>`).join('');
      if (prev) sel.value = prev;
    }
    renderAddonsPageTable();
  } catch (e) {
    const tb = document.getElementById('addonsPageTbody');
    if (tb) tb.innerHTML = `<tr><td colspan="7" style="padding:14px; color:#ff6b6b;">Error loading addons: ${escHtml(e.message)}</td></tr>`;
  }
}

function renderAddonsPageTable() {
  const tb = document.getElementById('addonsPageTbody');
  if (!tb) return;
  const list = Array.isArray(window._addonsPageList) ? window._addonsPageList : [];
  const q = (document.getElementById('addonsPageSearch')?.value || '').trim().toLowerCase();
  const cat = (document.getElementById('addonsCategoryFilter')?.value || '').trim();
  const filtered = list.filter(a => {
    const hay = `${a.id} ${a.name} ${a.description || ''} ${a.category || ''}`.toLowerCase();
    return (!q || hay.includes(q)) && (!cat || (a.category || 'General') === cat);
  });
  const cnt = document.getElementById('addonsPageCount');
  if (cnt) cnt.textContent = `${filtered.length} Addon${filtered.length === 1 ? '' : 's'}`;
  if (!filtered.length) {
    tb.innerHTML = '<tr><td colspan="7" style="padding:14px; text-align:center; color:var(--muted);">No matching addons.</td></tr>';
    return;
  }
  tb.innerHTML = filtered.map((a, idx) => {
    const on = Boolean(a.enabled);
    const wsList = (a.workspaces || (a.workspace_id ? [a.workspace_id] : [])).join(', ') || 'API Only';
    const openBtn = on && a.workspace_id
      ? `<button type="button" class="chip" data-ws="${escHtml(a.workspace_id)}" onclick="showWorkspace(this.dataset.ws)">Open</button>`
      : '';
    return `
      <tr style="border-bottom:1px solid var(--border);">
        <td style="padding:10px 6px;" class="mono">${idx + 1}</td>
        <td style="padding:10px 8px;"><strong>${escHtml(a.icon || '🧩')} ${escHtml(a.name)}</strong><div style="font-size:0.76rem; color:var(--muted); margin-top:2px;">${escHtml(a.description || '')}</div></td>
        <td style="padding:10px 8px;">${escHtml(a.category || 'General')}</td>
        <td style="padding:10px 8px;" class="mono">${escHtml(wsList)}</td>
        <td style="padding:10px 8px;" class="mono">v${escHtml(a.version)}</td>
        <td style="padding:10px 8px;"><span class="badge" style="background:${on ? 'var(--emerald-soft)' : 'rgba(255,255,255,0.08)'}; color:${on ? 'var(--emerald)' : 'var(--muted)'};">${on ? 'ACTIVE' : 'DEACTIVATED'}</span></td>
        <td style="padding:10px 8px; white-space:nowrap;">
          <button type="button" class="chip" style="background:${on ? 'rgba(255,107,107,0.14)' : 'var(--emerald-soft)'}; color:${on ? '#ff6b6b' : 'var(--emerald)'}; font-weight:700;" onclick="toggleAddonState('${escHtml(a.id)}', ${!on})">${on ? 'Deactivate' : 'Activate'}</button>
          ${openBtn}
        </td>
      </tr>`;
  }).join('');
}

function scrollBackToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' });
  const mw = document.getElementById('mainWrapper');
  if (mw && mw.scrollTop > 0) mw.scrollTo({ top: 0, behavior: 'smooth' });
  const mainEl = document.querySelector('main');
  if (mainEl && mainEl.scrollTop > 0) mainEl.scrollTo({ top: 0, behavior: 'smooth' });
}

function updateBackToTopVisibility() {
  const btn = document.getElementById('backToTopBtn');
  if (!btn) return;
  const mw = document.getElementById('mainWrapper');
  const mainEl = document.querySelector('main');
  const y = Math.max(
    window.scrollY || 0,
    document.documentElement.scrollTop || 0,
    mw ? mw.scrollTop : 0,
    mainEl ? mainEl.scrollTop : 0
  );
  btn.classList.toggle('visible', y > 260);
}

(function bindBackToTopScroll() {
  window.addEventListener('scroll', updateBackToTopVisibility, { passive: true });
  const mw = document.getElementById('mainWrapper');
  if (mw) mw.addEventListener('scroll', updateBackToTopVisibility, { passive: true });
  const mainEl = document.querySelector('main');
  if (mainEl) mainEl.addEventListener('scroll', updateBackToTopVisibility, { passive: true });
})();

