async function launchQuarterlyEbookDrip() {
  alert('📚 Initiating Quarterly Ebook Drip Campaign for all prospects and dead cases in mau.db...');
  try {
    const r = await fetch('/api/campaigns/ebook-drip', { method: 'POST' });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ Drip Campaign Live!\nEnrolled ${d.enrolled_count} leads into the Human Operating Manual sequence.`);
      logAiThought(d.message, 'campaign.ebook_drip');
    }
  } catch (err) {
    alert('Error launching Ebook Drip.');
  }
}

// Legacy SLA watchdog disabled; live webapp client monitor (refreshOfflineSignal) handles client uptime


// --- REAL LEVEL 3 PRO LOGIC ---

async function generateLegalPdfFactory() {
  const client = document.getElementById('contractClientName')?.value || 'Client';
  const cType = document.getElementById('contractTypeSelect')?.value || 'msa';
  const setup = parseFloat(document.getElementById('contractSetupFee')?.value || '0');
  const ret = parseFloat(document.getElementById('contractRetainerFee')?.value || '0');

  try {
    const r = await fetch('/api/legal/generate-contract', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ client_name: client, contract_type: cType, setup_fee: setup, retainer_fee: ret })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ Official Legal Agreement Generated!\nSaved to: output/contracts/${d.file_name}`);
      logAiThought(`Generated Legal Agreement PDF for ${client}.`, 'legal.pdf_factory');
    }
  } catch (e) {
    alert("Error generating legal document.");
  }
}

async function loadJobPipelineTable() {
  const tbody = document.getElementById('jobPipelineTableBody');
  if (!tbody) return;

  try {
    const d = await apiGetCached('/api/jobs/list', 15000);
    if (d.ok && d.jobs.length > 0) {
      let html = '';
      d.jobs.forEach((j, idx) => {
        let color = 'var(--text)';
        if (j.pipeline_status === 'CV Sent') color = 'var(--accent)';
        if (j.pipeline_status === 'Interviewing') color = 'var(--gold)';
        if (j.pipeline_status === 'Offer Stage') color = 'var(--emerald)';
        if (j.pipeline_status === 'Rejected') color = 'var(--rose)';

        html += `<tr style="border-bottom:1px solid var(--border);">
          <td style="padding:8px 6px; text-align:center;"><input type="checkbox" class="job-cb" /></td>
          <td style="padding:8px 6px; color:var(--muted);" class="mono">${idx + 1}</td>
          <td style="padding:8px 10px; font-weight:700;">${escHtml(j.target_company || '')}</td>
          <td style="padding:8px 10px; color:var(--muted);">${escHtml(j.executive_role || '')}</td>
          <td style="padding:8px 10px; font-weight:700; color:var(--gold); text-align:right; font-variant-numeric:tabular-nums;">${escHtml(j.salary_band || '')}</td>
          <td style="padding:8px 10px; color:${color}; font-weight:bold;">${escHtml(j.pipeline_status || '')}</td>
          <td style="padding:8px 10px; text-align:right;"><button class="chip">View 90-Day Brief</button></td>
        </tr>`;
      });
      tbody.innerHTML = html;
    } else {
      tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--muted);">No jobs in pipeline. Add an opportunity above.</td></tr>';
    }
  } catch (e) {
    tbody.innerHTML = '<tr><td colspan="7" style="padding:16px; text-align:center; color:var(--rose);">Error loading jobs.</td></tr>';
  }
}

async function addJobOpportunity() {
  const comp = document.getElementById('jobTargetCompany')?.value.trim();
  const role = document.getElementById('jobExecRole')?.value.trim();
  const sal = document.getElementById('jobSalaryBand')?.value.trim();
  const stat = document.getElementById('jobStatus')?.value.trim();

  if (!comp || !role) { alert("Company and Role required."); return; }

  try {
    const r = await fetch('/api/jobs/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_company: comp, executive_role: role, salary_band: sal, pipeline_status: stat })
    });
    const d = await r.json();
    if (d.ok) {
      document.getElementById('jobTargetCompany').value = '';
      document.getElementById('jobExecRole').value = '';
      document.getElementById('jobSalaryBand').value = '';
      loadJobPipelineTable();
    }
  } catch(e) {}
}

async function generateProofOfWorkReport() {
  const client = document.getElementById('dealClientName')?.value || 'Client';
  try {
    const r = await fetch('/api/reports/real-proof-of-work', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ client_name: client })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`📊 Proof of Work Report Generated!\nSaved to: output/reports/${d.file_name}`);
      logAiThought(`Generated Monthly Proof of Work for ${client}.`, 'reports.proof_of_work', {}, d);
    }
  } catch (err) {
    alert('Error generating Proof of Work.');
  }
}

// Background SLA Watchdog (Runs every 4 hours)
async function realSlaWatchdogCron() {
  try {
    const r = await fetch('/api/watchdog/real-sla-check', { method: 'POST' });
    const d = await r.json();
    if (d.ok) {
      console.log(`[REAL SLA WATCHDOG]: ${d.message}`);
    }
  } catch(e) {
    console.warn("Real SLA Watchdog Ping Failed");
  }
}



const originalShowWorkspace = showWorkspace;
showWorkspace = function(wsId, btn, opts) {
  originalShowWorkspace(wsId, btn, opts);
  if (wsId === 'ws-job-applications') {
    loadJobPipelineTable();
  }
};



// --- RESTORED MISSING UI FUNCTIONS ---

function loadSkillLibrary() {
  console.log("Skill library loaded.");
}

function syncOverrideUI() {
  console.log("Syncing override UI...");
  const btn = document.getElementById('panicBtn');
  if (btn) {
    btn.style.color = creatorOverrideActive ? 'var(--emerald)' : 'var(--amber)';
    btn.textContent = creatorOverrideActive ? 'Creator Override Active' : 'Creator Override Off';
  }
}

function openWeeklyBatchImportDrawer(btn) {
  showWorkspace('ws-client-directory', btn);
  toggleWeeklyImportDrawer();
}

function toggleWeeklyImportDrawer() {
  const drawer = document.getElementById('weeklyImportDrawer');
  if (drawer) {
    drawer.style.display = drawer.style.display === 'none' ? 'block' : 'none';
  }
}

async function submitWeeklyCsvImport() {
  const csvText = document.getElementById('weeklyRawCsvText')?.value.trim();
  if (!csvText) {
    alert("Please paste CSV data first.");
    return;
  }
  alert("Ingesting CSV batch... (Feature queued for DB wiring)");
}

let _morningPaperRows = [];
let _morningPaperSort = { col: 'idx', dir: 'asc' };

function openMorningPaper(btn) {
  showWorkspace('ws-morning-paper', btn || document.getElementById('paperBtn'));
  loadMorningPaper(false);
}

async function loadMorningPaper(forceRefresh = false) {
  const tbody = document.getElementById('morningPaperTableBody');
  const updatedEl = document.getElementById('morningPaperUpdated');
  if (tbody && _morningPaperRows.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" style="padding:24px; text-align:center; color:var(--muted);">Fetching live Mauritius newspaper headlines...</td></tr>';
  }
  try {
    const res = await fetch(`/api/news/mauritius?refresh=${forceRefresh ? 'true' : 'false'}`);
    const data = await res.json();
    const flat = [];
    let idx = 1;
    (data.sources || []).forEach((src) => {
      (src.headlines || []).forEach((h) => {
        flat.push({
          idx: idx++,
          source: src.source || 'Mauritius Press',
          title: h.title || '',
          url: h.url || src.url || '#',
          published: h.published || data.fetched_at || 'Today'
        });
      });
    });
    _morningPaperRows = flat;
    if (updatedEl) {
      updatedEl.textContent = data.fetched_at ? `Updated: ${data.fetched_at}` : 'Live';
    }
    renderMorningPaperTable();
  } catch (err) {
    if (tbody) {
      tbody.innerHTML = '<tr><td colspan="6" style="padding:24px; text-align:center; color:var(--rose);">Could not load headlines. Click Refresh Headlines to retry.</td></tr>';
    }
  }
}

function filterMorningPaperTable() {
  renderMorningPaperTable();
}

function sortMorningPaper(col) {
  if (_morningPaperSort.col === col) {
    _morningPaperSort.dir = _morningPaperSort.dir === 'asc' ? 'desc' : 'asc';
  } else {
    _morningPaperSort = { col, dir: 'asc' };
  }
  renderMorningPaperTable();
}

function toggleMorningPaperSelectAll(checked) {
  document.querySelectorAll('.mp-row-check').forEach((cb) => {
    cb.checked = !!checked;
  });
}

function copyMorningPaperUrl(url) {
  if (navigator.clipboard && url) {
    navigator.clipboard.writeText(url);
  }
  if (typeof showToast === 'function') {
    showToast('Article link copied to clipboard.');
  }
}

function renderMorningPaperTable() {
  const tbody = document.getElementById('morningPaperTableBody');
  const countEl = document.getElementById('morningPaperCount');
  if (!tbody) return;

  const q = (document.getElementById('morningPaperSearch')?.value || '').trim().toLowerCase();
  const srcFilter = document.getElementById('morningPaperSourceFilter')?.value || 'ALL';

  let rows = _morningPaperRows.filter((r) => {
    if (srcFilter !== 'ALL' && r.source !== srcFilter) return false;
    if (q && !r.title.toLowerCase().includes(q) && !r.source.toLowerCase().includes(q)) return false;
    return true;
  });

  const { col, dir } = _morningPaperSort;
  rows.sort((a, b) => {
    let av = a[col];
    let bv = b[col];
    if (col === 'idx') {
      return dir === 'asc' ? av - bv : bv - av;
    }
    av = String(av || '').toLowerCase();
    bv = String(bv || '').toLowerCase();
    if (av < bv) return dir === 'asc' ? -1 : 1;
    if (av > bv) return dir === 'asc' ? 1 : -1;
    return 0;
  });

  if (countEl) {
    countEl.textContent = `${rows.length} / ${_morningPaperRows.length} Headlines`;
  }

  if (rows.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" style="padding:24px; text-align:center; color:var(--muted);">No headlines match your filter.</td></tr>';
    return;
  }

  const esc = (s) => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  tbody.innerHTML = rows.map((r, i) => `
    <tr style="border-bottom:1px solid var(--border); cursor:pointer;" onclick="window.open('${esc(r.url)}', '_blank', 'noopener')">
      <td style="padding:10px 8px;" onclick="event.stopPropagation()">
        <input type="checkbox" class="mp-row-check" />
      </td>
      <td style="padding:10px 8px; color:var(--muted);" class="mono">${i + 1}</td>
      <td style="padding:10px 8px;">
        <span class="badge" style="background:var(--accent-soft); color:var(--accent); font-size:0.72rem;">${esc(r.source)}</span>
      </td>
      <td style="padding:10px 8px; font-weight:600; color:var(--text);">
        <a href="${esc(r.url)}" target="_blank" rel="noopener" style="color:var(--text); text-decoration:none;" onclick="event.stopPropagation()">${esc(r.title)}</a>
      </td>
      <td style="padding:10px 8px; color:var(--muted); font-size:0.76rem;" class="mono">${esc(r.published)}</td>
      <td style="padding:10px 8px; text-align:right; white-space:nowrap;" onclick="event.stopPropagation()">
        <a href="${esc(r.url)}" target="_blank" rel="noopener" class="chip" style="background:var(--emerald-soft); color:var(--emerald); font-weight:bold; text-decoration:none; margin-right:4px;">🔗 Read</a>
        <button type="button" class="chip" style="background:rgba(128,128,128,0.15); cursor:pointer;" onclick="copyMorningPaperUrl('${esc(r.url)}')">📋</button>
      </td>
    </tr>
  `).join('');
}

function applyTheme(mode) {
  const isLight = mode === 'light';
  document.documentElement.setAttribute('data-theme', isLight ? 'light' : 'midnight');
  document.body.style.backgroundColor = '';
  document.body.style.color = '';
  localStorage.setItem('aideven_theme', isLight ? 'light' : 'dark');
  const btn = document.getElementById('themeBtn');
  if (btn) {
    btn.textContent = isLight ? '🌙 Dark Mode' : '☀️ Light Mode';
  }
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
  const next = current === 'light' ? 'dark' : 'light';
  applyTheme(next);
  if (typeof showToast === 'function') {
    showToast(next === 'light' ? 'Switched to Light Mode' : 'Switched to Dark Mode');
  }
}

function applyColorTheme(accent) {
  const valid = ['emerald', 'gold', 'ocean', 'royal', 'crimson'];
  const chosen = valid.includes(accent) ? accent : 'emerald';
  if (chosen === 'emerald') {
    document.documentElement.removeAttribute('data-accent');
  } else {
    document.documentElement.setAttribute('data-accent', chosen);
  }
  localStorage.setItem('aideven_color_theme', chosen);
  const sel = document.getElementById('colorThemeSelect');
  if (sel && sel.value !== chosen) sel.value = chosen;
}

applyTheme(localStorage.getItem('aideven_theme') || 'dark');
applyColorTheme(localStorage.getItem('aideven_color_theme') || 'emerald');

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

async function loadRubriqueTelemetry() {
  const sitesEl = document.getElementById('telSitesList');
  const syncEl = document.getElementById('rubriqueLastSync');
  const setText = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };

  try {
    const [mRes, tRes] = await Promise.all([
      fetch('/api/dashboard/metrics'),
      fetch('/api/telemetry/live')
    ]);
    const m = await mRes.json();
    if (m && m.ok) {
      const cashStr = `Rs ${Number(m.transactions_total_mur).toLocaleString()} MUR`;
      setText('dynColCash', cashStr);
      setText('revTotalMur', cashStr);
      setText('dynRetainerRate', `Rs ${Number(m.retainer_run_rate_mur).toLocaleString()}/mo`);
      setText('dynAvgDeal', `Rs ${Number(m.avg_deal_mur).toLocaleString()} MUR`);
      setText('dynTxReceipts', `${m.transactions_count} Receipts`);
      setText('revTxCount', `${m.transactions_count} Transactions`);

      setText('dynEntitiesHeadline', `${Number(m.entities_total).toLocaleString()} Verified Entities`);
      setText('dynEbooksCount', `${m.ebooks_count} Digital Ebooks`);
      setText('dynMusicCount', `${m.music_count} Releases`);
      setText('dynWebappsCount', `${m.webapps_count} Turnkey Clients`);

      setText('telProdCount', `${m.products_count} Active Products`);
      setText('telAvgRetainer', `Rs ${Number(m.avg_retainer_mur).toLocaleString()} MUR/mo`);
      setText('telCrmTotal', `${Number(m.entities_total).toLocaleString()} Entities`);
      setText('telCrmSub', `${Number(m.osint_ready).toLocaleString()} OSINT-ready · ${Number(m.missing_socials).toLocaleString()} need socials`);

      const pulseEl = document.getElementById('telEnginePulse');
      if (pulseEl) {
        pulseEl.innerHTML =
          `• Python Skills: <strong>${Number(m.skills_count)} Registered</strong><br/>` +
          `• Kreol Dictionary: <strong>${Number(m.kreol_count).toLocaleString()} Entries</strong><br/>` +
          `• HOM Rules: <strong>${Number(m.hom_rules_count)} Rules · FTS5</strong>`;
      }
    }

    const data = await tRes.json();
    const list = (data && Array.isArray(data.projects)) ? data.projects : [];
    if (sitesEl && list.length > 0) {
      sitesEl.innerHTML = list.map(p => {
        const label = p.hosting ? p.hosting.status_label : 'Standby';
        const color = (p.telemetry && p.telemetry.health === 'emerald') ? 'var(--emerald)' : ((p.telemetry && p.telemetry.health === 'amber') ? '#eccc68' : 'var(--rose)');
        return `• ${escHtml(p.domain)} — <strong style="color:${color};">${escHtml(label)}</strong>`;
      }).join('<br/>');
      if (syncEl && list[0].telemetry && list[0].telemetry.synced_at) {
        syncEl.textContent = `SYNC: ${list[0].telemetry.synced_at}`;
      }
    }
  } catch (e) {
    if (sitesEl) sitesEl.textContent = 'Telemetry cached / standby.';
  }
}


function closeDossier() {
  const card = document.getElementById('dossierCard') || document.getElementById('dossierBody')?.parentElement;
  if (card) card.style.display = 'none';
}

async function copyDossier() {
  const body = document.getElementById('dossierBody');
  if (!body) return;
  try {
    await navigator.clipboard.writeText(body.innerText || body.textContent || '');
    showToast('✅ Copied to clipboard.', 'success');
  } catch (e) {
    showToast('❌ Clipboard copy failed.', 'error');
  }
}

async function killAllNow() {
  if (!confirm('Terminate all running aiDeven tasks and shut down the local server?')) return;
  try {
    await fetch('/api/system/kill', { method: 'POST' });
  } catch (e) {}
  const ov = document.getElementById('killedOverlay');
  if (ov) ov.style.display = 'flex';
}

function toggleDockMinimize(min) {
  const dock = document.getElementById('partnerDock');
  if (!dock) return;
  dock.classList.toggle('minimized', Boolean(min));
}

function toggleDockLength() {
  const dock = document.getElementById('partnerDock');
  const btn = document.getElementById('dockSizeToggle');
  if (!dock) return;
  dock.style.width = '';
  if (dock.classList.contains('expanded')) {
    dock.classList.remove('expanded');
    dock.classList.add('compact');
    if (btn) btn.textContent = '<>';
  } else {
    dock.classList.remove('compact');
    dock.classList.add('expanded');
    if (btn) btn.textContent = '><';
  }
}

