// Contacts Archive (#ws-safe-contacts) — server-paginated DataTable + category filters + CRUD.
const _scState = {
  offset: 0, limit: 100, total: 0, sortBy: 'id', sortDir: 'desc',
  group: '', selected: new Set(), loadedFacets: false,
};

function _scEsc(v) {
  return typeof escHtml === 'function'
    ? escHtml(v || '')
    : String(v || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

function initSafeContactsView() {
  scRestoreFilters();
  if (!_scState.loadedFacets) loadSafeContactsFacets();
  scApplyFilters(_scState.offset);
  if (typeof initResizableTables === 'function') setTimeout(initResizableTables, 80);
}

function openSafeContactsPage(btn) {
  showWorkspace('ws-safe-contacts', btn);
}

function scSaveFilters() {
  try {
    localStorage.setItem('scFiltersV1', JSON.stringify({
      q: document.getElementById('scSearchInput')?.value || '',
      group: _scState.group,
      source: document.getElementById('scFilterSource')?.value || '',
      mx: document.getElementById('scFilterMx')?.value || '',
      phone: document.getElementById('scFilterPhone')?.value || '',
      name: document.getElementById('scFilterName')?.value || '',
      email: document.getElementById('scFilterEmail')?.value || '',
      limit: document.getElementById('scPageSize')?.value || '100',
    }));
  } catch (_) {}
}

function scRestoreFilters() {
  try {
    const raw = localStorage.getItem('scFiltersV1');
    if (!raw) return;
    const f = JSON.parse(raw);
    const set = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined) el.value = v; };
    set('scSearchInput', f.q); set('scFilterSource', f.source); set('scFilterMx', f.mx);
    set('scFilterPhone', f.phone); set('scFilterName', f.name); set('scFilterEmail', f.email);
    set('scPageSize', f.limit || '100');
    _scState.group = f.group || '';
  } catch (_) {}
}

async function loadSafeContactsFacets() {
  try {
    const r = await fetch('/api/safe-contacts/facets');
    const d = await r.json();
    if (!d.ok) return;
    _scState.loadedFacets = true;
    const fmt = n => Number(n || 0).toLocaleString();
    document.getElementById('scKpiTotal').textContent = fmt(d.total);
    document.getElementById('scKpiEmail').textContent = fmt(d.with_email);
    document.getElementById('scKpiPhone').textContent = fmt(d.with_phone);
    document.getElementById('scKpiName').textContent = fmt(d.with_name);

    const chips = document.getElementById('scGroupChips');
    if (chips) {
      const allBtn = `<button type="button" class="chip" style="cursor:pointer;${!_scState.group ? ' background:var(--accent-soft); color:var(--accent); font-weight:700;' : ''}" onclick="scSelectGroup('')">All (${fmt(d.total)})</button>`;
      chips.innerHTML = allBtn + (d.groups || []).map(g =>
        `<button type="button" class="chip" style="cursor:pointer;${_scState.group === g.value ? ' background:var(--accent-soft); color:var(--accent); font-weight:700;' : ''}" onclick="scSelectGroup('${_scEsc(g.value)}')">${_scEsc(g.value)} (${fmt(g.count)})</button>`
      ).join('');
    }

    const srcSel = document.getElementById('scFilterSource');
    if (srcSel) {
      const cur = srcSel.value;
      srcSel.innerHTML = '<option value="">All Sources</option>' + (d.sources || []).map(s => `<option value="${_scEsc(s.value)}">${_scEsc(s.value)} (${fmt(s.count)})</option>`).join('');
      srcSel.value = cur;
    }

    const mxSel = document.getElementById('scFilterMx');
    if (mxSel) {
      const cur = mxSel.value;
      mxSel.innerHTML = '<option value="">All MX</option>' + (d.mx_statuses || []).map(m => `<option value="${_scEsc(m.value)}">${_scEsc(m.value)} (${fmt(m.count)})</option>`).join('');
      mxSel.value = cur;
    }

    const dl = document.getElementById('scSearchList');
    if (dl) dl.innerHTML = (d.top_domains || []).map(dom => `<option value="${_scEsc(dom)}"></option>`).join('');
  } catch (_) {}
}

function scSelectGroup(group) {
  _scState.group = group || '';
  loadSafeContactsFacets();
  scApplyFilters(0);
}

function scResetFilters() {
  ['scSearchInput', 'scFilterSource', 'scFilterMx', 'scFilterPhone', 'scFilterName', 'scFilterEmail'].forEach(id => {
    const el = document.getElementById(id); if (el) el.value = '';
  });
  _scState.group = '';
  scSaveFilters();
  loadSafeContactsFacets();
  scApplyFilters(0);
}

function scSortBy(col) {
  if (_scState.sortBy === col) _scState.sortDir = _scState.sortDir === 'asc' ? 'desc' : 'asc';
  else { _scState.sortBy = col; _scState.sortDir = 'asc'; }
  scApplyFilters(0);
}

function scChangePage(delta) {
  const next = _scState.offset + delta * _scState.limit;
  if (next < 0 || next >= _scState.total) return;
  scApplyFilters(next);
}

async function scApplyFilters(offset = 0) {
  _scState.offset = Math.max(0, offset);
  _scState.limit = Number(document.getElementById('scPageSize')?.value || 100);
  _scState.selected.clear();
  const selAll = document.getElementById('scSelectAll'); if (selAll) selAll.checked = false;
  scUpdateBulkBtn();
  scSaveFilters();

  const qs = new URLSearchParams({
    q: (document.getElementById('scSearchInput')?.value || '').trim(),
    contact_group: _scState.group,
    source: document.getElementById('scFilterSource')?.value || '',
    mx_status: document.getElementById('scFilterMx')?.value || '',
    has_phone: document.getElementById('scFilterPhone')?.value || '',
    has_name: document.getElementById('scFilterName')?.value || '',
    has_email: document.getElementById('scFilterEmail')?.value || '',
    sort_by: _scState.sortBy,
    sort_dir: _scState.sortDir,
    limit: String(_scState.limit),
    offset: String(_scState.offset),
  });

  const tbody = document.getElementById('scTableBody');
  if (tbody) tbody.innerHTML = '<tr><td colspan="10" style="padding:18px; color:var(--muted);">Loading contacts...</td></tr>';
  try {
    const r = await fetch(`/api/safe-contacts/list?${qs.toString()}`);
    if (!r.ok) {
      const msg = r.status === 404 ? 'API route not loaded yet — restart the aiDeven server (stale process on port 8000).' : `HTTP ${r.status}`;
      if (tbody) tbody.innerHTML = `<tr><td colspan="10" style="padding:18px; color:var(--rose);">${_scEsc(msg)}</td></tr>`;
      return;
    }
    const d = await r.json();
    const rows = d.contacts || [];
    _scState.total = Number(d.total || 0);
    const start = _scState.total ? _scState.offset + 1 : 0;
    const end = Math.min(_scState.offset + rows.length, _scState.total);
    document.getElementById('scEntryCounter').textContent = `Showing ${start.toLocaleString()}–${end.toLocaleString()} of ${_scState.total.toLocaleString()}`;
    const page = Math.floor(_scState.offset / _scState.limit) + 1;
    const pages = Math.max(1, Math.ceil(_scState.total / _scState.limit));
    document.getElementById('scPageInfo').textContent = `Page ${page} / ${pages}`;
    document.getElementById('scPrevBtn').disabled = _scState.offset <= 0;
    document.getElementById('scNextBtn').disabled = _scState.offset + _scState.limit >= _scState.total;

    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="10" style="padding:18px; color:var(--muted);">No matching contacts found.</td></tr>';
      return;
    }
    tbody.innerHTML = rows.map((c, idx) => `
      <tr style="border-bottom:1px solid var(--border); cursor:pointer;" onclick="openSafeContactEditor(${Number(c.id)})">
        <td style="padding:7px;" onclick="event.stopPropagation()"><input type="checkbox" class="sc-row-cb" data-id="${Number(c.id)}" onchange="scToggleRow(${Number(c.id)}, this.checked)" /></td>
        <td style="padding:7px; color:var(--muted);" class="mono">${_scState.offset + idx + 1}</td>
        <td style="padding:7px;">${_scEsc(c.first_name || '—')}</td>
        <td style="padding:7px;">${_scEsc(c.last_name || '—')}</td>
        <td style="padding:7px;" class="mono">${_scEsc(c.email || '—')}</td>
        <td style="padding:7px;" class="mono">${_scEsc(c.phone || '—')}</td>
        <td style="padding:7px;"><span class="chip" style="font-size:0.68rem;">${_scEsc(c.contact_group || '')}</span></td>
        <td style="padding:7px; font-size:0.74rem; color:var(--muted);">${_scEsc(c.source || '')}</td>
        <td style="padding:7px;"><span class="chip" style="font-size:0.68rem;">${_scEsc(c.mx_status || '')}</span></td>
        <td style="padding:7px; white-space:nowrap;" onclick="event.stopPropagation()">
          <button type="button" class="chip" style="cursor:pointer; font-size:0.72rem;" onclick="openSafeContactEditor(${Number(c.id)})">✏️</button>
          <button type="button" class="chip" style="cursor:pointer; font-size:0.72rem; color:var(--rose);" onclick="scDeleteIds([${Number(c.id)}])">🗑️</button>
        </td>
      </tr>`).join('');
  } catch (e) {
    if (tbody) tbody.innerHTML = `<tr><td colspan="10" style="padding:18px; color:var(--rose);">Error: ${_scEsc(e.message)}</td></tr>`;
  }
}

function scToggleRow(id, checked) {
  if (checked) _scState.selected.add(id); else _scState.selected.delete(id);
  scUpdateBulkBtn();
}

function scToggleSelectAll(checked) {
  document.querySelectorAll('.sc-row-cb').forEach(cb => {
    cb.checked = checked;
    const id = Number(cb.dataset.id);
    if (checked) _scState.selected.add(id); else _scState.selected.delete(id);
  });
  scUpdateBulkBtn();
}

function scUpdateBulkBtn() {
  const n = _scState.selected.size;
  const delBtn = document.getElementById('scBulkDelBtn');
  const muBtn = document.getElementById('scBulkMoveMuBtn');
  const intlBtn = document.getElementById('scBulkMoveIntlBtn');
  if (delBtn) { delBtn.style.display = n ? 'inline-flex' : 'none'; delBtn.textContent = `🗑️ Delete (${n})`; }
  if (muBtn) { muBtn.style.display = n ? 'inline-flex' : 'none'; muBtn.textContent = `→ MU B2B (${n})`; }
  if (intlBtn) { intlBtn.style.display = n ? 'inline-flex' : 'none'; intlBtn.textContent = `→ Intl B2B (${n})`; }
}

async function openSafeContactEditor(id) {
  const set = (elId, val) => { const el = document.getElementById(elId); if (el) el.value = val ?? ''; };
  set('sceId', id || 0);
  document.getElementById('scEditorTitle').textContent = id ? `Edit Contact #${id}` : 'Add Contact';
  document.getElementById('sceDeleteBtn').style.display = id ? 'inline-flex' : 'none';
  const mMu = document.getElementById('sceMoveMuBtn');
  const mIntl = document.getElementById('sceMoveIntlBtn');
  if (mMu) mMu.style.display = id ? 'inline-flex' : 'none';
  if (mIntl) mIntl.style.display = id ? 'inline-flex' : 'none';
  if (!id) {
    ['sceFirstName', 'sceLastName', 'sceEmail', 'scePhone', 'sceAltEmails', 'sceAltPhones', 'sceBirthDate', 'sceGender', 'sceLocale'].forEach(k => set(k, ''));
    set('sceGroup', 'personal_email'); set('sceSource', 'manual_ui'); set('sceMx', 'valid');
    showWorkspace('ws-safe-contact-editor');
    return;
  }
  const r = await fetch(`/api/safe-contacts/${Number(id)}`);
  const d = await r.json();
  if (!d.ok || !d.contact) return alert('Contact not found.');
  const c = d.contact;
  set('sceFirstName', c.first_name); set('sceLastName', c.last_name);
  set('sceEmail', c.email); set('scePhone', c.phone);
  set('sceAltEmails', c.alt_emails); set('sceAltPhones', c.alt_phones);
  set('sceGroup', c.contact_group || 'personal_email'); set('sceSource', c.source || 'manual_ui');
  set('sceMx', c.mx_status || 'valid'); set('sceBirthDate', c.birth_date);
  set('sceGender', c.gender); set('sceLocale', c.locale);
  showWorkspace('ws-safe-contact-editor');
}

async function scSaveContact() {
  const id = Number(document.getElementById('sceId').value || 0);
  const payload = {
    id,
    first_name: document.getElementById('sceFirstName').value.trim(),
    last_name: document.getElementById('sceLastName').value.trim(),
    email: document.getElementById('sceEmail').value.trim(),
    phone: document.getElementById('scePhone').value.trim(),
    alt_emails: document.getElementById('sceAltEmails').value.trim(),
    alt_phones: document.getElementById('sceAltPhones').value.trim(),
    contact_group: document.getElementById('sceGroup').value,
    source: document.getElementById('sceSource').value.trim() || 'manual_ui',
    mx_status: document.getElementById('sceMx').value,
    birth_date: document.getElementById('sceBirthDate').value.trim(),
    gender: document.getElementById('sceGender').value.trim(),
    locale: document.getElementById('sceLocale').value.trim(),
  };
  if (!payload.email && !payload.phone) return alert('Email or Phone is required.');
  const r = await fetch(id ? '/api/safe-contacts/update' : '/api/safe-contacts/create', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const d = await r.json();
  if (!r.ok || !d.ok) return alert(d.detail || 'Error saving contact');
  _scState.loadedFacets = false;
  showWorkspace('ws-safe-contacts');
  loadSafeContactsFacets();
  scApplyFilters(_scState.offset);
}

async function scDeleteIds(ids) {
  if (!ids.length || !confirm(`Delete ${ids.length} contact(s) from safe_contacts?`)) return;
  const r = await fetch('/api/safe-contacts/delete', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids }),
  });
  const d = await r.json();
  if (!d.ok) return alert('Delete failed.');
  _scState.loadedFacets = false;
  loadSafeContactsFacets();
  scApplyFilters(_scState.offset);
}

function scBulkDelete() {
  scDeleteIds(Array.from(_scState.selected));
}

async function scDeleteFromEditor() {
  const id = Number(document.getElementById('sceId').value || 0);
  if (!id) return;
  await scDeleteIds([id]);
  showWorkspace('ws-safe-contacts');
}

async function scMoveIds(ids, target) {
  const label = target === 'international_entities' ? 'International B2B' : 'Mauritius B2B (entities)';
  if (!ids.length || !confirm(`Move ${ids.length} contact(s) from Contacts Archive to ${label}?`)) return false;
  const r = await fetch('/api/safe-contacts/move', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids, target }),
  });
  const d = await r.json();
  if (!r.ok || !d.ok) { alert(d.detail || 'Move failed.'); return false; }
  if (typeof showToast === 'function') {
    showToast(`Moved ${d.moved} → ${label} (${d.inserted} new, ${d.merged} merged)`, 'success');
  }
  _scState.loadedFacets = false;
  loadSafeContactsFacets();
  scApplyFilters(_scState.offset);
  return true;
}

function scBulkMove(target) {
  scMoveIds(Array.from(_scState.selected), target);
}

async function scMoveFromEditor(target) {
  const id = Number(document.getElementById('sceId').value || 0);
  if (!id) return;
  if (await scMoveIds([id], target)) showWorkspace('ws-safe-contacts');
}
