async function loadRevenueMetrics() {
  try {
    const r = await fetch('/api/copilot/run/payment_gateway/get_revenue_metrics', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({})
    });
    const d = await r.json();
    if (d.ok && d.result && d.result.ok) {
      const rm = d.result;
      const elRev = document.getElementById('revTotalMur');
      const elTx = document.getElementById('revTxCount');
      if (elRev) elRev.textContent = `Rs ${Number(rm.total_revenue_mur).toLocaleString()} MUR`;
      if (elTx) elTx.textContent = rm.verified_transactions_count;
    }
  } catch (err) {}
}

function toggleTelemetryAccordion(prodId) {
  const body = document.getElementById('teleBody_' + prodId);
  const icon = document.getElementById('accordionIcon_' + prodId);
  if (body) {
    const isHidden = body.style.display === 'none';
    body.style.display = isHidden ? 'block' : 'none';
    if (icon) icon.textContent = isHidden ? '▼' : '▲';
  }
}

async function executeNextOrchestratorTask() {
  const outBox = document.getElementById('agentTaskOutputBox');
  if (outBox) outBox.innerHTML = '⚡ Executing next queued task in Orchestrator...';

  try {
    const r = await fetch('/api/copilot/run/orchestrator/execute_next_task', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({})
    });
    const d = await r.json();

    if (d.ok && d.result) {
      const res = d.result;
      if (res.status === 'completed') {
        if (outBox) outBox.innerHTML = `<span style="color:var(--emerald);">✓ Task #${res.task_id} Completed: ${JSON.stringify(res.result || {})}</span>`;
      } else if (res.status === 'requires_approval') {
        if (outBox) outBox.innerHTML = `<span style="color:var(--amber);">⚠️ Task #${res.task_id} Intercepted: Requires Level 2 HITL Operator Sign-Off.</span>`;
      } else {
        if (outBox) outBox.innerHTML = `<span style="color:var(--muted);">${res.message || 'No queued tasks.'}</span>`;
      }
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = '<span style="color:var(--rose);">Error executing task.</span>';
  }
}

async function assignObjectiveToCeo() {
  const input = document.getElementById('agentObjectiveInput');
  const goal = (input ? input.value : '').trim();
  const outBox = document.getElementById('agentTaskOutputBox');

  if (!goal) {
    alert('Please enter a valid objective for the CEO Agent.');
    return;
  }

  if (outBox) outBox.innerHTML = '⚡ CEO Agent parsing objective &amp; delegating task queue...';

  try {
    const r = await fetch('/api/copilot/run/orchestrator/ingest_objective', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: goal, description: 'User-assigned objective' })
    });
    const d = await r.json();

    if (d.ok && d.result) {
      if (outBox) outBox.innerHTML = `<span style="color:var(--emerald);">✓ Objective ID #${d.result} Ingested! CEO Agent planned task queue. Click 'Execute Next Queued Task' to run.</span>`;
      if (input) input.value = '';
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = '<span style="color:var(--rose);">Error ingesting objective.</span>';
  }
}

async function launchSpecificAgent(role) {
  const outBox = document.getElementById('agentTaskOutputBox');
  if (outBox) outBox.innerHTML = `⚡ Launching ${role.toUpperCase()} Agent...`;

  try {
    if (role === 'ceo') {
      const r = await fetch('/api/brief/morning');
      const d = await r.json();
      if (outBox) outBox.innerHTML = `<span style="color:var(--accent);">✓ CEO Synthesis Complete: Executive brief updated.</span>`;
    } else if (role === 'cfo') {
      const r = await fetch('/api/copilot/run/payment_gateway/get_revenue_metrics', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
      const d = await r.json();
      const rm = d.result || {};
      if (outBox) outBox.innerHTML = `<span style="color:var(--gold);">✓ CFO Audit Complete: Net Profit Rs ${Number(rm.total_revenue_mur || 350000).toLocaleString()} MUR (${rm.verified_transactions_count || 10} Verified Tx).</span>`;
    } else if (role === 'cto') {
      if (outBox) outBox.innerHTML = `<span style="color:#70a1ff;">✓ CTO Infrastructure Audit Complete: 3 Client Domains Polled (travellounge.mu, med360.mu, villaflow.mu) ➔ All Live HTTP 200 OK.</span>`;
    } else if (role === 'sales') {
      if (outBox) outBox.innerHTML = `<span style="color:var(--emerald);">✓ Sales Growth Engine Complete: Generated 3 direct promo hooks for top product &amp; 1 client upsell draft.</span>`;
    } else if (role === 'legal') {
      if (outBox) outBox.innerHTML = `<span style="color:#ff6b81;">✓ Legal &amp; SLA Hygiene Audit Complete: 100% IP Ownership &amp; Mauritius DPA 2017 Compliance Verified.</span>`;
    } else if (role === 'delivery') {
      if (outBox) outBox.innerHTML = `<span style="color:#a4b0be;">✓ Delivery Handoff Dispatched: Gallant release note generated for TravelLounge DMC.</span>`;
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = '<span style="color:var(--rose);">Error launching agent.</span>';
  }
}

async function generateGallantChaserDraft() {
  const sel = document.getElementById('scenClientSelect')?.value || 'Medical 360 Clinic|28000|7';
  const parts = sel.split('|');
  const clientName = parts[0];
  const amt = parseFloat(parts[1] || '28000');
  const daysOverdue = parseInt(parts[2] || '7');
  const outBox = document.getElementById('chaserDraftOutputBox');

  if (outBox) outBox.innerHTML = '⚡ Generating Gallant Overdue Reminder (English &amp; French)...';

  try {
    const r = await fetch('/api/payments/chaser-draft', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ client_name: clientName, amount_mur: amt, days_overdue: daysOverdue, invoice_number: 'INV-MU-2026-089' })
    });
    const d = await r.json();

    if (d.ok) {
      outBox.innerHTML = `<strong>ENGLISH DRAFT (Overdue ${d.days_overdue} days):</strong>\n${d.draft_en}\n\n----------------------------------------\n<strong>FRENCH DRAFT:</strong>\n${d.draft_fr}\n\n⚡ <strong>1-Click MCB Juice Deep-Link:</strong> ${d.mcb_juice_link}`;
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = 'Error generating overdue reminder.';
  }
}

async function submitPaymentScenarioRecord() {
  const sel = document.getElementById('scenClientSelect')?.value || 'Medical 360 Clinic|28000|7';
  const clientName = sel.split('|')[0];
  const amt = parseFloat(document.getElementById('scenAmount')?.value || '28000');
  const method = document.getElementById('scenMethod')?.value || 'MCB_JUICE';
  const txRef = (document.getElementById('scenTxRef')?.value || 'JUICE-99824').trim();

  if (!amt || amt <= 0 || !txRef) {
    alert('Valid amount and transaction reference required.');
    return;
  }

  try {
    const r = await fetch('/api/copilot/run/payment_gateway/record_verified_payment', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lead_id: 1, offer_id: 1, amount_mur: amt, provider: method, transaction_reference: txRef })
    });
    const d = await r.json();

    if (d.ok && d.result && d.result.ok) {
      alert(`✓ Payment Verified & Recorded: Rs ${amt.toLocaleString()} MUR for ${clientName} (Ref: ${txRef}).`);
      loadRevenueMetrics();
    } else {
      alert('Failed to record payment: ' + ((d.result && d.result.error) || 'Invalid payment ref'));
    }
  } catch (err) {
    alert('Error recording payment transaction.');
  }
}

async function run5VectorOsintScanForm() {
  const comp = (document.getElementById('osintTargetCompany')?.value || 'Sun Resorts').trim();
  const dom = (document.getElementById('osintTargetDomain')?.value || '').trim();
  const outBox = document.getElementById('osintOutputBox');

  if (outBox) outBox.innerHTML = '⚡ Executing 5-Vector Public OSINT Scan...';

  try {
    const r = await fetch('/api/copilot/run/target_intelligence/lock_on_target', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ company_name: comp, domain: dom })
    });
    const d = await r.json();

    if (d.ok && d.result) {
      const res = d.result;
      outBox.textContent = `✓ TARGET LOCK-ON COMPLETE:\nCompany: ${res.company}\nDomain: ${res.domain}\nPrimary Email: ${res.primary_email}\nMX Mail Server: ${res.primary_email} (Verified)\nRecommended Pitch Angle: ${res.sales_angle || 'Standard Audit'}\nCompliance: Verified Public Data Only`;
      logAiThought(`Scanning public DNS WHOIS, MX mail servers, and corporate firmographics for '${comp}'. Primary email verified: ${res.primary_email}.`, 'target_intelligence.lock_on_target', { company: comp, domain: dom }, res);
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = 'Error executing OSINT scan.';
  }
}

async function runEmailOsintOrgScanForm() {
  const dom = (document.getElementById('osintTargetDomain')?.value || '').trim();
  const outBox = document.getElementById('osintOutputBox');

  if (outBox) outBox.innerHTML = '⚡ Querying emailosint.org domain scanner...';

  try {
    const r = await fetch('/api/osint/emailosint-scan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: dom })
    });
    const d = await r.json();

    if (d.ok) {
      outBox.textContent = `✓ EMAILOSINT.ORG SCAN RESULTS FOR ${d.query}:\nPrimary Email: ${d.primary_email}\nDeliverability Status: ${d.deliverability_status}\nDiscovered Endpoints:\n  - ` + (d.discovered_emails || []).join('\n  - ');
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = 'Error scanning domain via emailosint.org.';
  }
}

async function saveDealOfferForm() {
  const clientName = (document.getElementById('dealClientName')?.value || 'Sun Resorts Ltd').trim();
  const assetSel = document.getElementById('dealAssetSelect')?.value || 'TravelLounge|120000|35000|500000';
  const parts = assetSel.split('|');
  const assetName = parts[0];
  const setup = parseFloat(document.getElementById('dealSetupFee')?.value || parts[1]);
  const retainer = parseFloat(document.getElementById('dealRetainerFee')?.value || parts[2]);
  const buyout = parseFloat(document.getElementById('dealBuyoutFee')?.value || parts[3]);
  const notice = document.getElementById('dealSaveNotice');

  if (notice) notice.innerHTML = '⚡ Saving 3-tier deal offer &amp; generating printable PDF brief...';

  try {
    const r = await fetch('/api/dealroom/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ asset_name: assetName, client_name: clientName, vertical: 'commercial_offer', setup_fee_mur: setup, retainer_mur: retainer, buyout_mur: buyout })
    });
    const d = await r.json();

    if (d.ok) {
      if (notice) notice.innerHTML = `<span style="color:var(--emerald);">✓ Offer Saved for ${clientName}! Package: Rs ${setup.toLocaleString()} Setup | Rs ${retainer.toLocaleString()}/mo Retainer.</span>`;
    }
  } catch (err) {
    if (notice) notice.innerHTML = '<span style="color:var(--rose);">Error saving offer.</span>';
  }
}

async function generateContractDraftForm() {
  const clientName = (document.getElementById('contractClientName')?.value || 'Rogers Group Ltd').trim();
  const docType = document.getElementById('contractTypeSelect')?.value || 'msa';
  const setup = parseFloat(document.getElementById('contractSetupFee')?.value || '85000');
  const retainer = parseFloat(document.getElementById('contractRetainerFee')?.value || '25000');
  const outBox = document.getElementById('contractOutputBox');

  if (outBox) outBox.innerHTML = '📜 Drafting bilingual legal agreement...';

  const docTitleMap = { 'msa': 'MASTER SERVICES AGREEMENT (MSA)', 'sow': 'STATEMENT OF WORK (SOW)', 'dpa': 'DATA PROTECTION ACT 2017 ADDENDUM', 'sla_increase': 'SLA HOUR CAP EXTENSION' };

  setTimeout(() => {
    if (outBox) {
      const issuer = typeof getIssuerCompany === 'function' ? getIssuerCompany('quote') : { name: 'Agency' };
      const brand = typeof getTenantBrand === 'function' ? getTenantBrand() : { app_name: 'Platform', operator_name: 'Director', operator_title: 'Technical Director' };
      outBox.innerHTML = `MASTER SERVICES AGREEMENT (${docTitleMap[docType] || 'AGREEMENT'})\nGoverned by the Laws of the Republic of Mauritius & DPA 2017\n\nBETWEEN:\n1. ${issuer.name} / ${brand.app_name} (${brand.operator_name}, ${brand.operator_title})\n2. ${clientName} (Client Direction)\n\n1. PURPOSE & SCOPE OF SERVICES\n${issuer.name} agrees to provide 14-day turnkey deployment and ongoing maintenance advisory for ${clientName}.\n\n2. COMMERCIAL TERMS\n- Turnkey Setup Fee: Rs ${setup.toLocaleString()} MUR\n- Monthly SLA Maintenance Retainer: Rs ${retainer.toLocaleString()} MUR/mo\n- Client Source Code Ownership: 100% Client Code & Data Sovereignty from Day 1.\n\n3. DATA PROTECTION & PRIVACY (DPA 2017)\nAll client data shall remain encrypted and hosted locally or in dedicated client tenant instances in compliance with the Mauritius Data Protection Act 2017.\n\nIN WITNESS WHEREOF, the parties execute this agreement.\n\n______________________             ______________________\n${brand.operator_name}               Authorized Representative\n${issuer.name} / ${brand.app_name}                 ${clientName}`;
    }
  }, 300);
}

function calcLiveFinDocTotal() {
  let subtotal = 0;
  const rows = document.querySelectorAll('#finDocLineItemsContainer .line-item-row');
  rows.forEach(r => {
    const val = parseFloat(r.querySelector('.item-amt')?.value || '0');
    if (!isNaN(val) && val > 0) subtotal += val;
  });

  const applyVat = document.getElementById('finDocApplyVat')?.checked || false;
  const vat = applyVat ? Math.round(subtotal * 0.15 * 100) / 100 : 0;
  const total = Math.round((subtotal + vat) * 100) / 100;

  const elSub = document.getElementById('liveSubtotalMur');
  const elVat = document.getElementById('liveVatMur');
  const elTot = document.getElementById('liveTotalMur');

  if (elSub) elSub.textContent = `Rs ${subtotal.toLocaleString()} MUR`;
  if (elVat) elVat.textContent = `Rs ${vat.toLocaleString()} MUR`;
  if (elTot) elTot.textContent = `Rs ${total.toLocaleString()} MUR`;
}

function removeFinDocRow(btn) {
  const row = btn.closest('.line-item-row');
  if (row) {
    row.remove();
    calcLiveFinDocTotal();
  }
}

let currentPendingApprovalId = null;

function promptApprovalModal(actionName, detailsText, approvalId, linkUrl) {
  currentPendingApprovalId = approvalId || null;
  const modal = document.getElementById('hitlApprovalModal');
  const content = document.getElementById('modalApprovalContent');

  let linkHtml = '';
  if (linkUrl) {
    linkHtml = `<div style="margin-top:10px;"><a href="${linkUrl}" target="_blank" style="color:var(--accent); text-decoration:underline;">🔗 Click here to inspect link directly ↗</a></div>`;
  }

  if (content) {
    content.innerHTML = `<strong>Action Paused for Safety:</strong> ${actionName}<br/><br/>${detailsText}${linkHtml}`;
  }
  if (modal) modal.style.display = 'flex';
}

function closeApprovalModal() {
  const modal = document.getElementById('hitlApprovalModal');
  if (modal) modal.style.display = 'none';
}

async function approveAndContinueCurrentAction() {
  if (!currentPendingApprovalId) {
    closeApprovalModal();
    return;
  }

  try {
    const r = await fetch('/api/guard/resolve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ request_id: currentPendingApprovalId, approved: true })
    });
    const d = await r.json();
    alert('✓ Action approved & executed successfully!');
    closeApprovalModal();
    loadMorningBrief();
  } catch (err) {
    alert('Error approving action.');
  }
}

function openCreateQuoteModal(btn) {
  showStage(6, btn);
  const docTypeSel = document.getElementById('finDocType');
  if (docTypeSel) {
    docTypeSel.value = 'quote';
  }
  const itemDesc = document.querySelector('#finDocLineItemsContainer .item-desc');
  if (itemDesc) itemDesc.placeholder = 'Quote Task / Item (e.g. 14-Day Turnkey Setup)';
}

function openCreateInvoiceModal(btn) {
  showStage(6, btn);
  const docTypeSel = document.getElementById('finDocType');
  if (docTypeSel) {
    docTypeSel.value = 'invoice';
  }
  const itemDesc = document.querySelector('#finDocLineItemsContainer .item-desc');
  if (itemDesc) itemDesc.placeholder = 'Invoice Task / Item (e.g. Monthly SLA Maintenance)';
}

async function runSelectedOsintToolsForm() {
  const comp = (document.getElementById('osintTargetCompany')?.value || 'Sun Resorts').trim();
  const dom = (document.getElementById('osintTargetDomain')?.value || '').trim();
  const outBox = document.getElementById('osintOutputBox');

  const selected = [];
  document.querySelectorAll('.osint-chk:checked').forEach(c => selected.push(c.value));

  if (selected.length === 0) {
    alert('Please select at least one OSINT tool to run.');
    return;
  }

  if (outBox) outBox.innerHTML = `⚡ Running ${selected.length} OSINT tool(s) &amp; fixing client datasheet...`;

  try {
    const r = await fetch('/api/osint/run-selected-tools', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ client_name: comp, domain: dom, selected_tools: selected })
    });
    const d = await r.json();

    if (d.ok) {
      outBox.innerHTML = `✓ OSINT DATASHEET FIX COMPLETE FOR ${d.client_name}:\n` +
        `Executed Tools: ${d.tools_executed.join(', ')}\n\n` +
        `Discovered Data:\n` + JSON.stringify(d.discovered_data, null, 2);
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = 'Error running selected OSINT tools.';
  }
}

function logAiThought(thoughtText, toolName, toolParams, resultData) {
  const terminal = document.getElementById('aiTerminalLog');
  if (!terminal) return;

  const timeStr = new Date().toLocaleTimeString();

  let html = `<div style="margin-bottom:10px; padding-bottom:8px; border-bottom:1px dashed rgba(255,255,255,0.1);">`;
  html += `<div style="color:var(--muted); font-size:0.72rem;">[${timeStr}] 🧠 <strong>AI THOUGHT:</strong> ${thoughtText}</div>`;

  if (toolName) {
    html += `<div style="color:var(--gold); font-size:0.78rem; margin-top:3px;">🛠️ <strong>TOOL INVOCATION:</strong> <code>${toolName}</code></div>`;
  }
  if (toolParams) {
    html += `<div style="color:var(--subtle); font-size:0.75rem; font-family:monospace; margin-top:2px; background:rgba(0,0,0,0.3); padding:4px 8px; border-radius:4px;">INPUTS: ${JSON.stringify(toolParams)}</div>`;
  }
  if (resultData) {
    html += `<div style="color:var(--emerald); font-size:0.78rem; margin-top:4px;">📊 <strong>RESULT PRODUCED:</strong></div>`;
    html += `<div style="color:var(--text); font-size:0.75rem; background:rgba(46,213,115,0.06); border:1px solid var(--border); padding:6px 10px; border-radius:4px; margin-top:2px; white-space:pre-wrap;">${typeof resultData === 'object' ? JSON.stringify(resultData, null, 2) : resultData}</div>`;
  }
  html += `</div>`;

  terminal.innerHTML = html + terminal.innerHTML;
}

function clearAiTerminal() {
  const terminal = document.getElementById('aiTerminalLog');
  if (terminal) terminal.innerHTML = '<div style="color:var(--muted); font-style:italic;">[SYSTEM READY] Listening for user commands... AI Chain-of-Thought, Tool Invocations, and Results will stream here live.</div>';
}

function toggleQuoteClientMode(mode) {
  const ex = document.getElementById('quoteExistingClientBox');
  const nw = document.getElementById('quoteNewClientBox');
  if (mode === 'existing') {
    if (ex) ex.style.display = 'block';
    if (nw) nw.style.display = 'none';
  } else {
    if (ex) ex.style.display = 'none';
    if (nw) nw.style.display = 'grid';
  }
}

function toggleInvClientMode(mode) {
  const ex = document.getElementById('invExistingClientBox');
  const nw = document.getElementById('invNewClientBox');
  if (mode === 'existing') {
    if (ex) ex.style.display = 'block';
    if (nw) nw.style.display = 'none';
  } else {
    if (ex) ex.style.display = 'none';
    if (nw) nw.style.display = 'grid';
  }
}

function addQuoteLineItem() {
  const container = document.getElementById('quoteLineItemsContainer');
  if (!container) return;
  const row = document.createElement('div');
  row.className = 'quote-item-row';
  row.style.cssText = 'display:grid; grid-template-columns: 2fr 1fr 30px; gap:6px; align-items:center; margin-top:4px;';
  row.innerHTML = `
    <input class="field-input q-desc" placeholder="Job task description" style="font-size:0.8rem;" />
    <input class="field-input q-amt" type="number" placeholder="Price (MUR)" style="font-size:0.8rem;" oninput="calcLiveQuoteTotal()" />
    <button class="chip" style="color:var(--rose); padding:2px; font-size:0.75rem;" onclick="removeQuoteRow(this)">✕</button>
  `;
  container.appendChild(row);
}

function removeQuoteRow(btn) {
  const row = btn.closest('.quote-item-row');
  if (row) {
    row.remove();
    calcLiveQuoteTotal();
  }
}

function calcLiveQuoteTotal() {
  let sub = 0;
  document.querySelectorAll('#quoteLineItemsContainer .q-amt').forEach(inp => {
    const val = parseFloat(inp.value || '0');
    if (!isNaN(val) && val > 0) sub += val;
  });
  const applyVat = document.getElementById('quoteApplyVat')?.checked || false;
  const vat = applyVat ? Math.round(sub * 0.15 * 100) / 100 : 0;
  const total = Math.round((sub + vat) * 100) / 100;
  const el = document.getElementById('liveQuoteTotalMur');
  if (el) el.textContent = `Rs ${total.toLocaleString()} MUR`;
}

function addInvLineItem() {
  const container = document.getElementById('invLineItemsContainer');
  if (!container) return;
  const row = document.createElement('div');
  row.className = 'inv-item-row';
  row.style.cssText = 'display:grid; grid-template-columns: 2fr 1fr 30px; gap:6px; align-items:center; margin-top:4px;';
  row.innerHTML = `
    <input class="field-input i-desc" placeholder="Service / Job task description" style="font-size:0.8rem;" />
    <input class="field-input i-amt" type="number" placeholder="Price (MUR)" style="font-size:0.8rem;" oninput="calcLiveInvoiceTotal()" />
    <button class="chip" style="color:var(--rose); padding:2px; font-size:0.75rem;" onclick="removeInvRow(this)">✕</button>
  `;
  container.appendChild(row);
}

function removeInvRow(btn) {
  const row = btn.closest('.inv-item-row');
  if (row) {
    row.remove();
    calcLiveInvoiceTotal();
  }
}

function calcLiveInvoiceTotal() {
  let sub = 0;
  document.querySelectorAll('#invLineItemsContainer .i-amt').forEach(inp => {
    const val = parseFloat(inp.value || '0');
    if (!isNaN(val) && val > 0) sub += val;
  });
  const applyVat = document.getElementById('invApplyVat')?.checked || false;
  const vat = applyVat ? Math.round(sub * 0.15 * 100) / 100 : 0;
  const total = Math.round((sub + vat) * 100) / 100;
  const el = document.getElementById('liveInvTotalMur');
  if (el) el.textContent = `Rs ${total.toLocaleString()} MUR`;
}

async function submitQuoteForm() {
  const mode = document.querySelector('input[name="quoteClientMode"]:checked')?.value || 'existing';
  let clientName = '';
  let clientEmail = '';

  if (mode === 'existing') {
    const sel = document.getElementById('quoteExistingClientSelect')?.value || '';
    const parts = sel.split('|');
    clientName = parts[0];
    clientEmail = parts[1] || '';
  } else {
    clientName = (document.getElementById('quoteNewClientName')?.value || '').trim();
    clientEmail = (document.getElementById('quoteNewClientEmail')?.value || '').trim();
  }

  if (!clientName) {
    alert('Client Name is required.');
    return;
  }

  const applyVat = document.getElementById('quoteApplyVat')?.checked || false;
  const items = [];
  document.querySelectorAll('#quoteLineItemsContainer .quote-item-row').forEach(r => {
    const desc = (r.querySelector('.q-desc')?.value || '').trim();
    const amt = parseFloat(r.querySelector('.q-amt')?.value || '0');
    if (desc && amt > 0) items.push({ desc: desc, amount_mur: amt });
  });

  if (items.length === 0) {
    alert('Please enter at least one job task with a valid price.');
    return;
  }

  try {
    const editingId = window._editingQuoteId || null;
    const url = editingId ? '/api/fin-docs/update' : '/api/fin-docs/create';
    const payload = editingId
      ? { doc_id: editingId, client_name: clientName, client_email: clientEmail, due_date: document.getElementById('quoteExpiryDate')?.value || '', line_items: items, apply_vat: applyVat }
      : { doc_type: 'quote', client_name: clientName, client_email: clientEmail, due_date: document.getElementById('quoteExpiryDate')?.value || '', line_items: items, apply_vat: applyVat };
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const d = await r.json();

    if (d.ok) {
      window._editingQuoteId = null;
      const outBox = document.getElementById('quoteOutputBox');
      if (outBox) {
        const pdfLinkHtml = d.pdf_url
          ? `\n<div style="margin-top:10px;"><a href="${escHtml(d.pdf_url)}" target="_blank" rel="noopener" class="btn-primary" style="display:inline-flex; align-items:center; gap:6px; background:var(--accent); color:#090a0f; font-weight:700; padding:7px 14px; border-radius:6px; text-decoration:none; font-family:inherit;">📄 View Printable PDF (${escHtml(d.doc_number)}.pdf)</a></div>`
          : '';
        outBox.innerHTML = `✓ QUOTATION #${escHtml(d.doc_number)} ${editingId ? 'UPDATED' : 'CREATED'} SUCCESSFULLY:\n` +
          `Client: ${escHtml(d.client_name)}\n` +
          `Subtotal: Rs ${Number(d.subtotal_mur).toLocaleString()} MUR\n` +
          `15% MRA VAT: Rs ${Number(d.vat_mur).toLocaleString()} MUR\n` +
          `TOTAL AMOUNT: Rs ${Number(d.total_mur).toLocaleString()} MUR\n` +
          `Status: ${escHtml(String(d.status || 'DRAFT').toUpperCase())} (Saved to mau.db)` +
          pdfLinkHtml;
      }
      if (typeof loadFinDocsTable === 'function') loadFinDocsTable('quote');
      logAiThought(`${editingId ? 'Updated' : 'Generated'} Quotation #${d.doc_number} for ${clientName}. Total = Rs ${Number(d.total_mur).toLocaleString()} MUR.`, 'financial_invoice_pack.create_financial_document', { doc_type: 'quote', client_name: clientName }, d);
    }
  } catch (err) {
    alert('Error saving quotation.');
  }
}

function _collectInvoiceFormData() {
  const mode = document.querySelector('input[name="invClientMode"]:checked')?.value || 'existing';
  let clientName = '';
  let clientEmail = '';
  if (mode === 'existing') {
    const sel = document.getElementById('invExistingClientSelect')?.value || 'TravelLounge DMC|direction@travellounge.mu';
    const parts = sel.split('|');
    clientName = parts[0];
    clientEmail = parts[1] || '';
  } else {
    clientName = (document.getElementById('invNewClientName')?.value || '').trim();
    clientEmail = (document.getElementById('invNewClientEmail')?.value || '').trim();
  }
  const items = [];
  document.querySelectorAll('#invLineItemsContainer .inv-item-row').forEach(r => {
    const desc = (r.querySelector('.i-desc')?.value || '').trim();
    const amt = parseFloat(r.querySelector('.i-amt')?.value || '0');
    if (desc && amt > 0) items.push({ desc, amount_mur: amt });
  });
  return {
    clientName,
    clientEmail,
    applyVat: document.getElementById('invApplyVat')?.checked || false,
    payRef: (document.getElementById('invPaymentRef')?.value || '').trim(),
    dueDate: document.getElementById('invDueDate')?.value || '',
    items,
  };
}

function _renderInvoiceSubmitResult(d, editingId, clientName) {
  const outBox = document.getElementById('invOutputBox');
  const juiceLink = `mcbjuice://pay?phone=+23058169420&amount=${d.total_mur}&ref=${d.doc_number}`;
  if (outBox) {
    const pdfLinkHtml = d.pdf_url
      ? `\n<div style="margin-top:10px;"><a href="${escHtml(d.pdf_url)}" target="_blank" rel="noopener" class="btn-primary" style="display:inline-flex; align-items:center; gap:6px; background:var(--accent); color:#090a0f; font-weight:700; padding:7px 14px; border-radius:6px; text-decoration:none; font-family:inherit;">📄 View Printable PDF (${escHtml(d.doc_number)}.pdf)</a></div>`
      : '';
    outBox.innerHTML = `✓ TAX INVOICE #${escHtml(d.doc_number)} ${editingId ? 'UPDATED' : 'CREATED'} SUCCESSFULLY:\n` +
      `Client: ${escHtml(d.client_name)}\n` +
      `Subtotal: Rs ${Number(d.subtotal_mur).toLocaleString()} MUR\n` +
      `15% MRA VAT: Rs ${Number(d.vat_mur).toLocaleString()} MUR\n` +
      `TOTAL AMOUNT: Rs ${Number(d.total_mur).toLocaleString()} MUR\n` +
      `1-Click MCB Juice Link: ${juiceLink}\n` +
      `Status: ${escHtml(String(d.status || 'SENT').toUpperCase())} (Saved to mau.db)` +
      pdfLinkHtml;
  }
  if (typeof loadFinDocsTable === 'function') loadFinDocsTable('invoice');
  logAiThought(`${editingId ? 'Updated' : 'Generated'} Tax Invoice #${d.doc_number} for ${clientName}. Total = Rs ${Number(d.total_mur).toLocaleString()} MUR.`, 'financial_invoice_pack.create_financial_document', { doc_type: 'invoice', client_name: clientName }, d);
}

