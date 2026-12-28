function toggleMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const input = document.getElementById('partnerInput');
  const btn = document.getElementById('micBtn');
  if (!SR) {
    showToast('⚠️ Speech recognition not supported in this browser (use Chrome/Edge on localhost).', 'warning');
    return;
  }
  if (window._activeRec) {
    try { window._activeRec.stop(); } catch (_) {}
    window._activeRec = null;
    if (btn) { btn.textContent = 'Mic'; btn.style.color = ''; }
    return;
  }
  const rec = new SR();
  rec.lang = 'en-US';
  rec.interimResults = true;
  rec.maxAlternatives = 1;
  rec.onresult = (ev) => {
    let txt = '';
    for (let i = ev.resultIndex; i < ev.results.length; i += 1) {
      txt += ev.results[i][0].transcript;
    }
    if (input && txt.trim()) input.value = txt.trim();
  };
  rec.onerror = (ev) => {
    window._activeRec = null;
    if (btn) { btn.textContent = 'Mic'; btn.style.color = ''; }
    showToast(`🎙️ Mic error: ${ev.error || 'unavailable'}`, 'warning');
  };
  rec.onend = () => {
    window._activeRec = null;
    if (btn) { btn.textContent = 'Mic'; btn.style.color = ''; }
  };
  window._activeRec = rec;
  if (btn) { btn.textContent = 'Listening...'; btn.style.color = '#ff4757'; }
  try {
    rec.start();
  } catch (err) {
    window._activeRec = null;
    if (btn) { btn.textContent = 'Mic'; btn.style.color = ''; }
    showToast(`🎙️ Could not start mic: ${err.message}`, 'error');
  }
}

function closeDealRoomModal() {
  const m = document.getElementById('dealRoomOfferModal');
  if (m) m.style.display = 'none';
}

function printSingleDealRoomOffer() {
  window.print();
}

async function saveDealRoomOffer() {
  const payload = {
    id: Number(document.getElementById('drOfferId')?.value || 0),
    asset_name: document.getElementById('drAssetName')?.value?.trim() || '',
    client_name: document.getElementById('drClientName')?.value?.trim() || 'Enterprise Client',
    setup_fee_mur: Number(document.getElementById('drSetupFee')?.value || 85000),
    retainer_mur: Number(document.getElementById('drRetainerFee')?.value || 25000),
    buyout_mur: Number(document.getElementById('drBuyoutFee')?.value || 2500000),
    vertical: document.getElementById('drVertical')?.value || 'travel_dmc',
    pitch_en: document.getElementById('drPitchEn')?.value?.trim() || '',
  };
  if (!payload.asset_name) {
    showToast('⚠️ Asset / Product Name is required.', 'warning');
    return;
  }
  try {
    const r = await fetch('/api/dealroom/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const d = await r.json();
    if (d.ok) {
      showToast('✅ Commercial offer saved to mau.db.', 'success');
      closeDealRoomModal();
    } else {
      showToast('❌ Failed to save offer.', 'error');
    }
  } catch (e) {
    showToast('❌ Error saving offer.', 'error');
  }
}

// ---------------------------------------------------------------------------
// CLIENT SITES MONITOR & SIGNED MAINTENANCE SWITCH
// ---------------------------------------------------------------------------
let _siteMonitorSites = [];
let _siteMonitorEmailStatus = { mxOk: 0, checked: 0, lastLabel: 'Not probed yet' };

function logSiteMonitorOp(msg, level = 'info') {
  const box = document.getElementById('siteMonitorOpsLog');
  if (!box) return;
  const ts = new Date().toLocaleTimeString();
  const colors = { info: 'var(--accent)', success: 'var(--emerald)', warn: 'var(--amber)', error: '#ff6b6b' };
  const color = colors[level] || 'var(--text)';
  if (box.children.length === 1 && box.textContent.includes('Ready. Click')) {
    box.innerHTML = '';
  }
  const row = document.createElement('div');
  row.style.borderBottom = '1px solid rgba(255,255,255,0.05)';
  row.style.padding = '3px 0';
  row.innerHTML = `<span style="color:var(--muted);">[${escHtml(ts)}]</span> <span style="color:${color};">${escHtml(msg)}</span>`;
  box.prepend(row);
  while (box.children.length > 40) box.removeChild(box.lastChild);
}

function clearSiteMonitorOpsLog() {
  const box = document.getElementById('siteMonitorOpsLog');
  if (box) {
    box.innerHTML = '<div style="color:var(--muted);">Operations log cleared.</div>';
  }
}

function setSiteMonitorBusy(label, tone = 'info') {
  const opEl = document.getElementById('smKpiOp');
  const badge = document.getElementById('smOpsLiveBadge');
  const card = document.getElementById('smCardOp');
  const color = tone === 'error' ? '#ff6b6b' : (tone === 'success' ? 'var(--emerald)' : 'var(--accent)');
  if (opEl) {
    opEl.textContent = label;
    opEl.style.color = color;
  }
  if (badge) {
    badge.textContent = tone === 'busy' ? '● RUNNING' : '● IDLE';
    badge.style.color = tone === 'busy' ? 'var(--amber)' : 'var(--emerald)';
  }
  if (card) {
    card.style.borderColor = tone === 'busy' ? 'var(--amber)' : (tone === 'error' ? '#ff6b6b' : 'var(--border)');
  }
}

function updateSiteMonitorSummary() {
  const total = _siteMonitorSites.length;
  const active = _siteMonitorSites.filter(s => String(s.status || 'active').toUpperCase() === 'ACTIVE').length;
  const paused = _siteMonitorSites.filter(s => String(s.status || '').toUpperCase() === 'PAUSED').length;
  const degraded = _siteMonitorSites.filter(s => String(s.status || '').toUpperCase() === 'DEGRADED').length;
  const healthEl = document.getElementById('smKpiHealth');
  const healthCard = document.getElementById('smCardHealth');
  if (healthEl) {
    healthEl.textContent = total ? `${active}/${total} UP${degraded ? ` · ${degraded} DOWN` : ''}${paused ? ` · ${paused} PAUSED` : ''}` : 'No sites';
    healthEl.style.color = degraded > 0 ? '#ff6b6b' : (paused > 0 ? 'var(--amber)' : 'var(--emerald)');
  }
  if (healthCard) {
    healthCard.style.borderColor = degraded > 0 ? '#ff6b6b' : (paused > 0 ? 'var(--amber)' : 'var(--emerald)');
  }
  const latencies = _siteMonitorSites.map(s => Number(s.last_latency_ms || 0)).filter(n => n > 0);
  const latEl = document.getElementById('smKpiLatency');
  if (latEl) {
    if (latencies.length) {
      const avg = Math.round(latencies.reduce((a, b) => a + b, 0) / latencies.length);
      const max = Math.max(...latencies);
      latEl.textContent = `Avg ${avg}ms · Max ${max}ms`;
      latEl.style.color = max > 2000 ? 'var(--amber)' : 'var(--text)';
    } else {
      latEl.textContent = 'Not checked';
    }
  }
  const emailEl = document.getElementById('smKpiEmail');
  if (emailEl) {
    emailEl.textContent = _siteMonitorEmailStatus.lastLabel;
    emailEl.style.color = _siteMonitorEmailStatus.checked ? (_siteMonitorEmailStatus.mxOk ? 'var(--emerald)' : '#ff6b6b') : 'var(--muted)';
  }
}

async function loadSiteMonitorWorkspace() {
  const tbody = document.getElementById('clientSitesTableBody');
  const incBox = document.getElementById('siteIncidentsList');
  if (!tbody) return;
  try {
    const d = await apiGetCached('/api/sites/status', 10000);
    if (!d.ok) throw new Error(d.detail || 'Failed to load site monitor');
    _siteMonitorSites = d.sites || [];
    const badSites = _siteMonitorSites.filter(s => String(s.status || 'active').toLowerCase() !== 'active');
    if (typeof renderOfflineFlashSignals === 'function') {
      renderOfflineFlashSignals(badSites.length === 0, badSites);
    }
    updateSiteMonitorSummary();
    renderSiteMonitorRows();

    if (incBox) {
      const incidents = d.incidents || [];
      incBox.innerHTML = incidents.length
        ? incidents.map(i => `
            <div style="padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.06);">
              <div><strong style="color:var(--text);">${escHtml(i.site_slug)}</strong> · <span class="mono">${escHtml(i.severity)}</span> · <span style="font-size:0.72rem;">${escHtml(i.detected_at)}</span></div>
              <div>${escHtml(i.summary)}</div>
              <div class="mono" style="font-size:0.72rem; color:var(--accent);">${escHtml(i.action_taken || '')}${i.resolved_at ? ' · RESOLVED' : ''}</div>
            </div>
          `).join('')
        : '<div>No incidents logged yet.</div>';
    }
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="7" style="padding:12px; color:#ff6b6b;">Error loading site monitor: ${escHtml(e.message)}</td></tr>`;
  }
}

function renderSiteMonitorRows() {
  const tbody = document.getElementById('clientSitesTableBody');
  const countEl = document.getElementById('siteMonitorCount');
  if (!tbody) return;
  const q = (document.getElementById('siteMonitorSearch')?.value || '').trim().toLowerCase();
  const stFilter = (document.getElementById('siteMonitorStatusFilter')?.value || 'ALL').toUpperCase();
  const filtered = _siteMonitorSites.filter(s => {
    const st = String(s.status || 'active').toUpperCase();
    if (stFilter !== 'ALL' && st !== stFilter) return false;
    if (q && !`${s.name || ''} ${s.domain || ''} ${s.slug || ''} ${s.stack || ''}`.toLowerCase().includes(q)) return false;
    return true;
  });
  if (countEl) countEl.textContent = `${filtered.length} / ${_siteMonitorSites.length} Sites`;
  if (!filtered.length) {
    tbody.innerHTML = '<tr><td colspan="7" style="padding:14px; color:var(--muted); text-align:center;">No matching client webapps found.</td></tr>';
    return;
  }
  tbody.innerHTML = filtered.map((s, idx) => {
    const st = String(s.status || 'active').toUpperCase();
    const badgeColor = st === 'PAUSED' ? 'var(--gold)' : (st === 'DEGRADED' ? '#ff6b6b' : 'var(--emerald)');
    const badgeBg = st === 'PAUSED' ? 'rgba(245,158,11,0.14)' : (st === 'DEGRADED' ? 'rgba(255,107,107,0.14)' : 'rgba(46,213,115,0.14)');
    const statusIcon = st === 'PAUSED' ? '⏸' : (st === 'DEGRADED' ? '🚨' : '🟢');
    const isPaused = st === 'PAUSED';
    const note = isPaused ? (s.pause_reason || 'Paused by operator') : (s.last_error || 'Healthy');
    const latMs = Number(s.last_latency_ms || 0);
    const httpColor = !s.last_http_status ? 'var(--muted)' : (s.last_http_status >= 400 ? '#ff6b6b' : (latMs > 1800 ? 'var(--amber)' : 'var(--emerald)'));
    const httpInfo = s.last_http_status ? `HTTP ${s.last_http_status} · ${latMs}ms` : 'Not checked';
    const liveUrl = s.url || (s.domain ? `https://${s.domain}` : '#');
    const btnLabel = isPaused ? '▶ Resume' : '⏸ Pause';
    const btnStyle = isPaused
      ? 'background:#2ed573; color:#090a0f; border:1px solid #7bed9f; font-weight:700; padding:5px 10px; font-size:0.74rem;'
      : 'background:#f59e0b; color:#090a0f; border:1px solid #fbbf24; font-weight:700; padding:5px 10px; font-size:0.74rem;';
    return `
      <tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
        <td style="padding:10px 4px; text-align:center;"><input type="checkbox" class="row-select-cb" /></td>
        <td style="padding:10px 6px; color:var(--muted);" class="mono">${idx + 1}</td>
        <td style="padding:10px 8px;">
          <div style="font-weight:700;">${escHtml(s.name)}</div>
          <div class="mono" style="font-size:0.74rem;"><a href="${escHtml(liveUrl)}" target="_blank" rel="noopener" style="color:var(--accent); text-decoration:none;">${escHtml(s.domain || liveUrl)} ↗</a> · <span style="color:var(--muted);">${escHtml(s.stack || 'web')}</span></div>
        </td>
        <td style="padding:10px 8px;">
          <span class="badge mono" style="font-weight:700; color:${badgeColor}; background:${badgeBg}; border:1px solid ${badgeColor};">${statusIcon} ${escHtml(st)}</span>
        </td>
        <td style="padding:10px 8px; color:${httpColor};" class="mono">${escHtml(httpInfo)}</td>
        <td style="padding:10px 8px; color:var(--muted);">${escHtml(note)}</td>
        <td style="padding:10px 8px; display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn-primary" style="background:#38bdf8; color:#090a0f; border:1px solid #7dd3fc; font-weight:700; padding:5px 10px; font-size:0.74rem;" onclick="checkSingleClientSite('${escHtml(s.slug)}')">🔍 Check Live</button>
          <button class="btn-primary" style="background:var(--emerald-soft); color:var(--emerald); border:1px solid var(--emerald); font-weight:700; padding:5px 10px; font-size:0.74rem;" onclick="testSiteEmail('${escHtml(s.slug)}')">✉️ Test Email</button>
          <button class="btn-primary" style="${btnStyle}" onclick="toggleClientSitePause('${escHtml(s.slug)}', ${isPaused})">${btnLabel}</button>
          <button class="btn-primary" style="background:rgba(255,255,255,0.12); color:#ffffff; border:1px solid rgba(255,255,255,0.25); padding:5px 10px; font-size:0.74rem;" onclick="viewSiteSnippet('${escHtml(s.slug)}')">Snippet</button>
        </td>
      </tr>
    `;
  }).join('');
}

async function testSiteEmail(slug, sendTest = false) {
  const banner = document.getElementById('siteSwitchTestBanner');
  setSiteMonitorBusy(`Probing DNS & SMTP for ${slug}...`, 'busy');
  logSiteMonitorOp(`✉️ Probing DNS MX / SPF / DMARC & SMTP port 25 for ${slug}${sendTest ? ' + sending test email' : ''}...`, 'info');
  if (banner) {
    banner.style.display = 'block';
    banner.innerHTML = `<span class="mono">✉️ Probing DNS MX / SPF / DMARC &amp; SMTP for ${escHtml(slug)}...</span>`;
  }
  try {
    const r = await fetch(`/api/sites/${encodeURIComponent(slug)}/test-email`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ send_test: Boolean(sendTest) }),
    });
    const d = await r.json();
    if (!d.ok) throw new Error(d.error || d.detail || 'Email check failed');
    const mxText = d.mx_ok ? escHtml(d.mx_records.join(', ')) : `<span style="color:var(--rose);">MISSING (${escHtml(d.mx_error || 'No MX record')})</span>`;
    const spfText = d.spf ? escHtml(d.spf) : '<span style="color:var(--amber);">MISSING</span>';
    const dmarcText = d.dmarc ? escHtml(d.dmarc) : '<span style="color:var(--amber);">MISSING</span>';
    const smtpText = (d.smtp_probe || []).map(p => `${escHtml(p.host)}:${p.port} ${p.open ? '✅ OPEN' : '❌ ' + escHtml(p.error || 'Closed')}`).join(' | ') || 'Not probed (no MX)';
    const sentNote = d.test_email
      ? (d.test_email.sent ? ` · <span style="color:var(--emerald);">Test email sent to ${escHtml(d.test_email.to)}</span>` : ` · <span style="color:var(--rose);">Send error: ${escHtml(d.test_email.error)}</span>`)
      : '';
    _siteMonitorEmailStatus = {
      mxOk: d.mx_ok ? 1 : 0,
      checked: 1,
      lastLabel: `${d.domain}: ${d.mx_ok ? 'MX OK' : 'NO MX'}${d.spf ? ' · SPF OK' : ''}`,
    };
    updateSiteMonitorSummary();
    setSiteMonitorBusy(`Email check complete (${d.domain})`, d.mx_ok ? 'success' : 'error');
    logSiteMonitorOp(
      `${d.mx_ok ? '✅' : '⚠️'} ${d.domain}: MX=${d.mx_ok ? d.mx_records.join(', ') : 'MISSING'} | SPF=${d.spf ? 'OK' : 'MISSING'} | DMARC=${d.dmarc ? 'OK' : 'MISSING'}`,
      d.mx_ok ? 'success' : 'warn'
    );
    if (banner) {
      banner.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <div>
            <strong>✉️ Email Diagnostic: ${escHtml(d.site_name)} (${escHtml(d.domain)})</strong>${sentNote}
            <div class="mono" style="font-size:0.76rem; margin-top:4px; line-height:1.5;">
              MX: ${mxText} | SPF: ${spfText} | DMARC: ${dmarcText}<br/>
              SMTP Probe: ${smtpText}
            </div>
          </div>
          <button type="button" class="btn-primary" style="background:var(--accent); color:#090a0f; font-weight:700; font-size:0.76rem; padding:6px 12px;" onclick="testSiteEmail('${escHtml(slug)}', true)">📤 Send Test Email to Myself</button>
        </div>`;
    }
    if (typeof showToast === 'function') {
      showToast(d.mx_ok ? `✅ ${d.domain} MX active` : `⚠️ ${d.domain} has NO MX record`, d.mx_ok ? 'success' : 'error');
    }
  } catch (e) {
    setSiteMonitorBusy('Email check failed', 'error');
    logSiteMonitorOp(`❌ Email check failed for ${slug}: ${e.message}`, 'error');
    if (banner) banner.innerHTML = `<span style="color:var(--rose);">Email check failed: ${escHtml(e.message)}</span>`;
  }
}

async function checkSingleClientSite(slug) {
  setSiteMonitorBusy(`Checking HTTP health: ${slug}...`, 'busy');
  logSiteMonitorOp(`🔍 Probing live HTTP endpoint for ${slug}...`, 'info');
  showToast(`🔍 Checking ${slug}...`, 'info');
  try {
    const r = await fetch('/api/sites/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ slug }),
    });
    const d = await r.json();
    if (d.ok) {
      const target = (d.results || d.sites || []).find(x => x.slug === slug) || {};
      const code = target.http_status || target.last_http_status || 200;
      const lat = target.latency_ms || target.last_latency_ms || 0;
      const ok = target.online !== false;
      setSiteMonitorBusy(`${slug}: HTTP ${code} (${lat}ms)`, ok ? 'success' : 'error');
      logSiteMonitorOp(`${ok ? '✅' : '🚨'} ${slug} responded HTTP ${code} in ${lat}ms${target.error ? ' · ' + target.error : ''}`, ok ? 'success' : 'error');
      showToast(`${slug}: HTTP ${code} (${lat}ms)`, ok ? 'success' : 'error');
      await loadSiteMonitorWorkspace();
    } else {
      setSiteMonitorBusy(`Check failed: ${slug}`, 'error');
      logSiteMonitorOp(`❌ Health check failed for ${slug}`, 'error');
      showToast(`❌ Check failed for ${slug}`, 'error');
    }
  } catch (e) {
    setSiteMonitorBusy(`Check error: ${slug}`, 'error');
    logSiteMonitorOp(`❌ Check error for ${slug}: ${e.message}`, 'error');
    showToast('❌ Check error: ' + e.message, 'error');
  }
}

async function checkAllClientSites() {
  setSiteMonitorBusy('Checking all client sites...', 'busy');
  logSiteMonitorOp('🔍 Running live HTTP health probe across all monitored client platforms...', 'info');
  showToast('🔍 Checking all client sites...', 'info');
  try {
    const r = await fetch('/api/sites/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({}),
    });
    const d = await r.json();
    if (d.ok) {
      if (typeof renderOfflineFlashSignals === 'function') {
        renderOfflineFlashSignals(Boolean(d.all_online), d.offline_sites || []);
      }
      (d.results || []).forEach(res => {
        logSiteMonitorOp(
          `${res.online === false ? '🚨' : '✅'} ${res.slug || res.domain}: HTTP ${res.http_status || 0} (${res.latency_ms || 0}ms)${res.error ? ' · ' + res.error : ''}`,
          res.online === false ? 'error' : 'success'
        );
      });
      setSiteMonitorBusy(d.all_online ? 'All platforms online' : `${d.offline_count} platform(s) offline`, d.all_online ? 'success' : 'error');
      showToast(d.all_online ? '✅ All products online.' : `🚨 ${d.offline_count} site(s) offline!`, d.all_online ? 'success' : 'error');
      await loadSiteMonitorWorkspace();
    } else {
      setSiteMonitorBusy('Health check failed', 'error');
      logSiteMonitorOp('❌ Batch health check failed.', 'error');
      showToast('❌ Health check failed.', 'error');
    }
  } catch (e) {
    setSiteMonitorBusy('Health check error', 'error');
    logSiteMonitorOp('❌ Batch health check error: ' + e.message, 'error');
    showToast('❌ Health check error: ' + e.message, 'error');
  }
}

async function toggleClientSitePause(slug, currentlyPaused) {
  const action = currentlyPaused ? 'resume' : 'pause';
  let reason = 'Resolved from aiDeven';
  if (!currentlyPaused) {
    const input = prompt(`Pause reason for ${slug}:`, 'Site issue detected — maintenance mode');
    if (input === null) return;
    reason = input.trim() || 'Manual incident pause from aiDeven';
  }
  setSiteMonitorBusy(`${currentlyPaused ? 'Resuming' : 'Pausing'} ${slug}...`, 'busy');
  logSiteMonitorOp(`${currentlyPaused ? '▶' : '⏸'} Sending signed HMAC ${action.toUpperCase()} for ${slug}...`, 'warn');
  try {
    const r = await fetch(`/api/sites/${encodeURIComponent(slug)}/${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason }),
    });
    const d = await r.json();
    if (d.ok) {
      const rem = d.remote_switch ? ` (remote: ${d.remote_switch.status})` : '';
      setSiteMonitorBusy(`${slug} → ${d.status.toUpperCase()}`, 'success');
      logSiteMonitorOp(`✅ ${slug} switched to ${d.status.toUpperCase()}${rem}`, 'success');
      showToast(`✅ ${slug} is now ${d.status.toUpperCase()}${rem}`, 'success');
      await loadSiteMonitorWorkspace();
    } else {
      setSiteMonitorBusy(`Failed to ${action} ${slug}`, 'error');
      logSiteMonitorOp(`❌ Failed to ${action} ${slug}`, 'error');
      showToast(`❌ Failed to ${action} ${slug}`, 'error');
    }
  } catch (e) {
    setSiteMonitorBusy(`Error on ${slug}`, 'error');
    logSiteMonitorOp(`❌ Request failed for ${slug}: ${e.message}`, 'error');
    showToast('❌ Request failed: ' + e.message, 'error');
  }
}

async function runSiteSwitchSelfTest() {
  const box = document.getElementById('siteSwitchTestBanner');
  setSiteMonitorBusy('Running HMAC switch self-test...', 'busy');
  logSiteMonitorOp('🧪 Running signed HMAC maintenance switch self-test (Pause 503 → Resume 200)...', 'info');
  try {
    const r = await fetch('/api/sites/test-switch', { method: 'POST' });
    const d = await r.json();
    setSiteMonitorBusy(d.all_passed ? 'HMAC self-test passed' : 'HMAC self-test failed', d.all_passed ? 'success' : 'error');
    logSiteMonitorOp(d.all_passed ? '✅ Signed HMAC self-test passed (503/200 verified).' : '❌ Signed HMAC self-test failed.', d.all_passed ? 'success' : 'error');
    if (box) {
      box.style.display = 'block';
      box.style.borderColor = d.all_passed ? 'var(--emerald)' : '#ff6b6b';
      box.innerHTML = d.all_passed
        ? `✅ <strong>HMAC Maintenance Switch Self-Test Passed</strong>: Pause verified → simulated HTTP <code>503</code>; Resume verified → simulated HTTP <code>200</code>.`
        : `❌ Self-test failed.`;
    }
    showToast(d.all_passed ? '✅ Signed HMAC switch self-test passed!' : '❌ Self-test failed', d.all_passed ? 'success' : 'error');
  } catch (e) {
    setSiteMonitorBusy('HMAC self-test error', 'error');
    logSiteMonitorOp('❌ Self-test error: ' + e.message, 'error');
    showToast('❌ Self-test error: ' + e.message, 'error');
  }
}

async function viewSiteSnippet(slug) {
  const box = document.getElementById('siteSnippetBox');
  if (!box) return;
  try {
    const r = await fetch(`/api/sites/${encodeURIComponent(slug)}/snippet`);
    const d = await r.json();
    if (d.ok) {
      box.textContent = d.snippet;
      showToast(`📋 Loaded ${d.stack} maintenance snippet for ${slug}.`, 'info');
    }
  } catch (e) {
    box.textContent = 'Error loading snippet: ' + e.message;
  }
}

function _applyOfflineAlertState(list, sites) {
  const bar = document.getElementById('globalOfflineAlertBar');
  const badge = document.getElementById('navOfflineBadge');
  const pill = document.getElementById('productsOnlinePill');
  const execCard = document.getElementById('execSiteStatusCard');
  const execHead = document.getElementById('execSiteStatusHeadline');
  const tile = document.getElementById('execWebsiteStatusTile');
  const tileTitle = document.getElementById('execWebsiteStatusTitle');
  const tileCount = document.getElementById('execSiteCountLabel');
  const names = list.map(s => escHtml(s.name || s.slug || s.url)).join(', ');
  if (bar) {
    bar.style.display = 'flex';
    bar.innerHTML = `<span>🚨 OFFLINE ALERT: ${names} (${list.length} down) — Click to inspect &amp; recover</span><span class="mono" style="font-size:0.75rem;">OPEN MONITOR →</span>`;
  }
  if (badge) { badge.style.display = 'inline-block'; badge.textContent = `${list.length} OFFLINE`; }
  if (pill) { pill.style.borderColor = '#ff3b30'; pill.style.color = '#ff3b30'; pill.textContent = `🚨 ${list.length} OFFLINE`; }
  if (execCard) { execCard.style.animation = 'offlinePulseFlash 1s infinite'; execCard.style.borderColor = '#ff3b30'; execCard.style.color = '#ffffff'; }
  if (execHead) { execHead.style.color = '#ffffff'; execHead.textContent = `🚨 ${list.length} SITE OFFLINE`; }
  if (tile) { tile.style.borderColor = '#ff3b30'; tile.style.background = 'rgba(255,59,48,0.12)'; tile.style.animation = 'offlinePulseFlash 1.2s infinite'; }
  if (tileTitle) tileTitle.style.color = '#ff6b6b';
  if (tileCount) { tileCount.style.color = '#ff6b6b'; tileCount.textContent = `🚨 ${list.length} / ${sites.length || list.length} DOWN`; }
}

function _applyOnlineSignalState(sites) {
  const bar = document.getElementById('globalOfflineAlertBar');
  const badge = document.getElementById('navOfflineBadge');
  const pill = document.getElementById('productsOnlinePill');
  const execCard = document.getElementById('execSiteStatusCard');
  const execHead = document.getElementById('execSiteStatusHeadline');
  const tile = document.getElementById('execWebsiteStatusTile');
  const tileTitle = document.getElementById('execWebsiteStatusTitle');
  const tileCount = document.getElementById('execSiteCountLabel');
  if (bar) bar.style.display = 'none';
  if (badge) badge.style.display = 'none';
  if (pill) { pill.style.borderColor = 'var(--emerald)'; pill.style.color = 'var(--emerald)'; pill.textContent = '● ALL PRODUCTS ONLINE'; }
  if (execCard) { execCard.style.animation = ''; execCard.style.background = 'rgba(46,213,115,0.08)'; execCard.style.borderColor = 'rgba(46,213,115,0.4)'; }
  if (execHead) { execHead.style.color = 'var(--emerald)'; execHead.textContent = '● ALL PRODUCTS ONLINE'; }
  if (tile) { tile.style.animation = ''; tile.style.borderColor = 'rgba(46,213,115,0.28)'; tile.style.background = 'rgba(46,213,115,0.04)'; }
  if (tileTitle) tileTitle.style.color = 'var(--emerald)';
  if (tileCount) { tileCount.style.color = 'var(--emerald)'; tileCount.textContent = sites.length ? `● ${sites.length}/${sites.length} ONLINE` : '● ALL ONLINE'; }
}

function _renderExecSiteListMini(sites) {
  const tileList = document.getElementById('execSiteListMini');
  if (!tileList || !sites.length) return;
  tileList.innerHTML = sites.map(s => {
    const isUp = s.status === 'active';
    const dot = isUp ? '<span style="color:var(--emerald);">●</span>' : '<span style="color:#ff6b6b;">🚨</span>';
    const httpCode = s.last_http_status || s.last_http_code;
    const code = httpCode ? `HTTP ${httpCode}` : (isUp ? 'ACTIVE' : (s.status || 'DOWN').toUpperCase());
    const ms = s.last_latency_ms ? ` · ${s.last_latency_ms}ms` : '';
    return `<div style="display:flex; justify-content:space-between; gap:6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;"><span>${dot} ${escHtml(s.domain || s.name)}</span><span style="color:${isUp ? 'var(--emerald)' : '#ff6b6b'};">${escHtml(code)}${escHtml(ms)}</span></div>`;
  }).join('');
}

function renderOfflineFlashSignals(allOnline, offlineSites, allSites) {
  const list = Array.isArray(offlineSites) ? offlineSites : [];
  const sites = Array.isArray(allSites) ? allSites : [];
  if (!allOnline && list.length > 0) _applyOfflineAlertState(list, sites);
  else _applyOnlineSignalState(sites);
  _renderExecSiteListMini(sites);
}

async function refreshOfflineSignal() {
  try {
    const r = await fetch('/api/sites/uptime-signal');
    const d = await r.json();
    if (d.ok) {
      renderOfflineFlashSignals(Boolean(d.all_online), d.offline_sites || [], d.sites || []);
    }
  } catch (_) {}
}

async function runExecSiteCheckNow(event) {
  if (event) event.stopPropagation();
  const lbl = document.getElementById('execSiteCountLabel');
  if (lbl) lbl.textContent = 'Checking live...';
  try {
    await fetch('/api/sites/check', { method: 'POST' });
    await refreshOfflineSignal();
    showToast('✓ Live website status updated', 'success');
  } catch (e) {
    showToast('❌ Site check failed: ' + e.message, 'error');
  }
}

function testOfflineFlashSignal() {
  renderOfflineFlashSignals(false, [{ name: 'Test Product (travellounge.mu)', slug: 'travellounge' }]);
  showToast('🚨 Flashing offline alert active (click banner or Run Live Health Check to clear).', 'warning');
}

function _collectSearchSuggestions(input) {
  const seen = new Set();
  const addTerm = (val) => {
    const s = String(val || '').replace(/\s+/g, ' ').trim();
    if (!s || s.length < 2 || s.length > 80) return;
    if (/^(edit|delete|remove|block|unblock|check|view|open|\d+)$/i.test(s)) return;
    if (!seen.has(s)) seen.add(s);
  };

  const id = (input.id || '').toLowerCase();
  const scope = input.closest('.card, section[id^="ws-"]') || document;

  // 1. Pull from already-loaded in-memory arrays when available (zero extra requests)
  if (id.includes('storefront') && typeof allManagementProducts !== 'undefined' && Array.isArray(allManagementProducts)) {
    allManagementProducts.forEach(p => {
      addTerm(p.client_name);
      addTerm(p.product_name);
      addTerm(p.category);
      addTerm(p.url);
    });
  }
  if (id.includes('client') && typeof allLoadedClients !== 'undefined' && Array.isArray(allLoadedClients)) {
    allLoadedClients.slice(0, 200).forEach(c => {
      addTerm(c.company || c.name);
      addTerm(c.category);
      addTerm(c.district);
      addTerm(c.email);
      addTerm(c.domain || c.website);
    });
  }
  if (id.includes('skill') && typeof _cachedSkillsHub !== 'undefined' && Array.isArray(_cachedSkillsHub)) {
    _cachedSkillsHub.forEach(sk => {
      addTerm(sk.name || sk.id);
      if (Array.isArray(sk.tools)) sk.tools.forEach(t => addTerm(typeof t === 'string' ? t : t.name));
    });
  }

  // 2. Pull from visible/loaded table rows in the same card/workspace
  scope.querySelectorAll('table tbody tr').forEach(tr => {
    tr.querySelectorAll('td').forEach((td, idx) => {
      if (idx === 0 || idx === 1) return; // skip checkbox & # columns
      if (td.querySelector('button') && td.innerText.trim().length < 20) return;
      td.innerText.split('\n').forEach(line => addTerm(line));
    });
  });

  // 3. Pull from cards/list items in the same section (Skills Hub, WhatsApp contacts, Morning Paper, etc.)
  if (seen.size < 15) {
    scope.querySelectorAll('[data-wa-name], .skill-card-title, .card h3, .card h4, .wa-contact-name').forEach(el => {
      addTerm(el.getAttribute('data-wa-name') || el.textContent);
    });
  }

  const q = (input.value || '').trim().toLowerCase();
  const items = Array.from(seen);
  if (q) {
    items.sort((a, b) => {
      const al = a.toLowerCase();
      const bl = b.toLowerCase();
      const aStarts = al.startsWith(q) ? 0 : (al.includes(q) ? 1 : 2);
      const bStarts = bl.startsWith(q) ? 0 : (bl.includes(q) ? 1 : 2);
      return aStarts - bStarts || a.localeCompare(b);
    });
  }
  return items.slice(0, 60);
}

function _attachAutocompleteToInput(input) {
  if (!input || input.dataset.acWired === '1') return;
  const t = (input.type || 'text').toLowerCase();
  if (t === 'password' || t === 'file' || t === 'hidden' || t === 'checkbox' || t === 'radio') return;
  const hint = `${input.id || ''} ${input.placeholder || ''} ${input.getAttribute('aria-label') || ''}`.toLowerCase();
  if (!hint.includes('search') && !hint.includes('filter')) return;

  input.dataset.acWired = '1';
  const dlId = (input.id || `ac_${Math.random().toString(36).slice(2, 8)}`) + '_datalist';
  let dl = document.getElementById(dlId);
  if (!dl) {
    dl = document.createElement('datalist');
    dl.id = dlId;
    document.body.appendChild(dl);
  }
  input.setAttribute('list', dlId);
  input.setAttribute('autocomplete', 'off');

  const refreshOptions = () => {
    const suggestions = _collectSearchSuggestions(input);
    dl.innerHTML = suggestions.map(s => `<option value="${escHtml(s)}"></option>`).join('');
  };
  input.addEventListener('focus', refreshOptions);
  input.addEventListener('input', refreshOptions);
}

