/**
 * Settings, API Keys & First-Run Onboarding Workspace (#ws-settings).
 * Never stores or displays raw secrets returned from the server.
 */
let _settingsClearQueue = new Set();
let _settingsFieldsCache = [];
let _settingsGuidesCache = { software: {}, keys: {} };
let _settingsPreflightCache = null;
let _settingsFilterMode = 'all';

const _REQUIRED_FIRST_KEYS = new Set([
  'AIDEVEN_SOVEREIGN_LOCAL_ONLY',
  'AIDEVEN_ACTIVE_PROVIDER',
  'OLLAMA_BASE_URL',
  'MAU_DB_PATH',
  'GEMINI_API_KEY',
  'OPENAI_API_KEY',
  'USER_EMAIL',
  'SMTP_USER',
  'SMTP_PASS',
]);

const _SETTINGS_GROUP_CONTAINERS = {
  runtime: 'settingsGroupRuntime',
  ai_keys: 'settingsGroupAiKeys',
  email_comms: 'settingsGroupEmailComms',
  platforms: 'settingsGroupPlatforms',
};

function _setSettingsStatus(msg, isError) {
  const el = document.getElementById('settingsStatusText');
  if (!el) return;
  el.textContent = msg;
  el.style.color = isError ? 'var(--rose)' : 'var(--emerald)';
}

function _escapeAttr(val) {
  return String(val || '').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function _renderGuideHtml(key) {
  const g = (_settingsGuidesCache.keys || {})[key];
  if (!g) return '';
  const link = g.url
    ? `<a href="${_escapeAttr(g.url)}" target="_blank" rel="noopener" style="color:var(--accent); font-size:0.7rem; text-decoration:none; font-weight:600;">${_escapeAttr(g.label || 'Get Key')} ↗</a>`
    : '';
  const steps = Array.isArray(g.steps) && g.steps.length
    ? `<details style="font-size:0.7rem; color:var(--muted); margin-top:2px;"><summary style="cursor:pointer; color:var(--gold);">Steps</summary><ol style="margin:4px 0 0; padding-left:16px; line-height:1.4;">${g.steps.map((s) => `<li>${_escapeAttr(s)}</li>`).join('')}</ol></details>`
    : '';
  return `<div style="display:flex; flex-direction:column; gap:2px; margin-top:2px;">${link}${steps}</div>`;
}

function _renderSettingsField(f) {
  const badge = f.is_set
    ? `<span class="mono" style="color:var(--emerald); font-size:0.7rem;">SET ${f.secret ? _escapeAttr(f.masked) : ''}</span>`
    : `<span class="mono" style="color:var(--muted); font-size:0.7rem;">UNSET</span>`;
  const clearBtn = f.secret && f.is_set
    ? `<button type="button" class="chip" style="padding:2px 6px; font-size:0.68rem;" onclick="markSettingClear('${_escapeAttr(f.key)}')">Clear</button>`
    : '';
  const typeAttr = f.secret ? 'password' : 'text';
  const ph = f.secret && f.is_set ? 'Leave blank to keep existing' : (f.placeholder || '');
  const valAttr = f.secret ? '' : _escapeAttr(f.value || '');
  return `
    <div style="display:flex; flex-direction:column; gap:4px; padding:8px 10px; border:1px solid var(--border); border-radius:6px; background:var(--bg-well);">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
        <label for="cfg_${_escapeAttr(f.key)}" style="font-size:0.76rem; font-weight:600; color:var(--text);">${_escapeAttr(f.label)}</label>
        <div style="display:flex; align-items:center; gap:6px; white-space:nowrap;">${badge}${clearBtn}</div>
      </div>
      <input id="cfg_${_escapeAttr(f.key)}" data-cfg-key="${_escapeAttr(f.key)}" data-cfg-secret="${f.secret ? '1' : '0'}"
             class="field-input" type="${typeAttr}" autocomplete="off"
             placeholder="${_escapeAttr(ph)}" value="${valAttr}" />
      ${_renderGuideHtml(f.key)}
    </div>
  `;
}

function _renderPreflightPanel(pf) {
  const listEl = document.getElementById('settingsPreflightList');
  const badgeEl = document.getElementById('preflightSummaryBadge');
  if (!listEl || !pf) return;
  const s = pf.summary || {};
  if (badgeEl) {
    badgeEl.textContent = `${s.passed || 0}/${s.total || 0} PASS · ${s.missing || 0} MISSING`;
    badgeEl.style.color = (s.missing || 0) > 0 ? 'var(--amber)' : 'var(--emerald)';
  }
  const colorMap = { pass: 'var(--emerald)', warn: 'var(--amber)', missing: 'var(--rose)' };
  listEl.innerHTML = (pf.checks || []).map((c) => {
    const col = colorMap[c.status] || 'var(--muted)';
    const link = c.url
      ? `<a href="${_escapeAttr(c.url)}" target="_blank" rel="noopener" style="color:var(--accent); font-size:0.7rem; text-decoration:none;">Install / Get ↗</a>`
      : '';
    return `
      <div style="padding:8px 10px; border:1px solid var(--border); border-left:3px solid ${col}; border-radius:6px; background:var(--bg-well); display:flex; flex-direction:column; gap:3px;">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
          <span style="font-size:0.76rem; font-weight:700;">${_escapeAttr(c.label)}</span>
          <span class="mono" style="font-size:0.68rem; color:${col}; font-weight:700;">${_escapeAttr((c.status || '').toUpperCase())}</span>
        </div>
        <div style="font-size:0.72rem; color:var(--muted);">${_escapeAttr(c.detail)}</div>
        ${link}
      </div>
    `;
  }).join('');
}

function _renderSettingsGroups() {
  const reqBtn = document.getElementById('settingsFilterRequiredBtn');
  const allBtn = document.getElementById('settingsFilterAllBtn');
  if (reqBtn) reqBtn.style.borderColor = _settingsFilterMode === 'required' ? 'var(--accent)' : 'var(--border)';
  if (allBtn) allBtn.style.borderColor = _settingsFilterMode === 'all' ? 'var(--accent)' : 'var(--border)';

  const grouped = { runtime: [], ai_keys: [], email_comms: [], platforms: [] };
  _settingsFieldsCache.forEach((f) => {
    if (_settingsFilterMode === 'required' && !_REQUIRED_FIRST_KEYS.has(f.key)) return;
    if (grouped[f.group]) grouped[f.group].push(f);
  });
  Object.keys(_SETTINGS_GROUP_CONTAINERS).forEach((grp) => {
    const el = document.getElementById(_SETTINGS_GROUP_CONTAINERS[grp]);
    if (!el) return;
    const rows = grouped[grp] || [];
    el.innerHTML = rows.length
      ? rows.map(_renderSettingsField).join('')
      : `<div style="font-size:0.76rem; color:var(--muted);">No required fields in this group. Click <b>All Fields</b> to configure optional integrations.</div>`;
  });
}

function setSettingsFilterMode(mode) {
  _settingsFilterMode = mode === 'required' ? 'required' : 'all';
  _renderSettingsGroups();
}

function _populateTenantFields(tenant) {
  const brand = (tenant && tenant.brand) || {};
  const settlement = (tenant && tenant.settlement) || {};
  const setVal = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.value = String(v || '');
  };
  setVal('tenantAppName', brand.app_name);
  setVal('tenantOperatorName', brand.operator_name);
  setVal('tenantBankName', settlement.bank_name);
  setVal('tenantAccountHolder', settlement.account_holder);
  setVal('tenantAccountNumber', settlement.account_number);
  setVal('tenantSwift', settlement.swift);
  setVal('tenantJuicePhone', settlement.juice_phone);
  setVal('tenantCurrency', settlement.currency || 'MUR');
}

function markSettingClear(key) {
  _settingsClearQueue.add(key);
  const input = document.getElementById(`cfg_${key}`);
  if (input) {
    input.value = '';
    input.placeholder = 'Will be cleared on Save';
  }
  _setSettingsStatus(`Marked ${key} for clearing. Click Save Settings to apply.`, false);
}

function openSettingsWorkspace(btn) {
  showWorkspace('ws-settings', btn);
}

async function loadSettingsWorkspace() {
  _settingsClearQueue = new Set();
  _setSettingsStatus('Loading settings & preflight checks...', false);
  try {
    const [rSet, rPf] = await Promise.all([
      fetch('/api/system/settings'),
      fetch('/api/system/preflight'),
    ]);
    const d = await rSet.json();
    if (!rSet.ok || !d.ok) {
      _setSettingsStatus(d.detail || 'Failed to load settings.', true);
      return;
    }
    const pf = rPf.ok ? await rPf.json() : null;
    if (pf && pf.ok) {
      _settingsPreflightCache = pf;
      _settingsGuidesCache = pf.guides || { software: {}, keys: {} };
      _renderPreflightPanel(pf);
    }
    _settingsFieldsCache = d.fields || [];
    const hasOwner = Boolean(d.tenant && d.tenant.brand && String(d.tenant.brand.operator_name || '').trim());
    if (!hasOwner && _settingsFilterMode === 'all' && !window._settingsFilterChosen) {
      _settingsFilterMode = 'required';
    }
    _renderSettingsGroups();
    _populateTenantFields(d.tenant || {});
    const setCount = _settingsFieldsCache.filter((f) => f.is_set).length;
    _setSettingsStatus(`Loaded ${_settingsFieldsCache.length} fields (${setCount} configured).`, false);
  } catch (err) {
    _setSettingsStatus(`Error loading settings: ${err.message || err}`, true);
  }
}

async function saveSettingsWorkspace() {
  window._settingsFilterChosen = true;
  const updates = {};
  document.querySelectorAll('[data-cfg-key]').forEach((el) => {
    const key = el.getAttribute('data-cfg-key');
    const isSecret = el.getAttribute('data-cfg-secret') === '1';
    const val = (el.value || '').trim();
    if (isSecret && !val) return;
    updates[key] = val;
  });
  const getVal = (id) => (document.getElementById(id)?.value || '').trim();
  const tenant = {
    brand: {
      app_name: getVal('tenantAppName') || 'aiDeven',
      operator_name: getVal('tenantOperatorName'),
    },
    settlement: {
      bank_name: getVal('tenantBankName'),
      account_holder: getVal('tenantAccountHolder'),
      account_number: getVal('tenantAccountNumber'),
      swift: getVal('tenantSwift'),
      juice_phone: getVal('tenantJuicePhone'),
      currency: getVal('tenantCurrency') || 'MUR',
    },
  };
  _setSettingsStatus('Saving settings...', false);
  try {
    const r = await fetch('/api/system/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        updates,
        clear_keys: Array.from(_settingsClearQueue),
        tenant,
      }),
    });
    const d = await r.json();
    if (!r.ok || !d.ok) {
      _setSettingsStatus(d.detail || 'Validation failed.', true);
      return;
    }
    const n = (d.updated_keys || []).length;
    await loadSettingsWorkspace();
    _setSettingsStatus(`Saved (${n} env key(s) updated + tenant config).`, false);
    if (typeof showToast === 'function') showToast('Settings saved securely.', 'success');
  } catch (err) {
    _setSettingsStatus(`Save failed: ${err.message || err}`, true);
  }
}

async function copyRedactedDiagnostics() {
  const payload = {
    generated_at: new Date().toISOString(),
    preflight: _settingsPreflightCache ? { summary: _settingsPreflightCache.summary, checks: _settingsPreflightCache.checks } : null,
    configured_keys: _settingsFieldsCache.filter((f) => f.is_set).map((f) => f.key),
  };
  const txt = JSON.stringify(payload, null, 2);
  try {
    await navigator.clipboard.writeText(txt);
    _setSettingsStatus('Redacted diagnostics copied (zero secrets included).', false);
  } catch (_) {
    const out = document.getElementById('settingsValidationOut');
    if (out) {
      out.style.display = 'block';
      out.innerHTML = `<pre class="mono" style="margin:0; max-height:220px; overflow:auto; padding:8px; background:var(--bg-well); border:1px solid var(--border); border-radius:6px;">${_escapeAttr(txt)}</pre>`;
    }
  }
}

async function validateSettingsProviders() {
  const out = document.getElementById('settingsValidationOut');
  if (!out) return;
  out.style.display = 'block';
  out.textContent = 'Testing configured providers...';
  try {
    const r = await fetch('/api/system/providers/validate');
    const d = await r.json();
    out.innerHTML = `<pre class="mono" style="margin:0; max-height:220px; overflow:auto; padding:8px; background:var(--bg-well); border:1px solid var(--border); border-radius:6px;">${_escapeAttr(JSON.stringify(d, null, 2))}</pre>`;
  } catch (err) {
    out.textContent = `Validation failed: ${err.message || err}`;
  }
}
