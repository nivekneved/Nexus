/**
 * Settings, API Keys & Tokens Workspace (#ws-settings).
 * Never stores or displays raw secrets returned from the server.
 */
let _settingsClearQueue = new Set();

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
    </div>
  `;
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

async function openSettingsWorkspace(btn) {
  showWorkspace('ws-settings', btn);
  await loadSettingsWorkspace();
}

async function loadSettingsWorkspace() {
  _settingsClearQueue = new Set();
  _setSettingsStatus('Loading settings...', false);
  try {
    const r = await fetch('/api/system/settings');
    const d = await r.json();
    if (!r.ok || !d.ok) {
      _setSettingsStatus(d.detail || 'Failed to load settings.', true);
      return;
    }
    const grouped = { runtime: [], ai_keys: [], email_comms: [], platforms: [] };
    (d.fields || []).forEach((f) => {
      if (grouped[f.group]) grouped[f.group].push(f);
    });
    Object.keys(_SETTINGS_GROUP_CONTAINERS).forEach((grp) => {
      const el = document.getElementById(_SETTINGS_GROUP_CONTAINERS[grp]);
      if (el) el.innerHTML = (grouped[grp] || []).map(_renderSettingsField).join('');
    });
    _populateTenantFields(d.tenant || {});
    _setSettingsStatus(`Loaded ${(d.fields || []).length} settings fields.`, false);
  } catch (err) {
    _setSettingsStatus(`Error loading settings: ${err.message || err}`, true);
  }
}

async function saveSettingsWorkspace() {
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
