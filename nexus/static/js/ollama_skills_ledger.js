async function loadLocalOllamaModels() {
  if (typeof loadAiModeSelector === 'function') loadAiModeSelector();
  const sel = document.getElementById('partnerModelSelect');
  if (!sel) return;
  try {
    const d = await apiGetCached('/api/copilot/models', 30000);
    if (!d.ok) return;
    const models = Array.isArray(d.models) ? d.models : [];
    const saved = localStorage.getItem('selectedOllamaModel') || d.selected_model || '';
    sel.innerHTML = `<option value="">Auto (Best Local)</option>` + models.map(m =>
      `<option value="${escHtml(m.id)}">${escHtml(m.label)}</option>`
    ).join('');
    if (saved && models.some(m => m.id === saved)) {
      sel.value = saved;
      await fetch('/api/copilot/models/select', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: saved }),
      });
    }
  } catch (_) {}
}

async function selectLocalOllamaModel(modelId) {
  try { localStorage.setItem('selectedOllamaModel', modelId || ''); } catch (_) {}
  try {
    const r = await fetch('/api/copilot/models/select', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: modelId || '' }),
    });
    const d = await r.json();
    if (d.ok) {
      showToast(`🧠 Active local model: ${d.label || d.selected_model}`, 'success');
    }
  } catch (e) {
    showToast('❌ Failed to switch model: ' + e.message, 'error');
  }
}

function initCollapsibleCards() {
  const cards = document.querySelectorAll('section[id^="ws-"] .card');
  let idx = 0;
  cards.forEach(card => {
    if (card.dataset.collapseWired === '1') return;
    const children = Array.from(card.children);
    if (children.length < 2) return;

    const head = children[0];
    const wsId = card.closest('section[id^="ws-"]')?.id || 'ws';
    if (card.id === 'finDocPreviewSheet' || head.tagName === 'BUTTON' || head.tagName === 'PRE') return;
    if (wsId === 'ws-executive-briefing' && card.closest('.kpi-grid, .grid-4')) return;
    const isKpiStat = head.style && head.style.textTransform === 'uppercase' && children.length <= 3 && (card.textContent || '').length < 180;
    if (isKpiStat) return;

    card.dataset.collapseWired = '1';
    idx += 1;
    const storageKey = `aideven_collapse_${wsId}_${idx}`;

    const bodyWrap = document.createElement('div');
    children.slice(1).forEach(ch => bodyWrap.appendChild(ch));
    card.appendChild(bodyWrap);

    head.classList.add('auto-collapse-head');
    const icon = document.createElement('span');
    icon.className = 'auto-collapse-icon';
    head.appendChild(icon);

    const setCollapsed = (collapsed) => {
      bodyWrap.style.display = collapsed ? 'none' : '';
      icon.textContent = collapsed ? '▶' : '▼';
      head.style.marginBottom = collapsed ? '0' : '';
      try { localStorage.setItem(storageKey, collapsed ? '1' : '0'); } catch (_) {}
    };

    let initialCollapsed = false;
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved === '1') initialCollapsed = true;
      else if (saved === '0') initialCollapsed = false;
    } catch (_) {}
    setCollapsed(initialCollapsed);

    head.addEventListener('click', (e) => {
      if (e.target && e.target.closest('button, a, input, select')) return;
      setCollapsed(bodyWrap.style.display !== 'none');
    });
  });
}

async function loadVerifiedTransactionsTable() {
  const tbody = document.getElementById('stage12LedgerTableBody');
  if (!tbody) return;
  try {
    const d = await apiGetCached('/api/transactions/list', 10000);
    const rows = (d && d.ok && Array.isArray(d.transactions)) ? d.transactions : [];
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="padding:20px; text-align:center; color:var(--muted);">No transactions recorded yet. Use '➕ Add New Verified Transaction with Date' above to record real payments.</td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map((tx, idx) => {
      const ref = escHtml(tx.tx_ref || `TX-${tx.id}`);
      const client = escHtml(tx.client_name || 'Client');
      const desc = escHtml(tx.description || '');
      const dateStr = escHtml(tx.tx_date || '');
      const amt = `Rs ${Number(tx.amount_mur || 0).toLocaleString()} MUR`;
      const prov = escHtml(tx.provider || 'MCB');
      return `
        <tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
          <td style="padding:8px 6px; text-align:center;"><input type="checkbox" class="tx-cb" /></td>
          <td style="padding:8px 6px; color:var(--muted);" class="mono">${idx + 1}</td>
          <td style="padding:8px 10px;" class="mono">${ref}</td>
          <td style="padding:8px 10px;">
            <div style="font-weight:700; color:var(--text);">${client}</div>
            <div style="font-size:0.74rem; color:var(--muted);">${desc}${dateStr ? ' · ' + dateStr : ''}</div>
          </td>
          <td style="padding:8px 10px; font-weight:700; color:var(--emerald); text-align:right; font-variant-numeric:tabular-nums;" class="mono">${amt}</td>
          <td style="padding:8px 10px;" class="mono">${prov}</td>
          <td style="padding:8px 10px; text-align:right;"><span class="badge" style="background:var(--emerald-soft); color:var(--emerald);">VERIFIED</span></td>
        </tr>
      `;
    }).join('');
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="7" style="padding:16px; color:#ff6b6b;">Error loading ledger: ${escHtml(e.message)}</td></tr>`;
  }
}

// ---------------------------------------------------------------------------
// ALL 34 SKILLS HUB
// ---------------------------------------------------------------------------
let _cachedSkillsHub = {};

async function loadSkillsHubWorkspace() {
  const grid = document.getElementById('skillsHubGrid');
  const cnt = document.getElementById('skillsHubCount');
  if (!grid) return;
  grid.innerHTML = '<div style="color:var(--muted); padding:12px;">Loading all registered skills...</div>';
  loadAddonsHubPanel();
  try {
    const d = await apiGetCached('/api/copilot/skills', 60000);
    if (!d.ok) throw new Error('Failed to load skills');
    _cachedSkillsHub = d.skills || {};
    if (cnt) cnt.textContent = String(Object.keys(_cachedSkillsHub).length);
    filterSkillsHub();
  } catch (e) {
    grid.innerHTML = `<div style="color:#ff6b6b; padding:12px;">Error: ${escHtml(e.message)}</div>`;
  }
}

function toggleSkillsHubGrid(forceCollapsed) {
  const grid = document.getElementById('skillsHubGrid');
  const icon = document.getElementById('skillsHubToggleIcon');
  if (!grid) return;
  const shouldCollapse = typeof forceCollapsed === 'boolean'
    ? forceCollapsed
    : grid.style.display !== 'none';
  grid.style.display = shouldCollapse ? 'none' : 'grid';
  if (icon) icon.textContent = shouldCollapse ? '▶' : '▼';
  try { localStorage.setItem('skillsHubGridCollapsed', shouldCollapse ? '1' : '0'); } catch (_) {}
}

const SKILL_CATEGORIES = {
  rapid_cashflow_hunter: { key: 'revenue', label: '💰 Revenue & Growth' },
  financial_invoice_pack: { key: 'revenue', label: '💰 Revenue & Growth' },
  payment_gateway: { key: 'revenue', label: '💰 Revenue & Growth' },
  revenue_engine: { key: 'revenue', label: '💰 Revenue & Growth' },
  digital_ip_monetizer: { key: 'revenue', label: '💰 Revenue & Growth' },
  content_studio: { key: 'revenue', label: '💰 Revenue & Growth' },
  'ebook-sales-funnel-engine': { key: 'revenue', label: '💰 Revenue & Growth' },
  'tiktok-viral-video-factory': { key: 'revenue', label: '💰 Revenue & Growth' },
  osint: { key: 'intel', label: '📡 Intelligence & Ops' },
  target_intelligence: { key: 'intel', label: '📡 Intelligence & Ops' },
  deep_linkedin_scraper: { key: 'intel', label: '📡 Intelligence & Ops' },
  travellounge: { key: 'intel', label: '📡 Intelligence & Ops' },
  travellounge_dev: { key: 'intel', label: '📡 Intelligence & Ops' },
  job_application_desk: { key: 'intel', label: '📡 Intelligence & Ops' },
  local_quant_lab: { key: 'intel', label: '📡 Intelligence & Ops' },
  bandwidth_guardian: { key: 'security', label: '🛡️ Security & Core' },
  email_deliverability_shield: { key: 'security', label: '🛡️ Security & Core' },
  dpa2017_security_auditor: { key: 'security', label: '🛡️ Security & Core' },
  code_quality_guardian: { key: 'security', label: '🛡️ Security & Core' },
  kreol_morisien: { key: 'security', label: '🛡️ Security & Core' },
  human_operating_manual: { key: 'security', label: '🛡️ Security & Core' },
};

let _skillsHubCategory = 'ALL';

function setSkillsHubCategory(cat, btnEl) {
  _skillsHubCategory = cat || 'ALL';
  const bar = document.getElementById('skillsHubCatBar');
  if (bar) {
    bar.querySelectorAll('.chip').forEach(b => b.classList.remove('active'));
    if (btnEl) btnEl.classList.add('active');
  }
  filterSkillsHub();
}

function filterSkillsHub() {
  const grid = document.getElementById('skillsHubGrid');
  if (!grid) return;
  const q = (document.getElementById('skillsHubSearch')?.value || '').trim().toLowerCase();
  const entries = Object.values(_cachedSkillsHub).filter(sk => {
    const meta = SKILL_CATEGORIES[sk.name] || { key: 'security', label: '🛡️ Security & Core' };
    if (_skillsHubCategory !== 'ALL' && meta.key !== _skillsHubCategory) return false;
    if (!q) return true;
    const toolsStr = Object.keys(sk.tools || {}).join(' ').toLowerCase();
    return sk.name.toLowerCase().includes(q) || (sk.summary || '').toLowerCase().includes(q) || toolsStr.includes(q) || meta.label.toLowerCase().includes(q);
  });
  grid.innerHTML = entries.map(sk => {
    const safeSkill = escHtml(sk.name);
    const meta = SKILL_CATEGORIES[sk.name] || { key: 'security', label: '🛡️ Security & Core' };
    const toolBtns = Object.entries(sk.tools || {}).map(([tName, tMeta]) => {
      const hasReq = (tMeta.parameters || []).some(p => p.required);
      const safeTool = escHtml(tName);
      return `<button class="btn-primary" style="background:rgba(46,213,115,0.14); color:var(--emerald); border:1px solid rgba(46,213,115,0.35); padding:4px 9px; font-size:0.72rem;" title="${escHtml(tMeta.doc || tName)}" onclick="event.stopPropagation(); runHubSkillTool('${safeSkill}','${safeTool}',${hasReq})">▶ ${safeTool}</button>`;
    }).join('');
    return `
      <div class="card" style="padding:14px; display:flex; flex-direction:column; gap:8px; cursor:pointer;" title="Click to open full detail page for ${safeSkill}" onclick="openSkillDetailWorkspace('${safeSkill}')">
        <div class="mono auto-collapse-head" style="font-weight:700; color:var(--accent); font-size:0.86rem;" onclick="event.stopPropagation(); const b=this.nextElementSibling; const i=this.querySelector('.auto-collapse-icon'); const hide=b.style.display!=='none'; b.style.display=hide?'none':'flex'; if(i) i.textContent=hide?'▶':'▼';">
          <span>${safeSkill}</span>
          <span style="display:flex; align-items:center; gap:6px;"><span class="badge" style="font-size:0.65rem; background:var(--accent-soft); color:var(--accent);">${escHtml(meta.label)}</span><span class="auto-collapse-icon">▼</span></span>
        </div>
        <div style="display:flex; flex-direction:column; gap:6px; flex:1;">
          <div style="font-size:0.75rem; color:var(--text); line-height:1.4;"><strong style="color:var(--accent);">What:</strong> ${escHtml(sk.description || sk.summary || '')}</div>
          ${sk.why ? `<div style="font-size:0.73rem; color:var(--muted); line-height:1.4;"><strong style="color:var(--gold);">Why:</strong> ${escHtml(sk.why)}</div>` : ''}
          <div style="display:flex; flex-wrap:wrap; gap:6px; margin-top:auto; padding-top:4px;">${toolBtns}</div>
        </div>
      </div>
    `;
  }).join('') || '<div style="color:var(--muted); padding:12px;">No matching skills.</div>';
}

window._skillDetailState = {
  name: '',
  skill: null,
  selectedTool: '',
  sortCol: 'idx',
  sortAsc: true,
  checked: {},
};

async function openSkillDetailWorkspace(skillName, skipShow) {
  if (!skillName) return;
  try { localStorage.setItem('activeSkillDetail', skillName); } catch (_) {}
  if (!skipShow) showWorkspace('ws-skill-detail');
  const titleEl = document.getElementById('skillDetailTitle');
  const slugEl = document.getElementById('skillDetailSlug');
  const pathEl = document.getElementById('skillDetailDocPath');
  const whatEl = document.getElementById('skillDetailWhat');
  const whyEl = document.getElementById('skillDetailWhy');
  const mdEl = document.getElementById('skillDetailMarkdown');
  const outEl = document.getElementById('skillDetailOutput');
  if (titleEl) titleEl.textContent = skillName;
  if (mdEl) mdEl.textContent = 'Loading skill details...';
  try {
    const r = await fetch(`/api/copilot/skills/${encodeURIComponent(skillName)}`);
    const d = await r.json();
    if (!r.ok || !d.ok) throw new Error(d.detail || 'Failed to load skill detail');
    const sk = d.skill;
    window._skillDetailState.name = sk.name;
    window._skillDetailState.skill = sk;
    window._skillDetailState.checked = {};
    if (titleEl) titleEl.textContent = sk.summary || sk.name;
    if (slugEl) slugEl.textContent = `SKILL: ${sk.name}`;
    if (pathEl) pathEl.textContent = sk.doc_path || '';
    if (whatEl) whatEl.textContent = sk.description || sk.summary || '';
    if (whyEl) whyEl.textContent = sk.why || 'Automates repeatable work inside aiDeven.';
    if (mdEl) mdEl.textContent = sk.doc_markdown || '(No SKILL.md found)';
    const searchEl = document.getElementById('skillDetailToolSearch');
    if (searchEl) {
      const savedSearch = localStorage.getItem(`skillDetailSearch:${sk.name}`) || '';
      searchEl.value = savedSearch;
      searchEl.oninput = () => {
        try { localStorage.setItem(`skillDetailSearch:${sk.name}`, searchEl.value); } catch (_) {}
        renderSkillDetailToolsTable();
      };
    }
    const toolNames = Object.keys(sk.tools || {});
    const countEl = document.getElementById('skillDetailToolsCount');
    if (countEl) countEl.textContent = String(toolNames.length);
    renderSkillDetailToolsTable();
    const savedTool = localStorage.getItem(`skillDetailActiveTool:${sk.name}`);
    const firstTool = (savedTool && sk.tools[savedTool]) ? savedTool : (toolNames[0] || '');
    if (firstTool) selectSkillDetailTool(firstTool);
    else if (outEl) outEl.textContent = 'No registered tools found for this skill.';
  } catch (e) {
    if (mdEl) mdEl.textContent = 'Error: ' + e.message;
    showToast(`❌ ${e.message}`, 'error');
  }
}

function sortSkillDetailTools(col) {
  const st = window._skillDetailState;
  if (st.sortCol === col) st.sortAsc = !st.sortAsc;
  else { st.sortCol = col; st.sortAsc = true; }
  renderSkillDetailToolsTable();
}

function toggleSkillDetailSelectAll(checked) {
  const st = window._skillDetailState;
  const tools = Object.keys(st.skill?.tools || {});
  tools.forEach(t => { st.checked[t] = !!checked; });
  renderSkillDetailToolsTable();
}

function renderSkillDetailToolsTable() {
  const tbody = document.getElementById('skillDetailToolsBody');
  const countEl = document.getElementById('skillDetailToolsFilteredCount');
  if (!tbody) return;
  const st = window._skillDetailState;
  const toolsObj = st.skill?.tools || {};
  const q = (document.getElementById('skillDetailToolSearch')?.value || '').trim().toLowerCase();
  let rows = Object.entries(toolsObj).map(([name, meta], idx) => {
    const paramsStr = (meta.parameters || []).map(p => `${p.name}${p.required ? '*' : ''}`).join(', ');
    return { idx: idx + 1, name, doc: meta.doc || '', params: paramsStr || '(none)', meta };
  });
  if (q) {
    rows = rows.filter(r =>
      r.name.toLowerCase().includes(q) ||
      r.doc.toLowerCase().includes(q) ||
      r.params.toLowerCase().includes(q)
    );
  }
  rows.sort((a, b) => {
    const av = a[st.sortCol];
    const bv = b[st.sortCol];
    if (typeof av === 'number' && typeof bv === 'number') return st.sortAsc ? av - bv : bv - av;
    return st.sortAsc
      ? String(av).localeCompare(String(bv))
      : String(bv).localeCompare(String(av));
  });
  if (countEl) countEl.textContent = `${rows.length} shown`;
  tbody.innerHTML = rows.map(r => {
    const safeTool = escHtml(r.name);
    const isChecked = !!st.checked[r.name];
    return `
      <tr style="cursor:pointer;" onclick="selectSkillDetailTool('${safeTool}')">
        <td onclick="event.stopPropagation();"><input type="checkbox" ${isChecked ? 'checked' : ''} onchange="window._skillDetailState.checked['${safeTool}']=this.checked;" /></td>
        <td class="mono">${r.idx}</td>
        <td class="mono" style="color:var(--accent); font-weight:700;">${safeTool}</td>
        <td style="font-size:0.8rem;">${escHtml(r.doc)}</td>
        <td class="mono" style="font-size:0.75rem; color:var(--muted);">${escHtml(r.params)}</td>
        <td onclick="event.stopPropagation();">
          <button class="btn-primary" style="background:rgba(46,213,115,0.14); color:var(--emerald); border:1px solid rgba(46,213,115,0.35); padding:4px 9px; font-size:0.72rem;" onclick="selectSkillDetailTool('${safeTool}', true)">▶ Run</button>
        </td>
      </tr>
    `;
  }).join('') || '<tr><td colspan="6" style="text-align:center; color:var(--muted); padding:14px;">No matching tools.</td></tr>';
}

function selectSkillDetailTool(toolName, autoRunIfNoReq) {
  const st = window._skillDetailState;
  const meta = st.skill?.tools?.[toolName];
  if (!meta) return;
  st.selectedTool = toolName;
  try { localStorage.setItem(`skillDetailActiveTool:${st.name}`, toolName); } catch (_) {}
  const activeEl = document.getElementById('skillDetailActiveTool');
  const runBtn = document.getElementById('skillDetailRunBtn');
  const formEl = document.getElementById('skillDetailParamForm');
  if (activeEl) activeEl.textContent = `${st.name}.${toolName}`;
  if (runBtn) runBtn.style.display = 'inline-block';
  const params = meta.parameters || [];
  if (formEl) {
    if (!params.length) {
      formEl.innerHTML = '<div style="font-size:0.8rem; color:var(--muted);">No parameters required. Click ▶ Run Selected Tool.</div>';
    } else {
      formEl.innerHTML = params.map(p => {
        const lsKey = `skillParam:${st.name}:${toolName}:${p.name}`;
        let savedVal = p.default || '';
        try {
          const v = localStorage.getItem(lsKey);
          if (v !== null) savedVal = v;
        } catch (_) {}
        return `
          <div>
            <label class="mono" style="font-size:0.72rem; color:var(--muted);">${escHtml(p.name)}${p.required ? ' *' : ''}</label>
            <input id="sdParam_${escHtml(p.name)}" data-param="${escHtml(p.name)}" class="field-input" style="font-size:0.82rem; margin-top:4px;" value="${escHtml(savedVal)}" placeholder="${escHtml(p.default || p.type || p.name)}" oninput="try{localStorage.setItem('${escHtml(lsKey)}', this.value);}catch(_){}" />
          </div>
        `;
      }).join('');
    }
  }
  if (autoRunIfNoReq && !params.some(p => p.required)) {
    executeSkillDetailTool();
  }
}

function _collectSkillToolArgs(meta) {
  const args = {};
  (meta?.parameters || []).forEach(p => {
    const el = document.getElementById(`sdParam_${p.name}`);
    if (!el) return;
    const raw = el.value;
    if (raw === '' && !p.required) return;
    if (/^\s*[\[{]/.test(raw) || raw === 'true' || raw === 'false' || (/^-?\d+(\.\d+)?$/.test(raw) && p.type && /int|float|bool/i.test(p.type))) {
      try { args[p.name] = JSON.parse(raw); return; } catch (_) {}
    }
    args[p.name] = raw;
  });
  return args;
}

async function executeSkillDetailTool() {
  const st = window._skillDetailState;
  const toolName = st.selectedTool;
  if (!st.name || !toolName) return;
  const args = _collectSkillToolArgs(st.skill?.tools?.[toolName]);
  const outEl = document.getElementById('skillDetailOutput');
  if (outEl) outEl.textContent = `Running ${st.name}.${toolName}...`;
  try {
    const r = await fetch(`/api/copilot/run/${encodeURIComponent(st.name)}/${encodeURIComponent(toolName)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ args }),
    });
    const d = await r.json();
    if (outEl) outEl.textContent = JSON.stringify(d, null, 2);
    showToast(r.ok ? `✅ Ran ${st.name}.${toolName}` : `❌ ${st.name}.${toolName} failed`, r.ok ? 'success' : 'error');
  } catch (e) {
    if (outEl) outEl.textContent = 'Error: ' + e.message;
  }
}

async function runHubSkillTool(skillName, toolName, hasRequired) {
  const out = document.getElementById('skillsHubOutput');
  let args = {};
  if (hasRequired) {
    const raw = prompt(`Enter JSON args for ${skillName}.${toolName} (e.g. {"query":"test"}):`, '{}');
    if (raw === null) return;
    try { args = JSON.parse(raw || '{}'); } catch (e) { showToast('❌ Invalid JSON args', 'error'); return; }
  }
  if (out) out.textContent = `Running ${skillName}.${toolName}...`;
  try {
    const r = await fetch(`/api/copilot/run/${encodeURIComponent(skillName)}/${encodeURIComponent(toolName)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ args }),
    });
    const d = await r.json();
    if (out) out.textContent = JSON.stringify(d, null, 2);
    showToast(r.ok ? `✅ Ran ${skillName}.${toolName}` : `❌ ${skillName}.${toolName} blocked/failed`, r.ok ? 'success' : 'error');
  } catch (e) {
    if (out) out.textContent = 'Error: ' + e.message;
  }
}

function _buildPcdCrmAndDocsHtml(d) {
  const docsHtml = (d.financial_documents || []).map(doc => `
    <div style="padding:6px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:0.8rem;">
      <strong class="mono">${escHtml(doc.doc_number || '')}</strong> · ${escHtml(doc.doc_type || '')} · Rs ${Number(doc.total_mur || 0).toLocaleString()} MUR · <span class="mono">${escHtml(doc.status || '')}</span>
    </div>
  `).join('') || '<div style="color:var(--muted); font-size:0.8rem;">No quotes or invoices in financial_documents yet.</div>';

  const crmHtml = (d.crm_entities || []).map(e => `
    <div style="padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:0.8rem;">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
        <div><strong>${escHtml(e.legal_name || '')}</strong> · <span class="mono">${escHtml(e.district || '')}</span></div>
        <button type="button" class="chip" style="background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.68rem;" onclick="openClientDatasheetPage(${Number(e.id)})">✏️ Edit CRM</button>
      </div>
      <div class="mono" style="color:var(--muted); font-size:0.74rem;">Domains: ${escHtml(e.domains || '—')} · Emails: ${escHtml(e.emails || '—')} · Phones: ${escHtml(e.phones || '—')}</div>
    </div>
  `).join('') || '<div style="color:var(--muted); font-size:0.8rem;">No matching CRM/OSINT entity record. <button type="button" class="chip" style="margin-top:6px; background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.7rem;" onclick="pcdToggleEditClientForm(true)">✏️ Edit Client Name / Details</button></div>';
  return { docsHtml, crmHtml };
}

function _buildPcdStatusStripHtml(d, pp, crmHtml, ctaHref, siteStatusBadge, termsTitleLine) {
  return `
    <div style="display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px;">
      <div class="card" style="padding:14px 16px;">
        <div class="mono" style="font-size:0.7rem; color:var(--accent); letter-spacing:0.06em; margin-bottom:6px;">1 · CRM / OSINT ENTITY DATA</div>
        ${crmHtml}
      </div>
      <div class="card" style="padding:14px 16px;">
        <div class="mono" style="font-size:0.7rem; color:var(--muted); letter-spacing:0.06em;">2 · CURRENT STATUS</div>
        <div style="font-size:0.98rem; margin-top:4px;">${siteStatusBadge}</div>
        <div class="mono" style="font-size:0.76rem; color:var(--muted); margin-top:4px;">${escHtml((d.site && d.site.domain) || pp.domain || pp.type || '')}</div>
        <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:10px;">
          ${ctaHref ? `<a href="${safeUrl(ctaHref)}" target="_blank" class="chip" style="background:var(--accent); color:#090a0f; text-decoration:none; font-weight:700; font-size:0.72rem; padding:4px 10px;">Visit Portal ↗</a>` : ''}
          ${d.site ? `<button class="chip" style="background:rgba(56,189,248,0.15); color:#38bdf8; border:1px solid rgba(56,189,248,0.35); font-size:0.72rem; padding:4px 10px; cursor:pointer;" onclick="showWorkspace('ws-site-monitor')">Site Monitor ↗</button>` : ''}
        </div>
      </div>
      <div class="card" style="padding:14px 16px;">
        <div class="mono" style="font-size:0.7rem; color:var(--gold); letter-spacing:0.06em;">3 · COMMERCIAL TERMS &amp; BALANCE</div>
        <div style="font-size:1.02rem; font-weight:700; color:var(--emerald); margin-top:4px;" class="mono">Paid: Rs ${Number(d.total_paid_mur || 0).toLocaleString()} / Rs ${Number(d.total_contract_mur || d.total_paid_mur || 0).toLocaleString()} MUR</div>
        <div class="mono" style="font-size:0.78rem; font-weight:700; color:${Number(d.balance_left_mur || 0) > 0 ? 'var(--gold)' : 'var(--emerald)'}; margin-top:3px;">Balance Left: Rs ${Number(d.balance_left_mur || 0).toLocaleString()} MUR${Number(d.balance_left_mur || 0) === 0 ? ' (Settled)' : ''}</div>
        <div class="mono" style="font-size:0.72rem; color:var(--muted); margin-top:4px;">${(d.transactions || []).length} verified payments · ${escHtml(termsTitleLine)}</div>
      </div>
    </div>`;
}

function _buildPcdProposalsHtml(d, productId) {
  const proposals = Array.isArray(d.growth_proposals) ? d.growth_proposals : [];
  return `
    <div class="card" style="padding:16px;">
      <div class="mono" style="font-size:0.78rem; font-weight:700; color:var(--accent); margin-bottom:10px;">💡 PROPOSED GROWTH &amp; ${productId === 'ennrevennsourir' ? 'DONATION' : 'REVENUE'} UPGRADES</div>
      <div style="display:grid; gap:8px;">
        ${proposals.map(pr => `
          <div style="background:rgba(0,0,0,0.24); border:1px solid var(--border); border-radius:8px; padding:9px 11px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:6px; margin-bottom:3px;">
              <strong style="font-size:0.82rem; color:#fff;">${escHtml(pr.title || '')}</strong>
              ${pr.impact ? `<span class="mono" style="font-size:0.65rem; color:var(--gold); white-space:nowrap; border:1px solid rgba(236,204,104,0.35); padding:1px 6px; border-radius:999px;">${escHtml(pr.impact)}</span>` : ''}
            </div>
            <div style="font-size:0.77rem; color:var(--muted); line-height:1.42;">${escHtml(pr.detail || '')}</div>
          </div>
        `).join('') || '<div style="color:var(--muted); font-size:0.8rem;">No proposals generated yet.</div>'}
      </div>
    </div>`;
}

function _buildPcdNextPaymentHtml(np, npAmountTxt) {
  return `
    <div class="card" style="padding:14px 16px; border-color:rgba(46,213,115,0.35); display:flex; flex-direction:column; justify-content:space-between;">
      <div>
        <div class="mono" style="font-size:0.7rem; color:var(--emerald); letter-spacing:0.06em;">NEXT EXPECTED PAYMENT</div>
        <div style="font-size:1.15rem; font-weight:700; color:#fff; margin-top:6px;">${escHtml(np.expected_date || 'TBD')}</div>
        <div class="mono" style="font-size:1.02rem; font-weight:700; color:var(--emerald); margin-top:2px;">${escHtml(npAmountTxt)}</div>
        <div class="mono" style="font-size:0.72rem; color:var(--gold); margin-top:6px;">${escHtml(np.cadence || '')}</div>
      </div>
      ${np.note ? `<div style="font-size:0.76rem; color:var(--muted); margin-top:10px; padding-top:8px; border-top:1px solid var(--border); line-height:1.45;">${escHtml(np.note)}</div>` : ''}
    </div>`;
}

function _splitTopLevel(str, sep) {
  const out = []; let depth = 0, buf = '';
  for (let i = 0; i < str.length; i++) {
    const ch = str[i];
    if (ch === '(') depth++;
    else if (ch === ')' && depth > 0) depth--;
    if (ch === sep && depth === 0) { if (buf.trim()) out.push(buf.trim()); buf = ''; }
    else buf += ch;
  }
  if (buf.trim()) out.push(buf.trim());
  return out;
}

function _formatPcdStoryHtml(rawText) {
  const txt = String(rawText || '').trim().replace(/\bRemaining\s+(?=Year \d+ Scope Balance)/gi, 'Remaining ');
  if (!txt) return '';
  const chunks = txt
    .replace(/\s+(?=(?:Year \d+ Scope(?!\s+Balance)|Payment Timeline|Remaining Year \d+ Scope Balance|Delivered Milestones|\(\d+\)\s))/g, '\n')
    .split(/\n+/).map(s => s.trim()).filter(Boolean);
  const ulStyle = 'margin:4px 0 10px 18px; padding:0; list-style:disc; color:var(--text);';
  const liStyle = 'margin:0 0 4px; line-height:1.45;';
  const renderSection = (head, body, sep) => {
    const items = _splitTopLevel(body.replace(/\.$/, ''), sep);
    return `<div style="margin:0 0 10px;"><strong style="color:var(--gold);">${escHtml(head)}</strong>`
      + `<ul style="${ulStyle}">${items.map(it => `<li style="${liStyle}">${escHtml(it)}</li>`).join('')}</ul></div>`;
  };
  return chunks.map(line => {
    const mScope = line.match(/^(Year \d+ Scope(?!\s+Balance)[^:]*:)\s*(.+)$/i);
    if (mScope) return renderSection(mScope[1], mScope[2], ',');
    const mPay = line.match(/^(Payment Timeline[^:]*:)\s*(.+)$/i);
    if (mPay) return renderSection(mPay[1], mPay[2], ';');
    const mBul = line.match(/^(?:\(\d+\)|[-•])\s*(.+)$/);
    if (mBul) return `<ul style="${ulStyle} margin-top:0; margin-bottom:6px;"><li style="${liStyle}">${escHtml(mBul[1])}</li></ul>`;
    const escaped = escHtml(line).replace(/^([^:]{3,55}:)/, '<strong style="color:var(--gold);">$1</strong>');
    return `<p style="margin:0 0 8px;">${escaped}</p>`;
  }).join('');
}

function _buildPcdOverviewStoryHtml(d, pp, ds) {
  const overviewParas = (pp.pitch_en && String(pp.pitch_en).trim())
    ? _formatPcdStoryHtml(pp.pitch_en)
    : (Array.isArray(ds.overview_paragraphs) && ds.overview_paragraphs.length
        ? ds.overview_paragraphs.map(p => `<p style="margin:0 0 10px;">${escHtml(p)}</p>`).join('')
        : `<p style="margin:0;">${escHtml(pp.name || d.client || '')}</p>`);
  const stackChipsHtml = Array.isArray(ds.stack_chips) && ds.stack_chips.length
    ? `<div style="margin-top:12px; padding-top:10px; border-top:1px solid var(--border);">
         <div class="mono" style="font-size:0.74rem; color:var(--gold); margin-bottom:6px;">⚙️ ARCHITECTURE &amp; TECH STACK</div>
         ${ds.stack_description ? `<div style="font-size:0.8rem; color:var(--muted); margin-bottom:8px;">${escHtml(ds.stack_description)}</div>` : ''}
         <div style="display:flex; gap:6px; flex-wrap:wrap;">
           ${ds.stack_chips.map(ch => `<span class="mono" style="background:rgba(46,213,115,0.1); border:1px solid var(--accent); color:var(--accent); font-size:0.72rem; padding:2px 8px; border-radius:4px;">${escHtml(ch)}</span>`).join('')}
         </div>
       </div>`
    : '';
  return `
    <div class="card" style="padding:16px;">
      <div style="margin-bottom:8px;">
        ${ds.badge ? `<span class="mono" style="display:inline-block; background:rgba(236,204,104,0.15); color:var(--gold); border:1px solid var(--gold); font-size:0.68rem; padding:2px 8px; border-radius:999px; margin-bottom:6px;">${escHtml(ds.badge)}</span><br/>` : ''}
        <div style="font-weight:700; font-size:0.86rem; color:var(--gold);" class="mono">CLIENT OVERVIEW &amp; STORY</div>
        ${ds.subtitle ? `<div style="font-size:0.78rem; color:var(--muted); margin-top:2px;">${escHtml(ds.subtitle)}</div>` : ''}
      </div>
      <div style="font-size:0.84rem; color:var(--text); line-height:1.55;">${overviewParas}</div>
      ${stackChipsHtml}
    </div>`;
}

function _buildPcdTopSummaryHtml(d, pp, productId, crmHtml) {
  const ds = d.datasheet_parsed || {};
  const livePortalUrl = pp.domain ? (String(pp.domain).startsWith('http') ? pp.domain : `https://${pp.domain}`) : '';
  const ctaHref = ds.cta_href || livePortalUrl;
  const setupTxt = Number(pp.setup_fee_mur || 0) === 0 ? 'Rs 0 (FOC)' : `Rs ${Number(pp.setup_fee_mur).toLocaleString()} MUR`;
  const retainerTxt = Number(pp.retainer_mur || 0) > 0 ? `Rs ${Number(pp.retainer_mur).toLocaleString()} / mo` : 'Pay-As-You-Go';
  const buyoutTxt = Number(pp.buyout_mur || 0) === 0 ? 'Rs 0 (FOC)' : `Rs ${Number(pp.buyout_mur).toLocaleString()} MUR`;
  const termsTitleLine = `Setup: ${setupTxt} · Monthly SLA: ${retainerTxt} · Buyout: ${buyoutTxt}`;
  const np = d.next_payment || {};
  const npAmountTxt = Number(np.expected_amount_mur || 0) > 0 ? `Rs ${Number(np.expected_amount_mur).toLocaleString()} MUR` : 'Per-Request / Variable';
  const siteStatusBadge = d.site
    ? `<span class="mono" style="color:${d.site.status === 'active' ? 'var(--emerald)' : '#ff6b6b'}; font-weight:700;">● ${escHtml(String(d.site.status || '').toUpperCase())}</span> · HTTP ${escHtml(String(d.site.last_http_status || 0))} · ${escHtml(String(d.site.last_latency_ms || 0))}ms`
    : `<span class="mono" style="color:var(--emerald); font-weight:700;">● ${escHtml(pp.status || 'Online')}</span>`;
  return {
    statusStripHtml: _buildPcdStatusStripHtml(d, pp, crmHtml, ctaHref, siteStatusBadge, termsTitleLine),
    overviewStoryCardHtml: _buildPcdOverviewStoryHtml(d, pp, ds),
    proposalsCardHtml: _buildPcdProposalsHtml(d, productId),
    nextPaymentCardHtml: _buildPcdNextPaymentHtml(np, npAmountTxt),
  };
}

function _buildPcdChatBriefHtml(d) {
  const cb = d.chat_brief || {};
  const waList = cb.recent_whatsapp || [];
  const emList = cb.recent_emails || [];
  if (!waList.length && !emList.length) {
    return '<div style="font-size:0.8rem; color:var(--muted);">No synced WhatsApp or email interactions matched yet for this client. Use Unified Inbox → 🔄 Sync / Refresh WhatsApp to import direct chats.</div>';
  }
  const waHtml = waList.map(w => `
    <div style="padding:6px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:0.78rem;">
      <span class="mono" style="color:var(--emerald);">[WA · ${escHtml(w.iso_time || '')}]</span>
      <strong>${escHtml(w.sender_name || w.chat_name || '')}:</strong>
      <span style="color:var(--text);">${escHtml(w.body || '')}</span>
    </div>`).join('');
  const emHtml = emList.map(m => `
    <div style="padding:6px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:0.78rem;">
      <span class="mono" style="color:var(--gold);">[Email · ${escHtml(m.iso_time || '')}]</span>
      <strong>${escHtml(m.sender_label || m.client_email || '')}</strong> — ${escHtml(m.subject || '')}
    </div>`).join('');
  return waHtml + emHtml;
}

function _buildPcdHistoryResumeHtml(d) {
  const txs = d.transactions || [];
  const docs = d.financial_documents || [];
  const unpaid = docs.filter(x => String(x.doc_type || '').toLowerCase() === 'invoice' && !['paid', 'cancelled', 'void'].includes(String(x.status || '').toLowerCase()));
  const openQuotes = docs.filter(x => String(x.doc_type || '').toLowerCase() === 'quote' && !['converted', 'cancelled', 'rejected'].includes(String(x.status || '').toLowerCase()));
  const owedMur = unpaid.reduce((s, x) => s + Number(x.total_mur || 0), 0);
  const quotesMur = openQuotes.reduce((s, x) => s + Number(x.total_mur || 0), 0);
  const totalPaid = Number(d.total_paid_mur || 0);
  const bal = Number(d.balance_due_mur || owedMur || 0);
  const np = d.next_payment || {};
  const timeline = txs.slice(0, 8).map(t => `<li><span class="mono">${escHtml(t.tx_date || '')}</span> — <strong>Rs ${Number(t.amount_mur || 0).toLocaleString()} MUR</strong> (${escHtml(t.description || t.provider || '')})</li>`).join('') || '<li>No recorded payments yet.</li>';
  return `
    <div class="card" style="padding:16px; border-color:var(--accent); background:rgba(56,189,248,0.05);">
      <div class="flex-row-between" style="margin-bottom:10px;">
        <div class="mono" style="font-weight:700; color:var(--accent);">📋 EXECUTIVE RESUME — ${escHtml(d.client || '')}</div>
        <button type="button" class="chip" onclick="togglePcdHistoryResume(false)">Hide</button>
      </div>
      <div style="display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin-bottom:12px;">
        <div><div class="muted-note">TOTAL PAID TO DATE</div><strong style="color:var(--emerald);">Rs ${totalPaid.toLocaleString()} MUR</strong> (${txs.length} tx)</div>
        <div><div class="muted-note">WHAT CLIENT OWES TODAY</div><strong style="color:${bal > 0 ? 'var(--amber)' : 'var(--emerald)'};">Rs ${bal.toLocaleString()} MUR</strong> (${unpaid.length} unpaid inv · ${openQuotes.length} open quote = Rs ${quotesMur.toLocaleString()})</div>
        <div><div class="muted-note">WHEN WE EXPECT PAYMENT</div><strong style="color:var(--gold);">${escHtml(np.expected_date || 'TBD')}</strong> · Rs ${Number(np.expected_amount_mur || 0).toLocaleString()} MUR (${escHtml(np.cadence || 'On delivery / SLA')})</div>
      </div>
      <div style="font-size:0.82rem;"><strong>Payment &amp; Milestone History:</strong><ul style="margin:6px 0 0 18px; padding:0;">${timeline}</ul></div>
      ${np.note ? `<div class="muted-note" style="margin-top:8px;"><strong>Forecast Note:</strong> ${escHtml(np.note)}</div>` : ''}
    </div>`;
}

function togglePcdHistoryResume(forceOpen) {
  const box = document.getElementById('pcdHistoryResumeBox');
  const d = window._pcdLastDossier;
  if (!box || !d) return;
  const show = typeof forceOpen === 'boolean' ? forceOpen : box.style.display === 'none';
  if (show) {
    box.innerHTML = _buildPcdHistoryResumeHtml(d);
    box.style.display = 'block';
  } else {
    box.style.display = 'none';
  }
}

async function runPcdLiveDiagnose() {
  const pid = window._pcdState?.productId;
  const box = document.getElementById('pcdHistoryResumeBox');
  if (!pid || !box) return;
  box.style.display = 'block';
  box.innerHTML = '<div class="card" style="padding:14px; color:var(--muted);">🔄 Running live HTTP, SSL &amp; DNS diagnostics using .env keys...</div>';
  try {
    const r = await fetch(`/api/chief/products/${encodeURIComponent(pid)}/diagnose`, { method: 'POST' });
    const d = await r.json();
    if (!d.ok) throw new Error(d.error || 'Diagnostic failed');
    const col = d.grade === 'GOOD' ? 'var(--emerald)' : (d.grade === 'WARNING' ? 'var(--gold)' : '#ff6b6b');
    const issuesHtml = (d.issues || []).length
      ? `<ul style="margin:6px 0 0 18px; color:#ff6b6b;">${d.issues.map(i => `<li>${escHtml(i)}</li>`).join('')}</ul>`
      : '<div style="color:var(--emerald); margin-top:4px;">✅ No technical or DNS issues detected.</div>';
    box.innerHTML = `
      <div class="card" style="padding:16px; border-color:${col};">
        <div class="flex-row-between">
          <div class="mono" style="font-weight:700; color:${col};">🩺 LIVE PRODUCT RATING: ${escHtml(String(d.rating_10 ?? (d.health_score / 10).toFixed(1)))} / 10 (${d.health_score}%) · ${escHtml(d.grade)}</div>
          <button type="button" class="chip" onclick="togglePcdHistoryResume(false)">Hide</button>
        </div>
        <div class="muted-note" style="margin-top:6px;">HTTP ${escHtml(String(d.http?.http_status || 0))} · ${escHtml(String(d.http?.latency_ms || 0))}ms · SSL ${d.ssl?.days_left != null ? d.ssl.days_left + 'd left' : 'N/A'} · MX ${d.dns?.mx_ok ? 'OK' : 'MISSING'}</div>
        ${issuesHtml}
      </div>`;
  } catch (e) {
    box.innerHTML = `<div class="card" style="padding:14px; color:#ff6b6b;">❌ ${escHtml(e.message)}</div>`;
  }
}

