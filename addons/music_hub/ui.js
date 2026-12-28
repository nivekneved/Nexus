let _cdBabyReleases = [];
let _cdBabySort = { col: 'release_date', dir: 'desc' };

async function loadMusicCatalogWorkspace(force = false) {
  const tbody = document.getElementById('cdBabyReleasesBody');
  if (!tbody) return;
  if (force && typeof invalidateApiCache === 'function') invalidateApiCache('/api/addons/music_hub/catalog');
  try {
    const d = await apiGetCached('/api/addons/music_hub/catalog', 15000);
    if (!d.ok) throw new Error('Failed to load music catalog');
    _cdBabyReleases = (d.releases || []).map((r, i) => ({ idx: i + 1, ...r }));
    const tEl = document.getElementById('musicKpiTotal');
    const sEl = document.getElementById('musicKpiSplit');
    const bEl = document.getElementById('musicKpiBalance');
    const eEl = document.getElementById('musicKpiEarnings');
    if (tEl) tEl.textContent = String(d.count || _cdBabyReleases.length);
    if (sEl) sEl.textContent = `${d.delivered_count || 0} / ${d.in_review_count || 0} / ${d.draft_count || 0}`;
    if (bEl && d.royalties) bEl.textContent = `$${Number(d.royalties.balance_usd || 0).toFixed(2)} / $${Number(d.royalties.pay_point_usd || 11).toFixed(0)}`;
    if (eEl && d.royalties) eEl.textContent = `$${Number(d.royalties.total_earnings_usd || 0).toFixed(2)} USD`;
    renderCdBabyReleasesTable();
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9" style="padding:14px; color:#ff6b6b;">Error loading music catalog: ${escHtml(e.message)}</td></tr>`;
  }
}

function sortCdBabyTable(col) {
  if (_cdBabySort.col === col) {
    _cdBabySort.dir = _cdBabySort.dir === 'asc' ? 'desc' : 'asc';
  } else {
    _cdBabySort = { col, dir: 'asc' };
  }
  renderCdBabyReleasesTable();
}

function renderCdBabyReleasesTable() {
  const tbody = document.getElementById('cdBabyReleasesBody');
  const countEl = document.getElementById('cdBabyCountBadge');
  if (!tbody) return;
  const q = (document.getElementById('cdBabySearchInput')?.value || '').trim().toLowerCase();
  const st = (document.getElementById('cdBabyStatusFilter')?.value || 'ALL');
  let rows = _cdBabyReleases.filter((r) => {
    if (st !== 'ALL' && r.status !== st) return false;
    if (q && !`${r.title || ''} ${r.artist || ''} ${r.upc || ''}`.toLowerCase().includes(q)) return false;
    return true;
  });
  const { col, dir } = _cdBabySort;
  rows.sort((a, b) => {
    if (col === 'idx' || col === 'price_mur') return dir === 'asc' ? Number(a[col] || 0) - Number(b[col] || 0) : Number(b[col] || 0) - Number(a[col] || 0);
    const av = String(a[col] || '').toLowerCase();
    const bv = String(b[col] || '').toLowerCase();
    return av < bv ? (dir === 'asc' ? -1 : 1) : av > bv ? (dir === 'asc' ? 1 : -1) : 0;
  });
  if (countEl) countEl.textContent = `${rows.length} / ${_cdBabyReleases.length} Releases`;
  const badgeColor = (status) => status === 'Delivered' ? 'var(--emerald)' : status === 'In Review' ? 'var(--gold)' : 'var(--muted)';
  tbody.innerHTML = rows.map((r, i) => {
    const liveOk = String(r.live_status || '').toLowerCase() === 'online';
    const priceTxt = `Rs ${Number(r.price_mur || 0).toLocaleString()} · ${Number(r.sales_count || 0)} sold`;
    return `
      <tr style="border-bottom:1px solid var(--border);">
        <td style="padding:10px 8px;"><input type="checkbox" class="cdbaby-row-check" /></td>
        <td style="padding:10px 8px; color:var(--muted);" class="mono">${i + 1}</td>
        <td style="padding:10px 8px; font-weight:700; color:var(--text);">${escHtml(r.title)}${r.upc ? ` <span style="font-size:0.72rem; color:var(--muted);" class="mono">(UPC ${escHtml(r.upc)})</span>` : ''}</td>
        <td style="padding:10px 8px; color:var(--text);">${escHtml(r.artist)}</td>
        <td style="padding:10px 8px; color:var(--muted);">${escHtml(r.format)}</td>
        <td style="padding:10px 8px; color:var(--muted);" class="mono">${escHtml(r.release_date)}</td>
        <td style="padding:10px 8px;"><span class="badge" style="color:${badgeColor(r.status)};">${escHtml(r.status)}</span> <span class="mono" style="font-size:0.72rem; color:${liveOk ? 'var(--emerald)' : 'var(--muted)'};">${escHtml(r.live_status || 'Unchecked')}</span></td>
        <td style="padding:10px 8px; text-align:right;" class="mono num-col">${escHtml(priceTxt)}</td>
        <td style="padding:10px 8px; text-align:right;">
          <div style="display:flex; gap:4px; justify-content:flex-end; flex-wrap:nowrap;">
            <button type="button" class="chip" style="background:#38bdf8; color:#090a0f; font-weight:700; font-size:0.7rem;" onclick="checkSingleMusicLive('${escHtml(r.id)}')">🔍 Live</button>
            <button type="button" class="chip" style="font-size:0.7rem;" onclick="editMusicReleaseRow('${escHtml(r.id)}')">✏️ Edit</button>
            <button type="button" class="chip" style="color:#ff6b6b; font-size:0.7rem;" onclick="deleteMusicReleaseRow('${escHtml(r.id)}')">🗑️</button>
            ${r.url ? `<a href="${safeUrl(r.url)}" target="_blank" rel="noopener" class="chip" style="background:var(--accent-soft); color:var(--accent); text-decoration:none; font-weight:bold; font-size:0.7rem;">🔗 Open ↗</a>` : ''}
          </div>
        </td>
      </tr>`;
  }).join('');
}

function toggleMusicAddForm(force) {
  const card = document.getElementById('musicAddCard');
  if (!card) return;
  const show = typeof force === 'boolean' ? force : card.style.display === 'none';
  if (!show) {
    const idEl = document.getElementById('musicEditId'); if (idEl) idEl.value = '';
    const tEl = document.getElementById('musicFormTitle'); if (tEl) tEl.textContent = '➕ Add / Edit Music Release';
  }
  card.style.display = show ? 'block' : 'none';
}

function editMusicReleaseRow(releaseId) {
  const r = _cdBabyReleases.find(x => x.id === releaseId);
  if (!r) return;
  const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.value = v || ''; };
  setVal('musicEditId', r.id);
  setVal('musicNewTitle', r.title);
  setVal('musicNewArtist', r.artist);
  setVal('musicNewFormat', r.format);
  setVal('musicNewDate', r.release_date);
  setVal('musicNewStatus', r.status);
  setVal('musicNewUpc', r.upc);
  setVal('musicNewUrl', r.url);
  setVal('musicNewPriceMur', String(r.price_mur || 1150));
  const tEl = document.getElementById('musicFormTitle'); if (tEl) tEl.textContent = `✏️ Edit Release: ${r.title}`;
  toggleMusicAddForm(true);
}

async function saveMusicReleaseForm() {
  const getVal = (id) => (document.getElementById(id)?.value || '').trim();
  const title = getVal('musicNewTitle');
  if (!title) { alert('Release Title is required.'); return; }
  const r = await fetch('/api/addons/music_hub/save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      id: getVal('musicEditId'),
      title,
      artist: getVal('musicNewArtist') || 'The Hypercubes',
      format: getVal('musicNewFormat') || 'Album',
      release_date: getVal('musicNewDate'),
      status: getVal('musicNewStatus') || 'Draft',
      upc: getVal('musicNewUpc'),
      url: getVal('musicNewUrl'),
      price_mur: Number(getVal('musicNewPriceMur') || 1150),
    }),
  });
  const d = await r.json();
  if (d.ok) {
    if (typeof showToast === 'function') showToast(`🎵 Saved ${d.title}`, 'success');
    toggleMusicAddForm(false);
    await loadMusicCatalogWorkspace(true);
  }
}

async function deleteMusicReleaseRow(releaseId) {
  if (!confirm(`Delete release '${releaseId}' from music catalog?`)) return;
  const r = await fetch(`/api/addons/music_hub/${encodeURIComponent(releaseId)}`, { method: 'DELETE' });
  const d = await r.json();
  if (d.ok) {
    if (typeof showToast === 'function') showToast(`🗑️ Deleted ${releaseId}`, 'info');
    await loadMusicCatalogWorkspace(true);
  }
}

async function checkSingleMusicLive(releaseId) {
  return _runMusicLiveCheck(releaseId);
}

async function checkAllMusicLive() {
  return _runMusicLiveCheck('');
}

async function _runMusicLiveCheck(releaseId) {
  const banner = document.getElementById('musicLiveBanner');
  if (banner) {
    banner.style.display = 'block';
    banner.textContent = releaseId ? `🔍 Checking live link for ${releaseId}...` : '🔍 Checking all music release links...';
  }
  try {
    const r = await fetch('/api/addons/music_hub/check-live', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ release_id: releaseId || '' }),
    });
    const d = await r.json();
    if (banner && d.ok) {
      const lines = (d.results || []).map(x => `${x.live ? '🟢' : '🚨'} ${x.title}: HTTP ${x.http_status} (${x.latency_ms}ms) · ${x.note}`).join('\n');
      banner.innerHTML = `<pre class="mono" style="margin:0; white-space:pre-wrap;">Checked ${d.checked} release(s): ${d.live_count}/${d.checked} live\n${escHtml(lines)}</pre>`;
    }
    await loadMusicCatalogWorkspace(true);
  } catch (e) {
    if (banner) banner.textContent = `❌ Live check error: ${e.message}`;
  }
}
