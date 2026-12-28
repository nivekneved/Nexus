async function loadSlaSummaryUI() {
  const badge = document.getElementById('slaMrrBadge');
  const box = document.getElementById('slaSummaryBox');
  try {
    const d = await apiGetCached('/api/addons/sla_contracts/summary', 15000);
    if (!d.ok) return;
    if (badge) badge.textContent = `MRR: Rs ${Number(d.effective_mrr_mur || 0).toLocaleString()} MUR`;
    if (box && d.contracts && d.contracts.length) {
      box.innerHTML = d.contracts.map(c =>
        `<div style="padding:4px 0; border-bottom:1px solid var(--border);">📜 <strong>${escHtml(c.client_name)}</strong> (${escHtml(c.platform_name)}) · Rs ${Number(c.monthly_fee_mur).toLocaleString()}/mo · Assignable · <a href="${escHtml(c.contract_path)}" target="_blank" style="color:var(--accent);">View Contract ↗</a></div>`
      ).join('');
    }
  } catch (_) {}
}

async function generateSlaContractUI() {
  const clientName = (document.getElementById('slaClientName')?.value || '').trim();
  const platformName = (document.getElementById('slaPlatformName')?.value || '').trim();
  const monthlyFee = Number(document.getElementById('slaMonthlyFee')?.value || 4500);
  if (!clientName || !platformName) { alert('Client Name and Platform are required.'); return; }
  const r = await fetch('/api/addons/sla_contracts/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ client_name: clientName, platform_name: platformName, monthly_fee_mur: monthlyFee }),
  });
  const d = await r.json();
  if (d.ok) {
    if (typeof invalidateApiCache === 'function') invalidateApiCache('/api/addons/sla_contracts/summary');
    if (typeof showToast === 'function') showToast(`📜 Assignable SLA generated for ${d.client_name}`, 'success');
    await loadSlaSummaryUI();
  }
}

function applyIssuerCompany(mode, key) {
  const chosen = ISSUER_COMPANIES[key] ? key : 'devenweb';
  try { localStorage.setItem('aideven_issuer_company', chosen); } catch (_) {}
  const info = ISSUER_COMPANIES[chosen];
  const nEl = document.getElementById('quoteIssuerName');
  const tEl = document.getElementById('quoteIssuerTagline');
  const sEl = document.getElementById('quoteIssuerSub');
  const cEl = document.getElementById('quoteIssuerContact');
  const lEl = document.getElementById('quoteIssuerLogo');
  if (nEl) nEl.textContent = info.name;
  if (tEl) tEl.textContent = info.tagline;
  if (sEl) sEl.textContent = info.sub;
  if (cEl) cEl.textContent = info.contact;
  if (lEl && info.logo) lEl.src = info.logo;
  ['quoteIssuerSelect', 'invIssuerSelect'].forEach(id => {
    const el = document.getElementById(id);
    if (el && el.value !== chosen) el.value = chosen;
  });
}

function _resolvePreviewFinDocData(dt, docId) {
  let docNumber = dt === 'quote' ? 'QUO-DRAFT-PREVIEW' : 'INV-DRAFT-PREVIEW';
  let clientName = '';
  let clientEmail = '';
  let issueDate = new Date().toISOString().slice(0, 10);
  let dueDate = '';
  let status = 'PREVIEW';
  let items = [];
  let applyVat = false;

  if (docId) {
    const doc = (window._finDocsCache[dt] || []).find(x => Number(x.id) === Number(docId));
    if (!doc) return null;
    docNumber = doc.doc_number;
    clientName = doc.client_name || '';
    clientEmail = doc.client_email || '';
    issueDate = doc.issue_date || issueDate;
    dueDate = doc.due_date || '';
    status = String(doc.status || 'draft').toUpperCase();
    applyVat = Number(doc.vat_mur || 0) > 0;
    try { items = JSON.parse(doc.line_items_json || '[]'); } catch (_) {}
  } else {
    const sel = document.getElementById(dt === 'quote' ? 'quoteExistingClientSelect' : 'invExistingClientSelect')?.value || '';
    const parts = sel.split('|');
    clientName = parts[0] || 'Client';
    clientEmail = parts[1] || '';
    dueDate = document.getElementById(dt === 'quote' ? 'quoteExpiryDate' : 'invDueDate')?.value || '';
    applyVat = Boolean(document.getElementById(dt === 'quote' ? 'quoteApplyVat' : 'invApplyVat')?.checked);
    const rowSel = dt === 'quote' ? '#quoteLineItemsContainer .quote-item-row' : '#invLineItemsContainer .inv-item-row';
    const dCls = dt === 'quote' ? '.q-desc' : '.i-desc';
    const aCls = dt === 'quote' ? '.q-amt' : '.i-amt';
    document.querySelectorAll(rowSel).forEach(r => {
      const desc = (r.querySelector(dCls)?.value || '').trim();
      const amt = parseFloat(r.querySelector(aCls)?.value || '0');
      if (desc) items.push({ desc, amount_mur: amt });
    });
  }
  const subtotal = items.reduce((s, it) => s + Number(it.amount_mur || 0), 0);
  const vat = applyVat ? Math.round(subtotal * 0.15 * 100) / 100 : 0;
  const total = Math.round((subtotal + vat) * 100) / 100;
  return { docNumber, clientName, clientEmail, issueDate, dueDate, status, items, subtotal, vat, total, title: dt === 'quote' ? 'QUOTATION' : 'TAX INVOICE' };
}

function _buildFinDocSheetHtml(docData, issuer) {
  const { docNumber, clientName, clientEmail, issueDate, dueDate, status, items, subtotal, vat, total, title } = docData;
  const rowsHtml = (items.length ? items : [{ desc: 'No items entered', amount_mur: 0 }]).map((it, i) => `
    <tr>
      <td style="width:6%; padding:8px 6px; border:1px solid rgba(148,163,184,0.35); color:var(--muted); vertical-align:top;">${i + 1}</td>
      <td style="width:70%; padding:8px 8px; border:1px solid rgba(148,163,184,0.35); font-weight:600; vertical-align:top; word-wrap:break-word; overflow-wrap:break-word;">${escHtml(it.desc || '')}</td>
      <td style="width:24%; padding:8px 6px; border:1px solid rgba(148,163,184,0.35); text-align:right; font-variant-numeric:tabular-nums; vertical-align:top; white-space:nowrap;">Rs ${Number(it.amount_mur || 0).toLocaleString()}</td>
    </tr>`).join('');
  return `
    <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:nowrap; gap:16px; padding-bottom:14px; border-bottom:2px solid var(--border-strong);">
      <div style="display:flex; align-items:center; gap:12px; min-width:0;">
        <img src="${escHtml(issuer.logo || '/output/brand/devenweb_logo.jpg')}" alt="${escHtml(issuer.name)}" style="width:56px; height:56px; border-radius:8px; object-fit:contain; background:#ffffff; padding:5px; border:1px solid var(--border); flex-shrink:0;" />
        <div>
          <div style="font-size:1.2rem; font-weight:800; line-height:1.15;">${escHtml(issuer.name)}</div>
          <div style="font-size:0.86rem; font-weight:600; color:var(--gold); margin-top:2px;">${escHtml(issuer.tagline)}</div>
          <div style="font-size:0.76rem; color:var(--muted); margin-top:2px;">${escHtml(issuer.sub)}</div>
          <div class="mono" style="font-size:0.74rem; color:var(--accent); margin-top:2px;">${escHtml(issuer.contact)}</div>
        </div>
      </div>
      <div style="text-align:right; flex-shrink:0;">
        <div style="font-size:1.35rem; font-weight:900; letter-spacing:0.08em; color:var(--gold); white-space:nowrap;">${title}</div>
        <div class="mono" style="font-size:0.82rem; margin-top:4px; white-space:nowrap;">Ref: <strong>${escHtml(docNumber)}</strong></div>
        <div class="mono" style="font-size:0.75rem; color:var(--muted); margin-top:2px; white-space:nowrap;">Issue Date: ${escHtml(issueDate)}</div>
        ${dueDate ? `<div class="mono" style="font-size:0.75rem; color:var(--muted); white-space:nowrap;">Valid / Due: ${escHtml(dueDate)}</div>` : ''}
        <span class="badge" style="margin-top:5px; display:inline-block;">${escHtml(status)}</span>
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; gap:16px; margin:14px 0; padding:10px 14px; border-radius:8px; background:rgba(128,128,128,0.06); border:1px solid var(--border);">
      <div>
        <div class="mono" style="font-size:0.7rem; color:var(--accent); text-transform:uppercase; letter-spacing:0.06em;">Prepared For</div>
        <div style="font-size:0.98rem; font-weight:700; margin-top:3px;">${escHtml(clientName)}</div>
        ${clientEmail ? `<div style="font-size:0.8rem; color:var(--muted); margin-top:1px;">${escHtml(clientEmail)}</div>` : ''}
      </div>
      <div style="text-align:right; font-size:0.78rem; color:var(--muted); line-height:1.5;">
        <div><strong style="color:var(--text);">Currency:</strong> MUR (Mauritian Rupee)</div>
        <div><strong style="color:var(--text);">Issue Date:</strong> ${escHtml(issueDate)}</div>
        ${dueDate ? `<div><strong style="color:var(--text);">Valid / Due:</strong> ${escHtml(dueDate)}</div>` : ''}
      </div>
    </div>
    <table style="width:100%; table-layout:fixed; border-collapse:collapse; margin-top:10px; font-size:0.84rem;">
      <colgroup><col style="width:6%" /><col style="width:70%" /><col style="width:24%" /></colgroup>
      <thead style="background:rgba(128,128,128,0.1);">
        <tr>
          <th style="width:6%; padding:8px 6px; border:1px solid rgba(148,163,184,0.45); text-align:left;">#</th>
          <th style="width:70%; padding:8px 8px; border:1px solid rgba(148,163,184,0.45); text-align:left;">Deliverable / Service Description</th>
          <th style="width:24%; padding:8px 6px; border:1px solid rgba(148,163,184,0.45); text-align:right;">Amount (MUR)</th>
        </tr>
      </thead>
      <tbody>${rowsHtml}</tbody>
    </table>
    <div style="display:flex; justify-content:flex-end; margin-top:14px;">
      <div style="min-width:250px; display:grid; gap:5px; font-size:0.86rem;">
        <div style="display:flex; justify-content:space-between;"><span style="color:var(--muted);">Subtotal:</span><span class="mono">Rs ${subtotal.toLocaleString()} MUR</span></div>
        <div style="display:flex; justify-content:space-between;"><span style="color:var(--muted);">15% MRA VAT:</span><span class="mono">Rs ${vat.toLocaleString()} MUR</span></div>
        <div style="display:flex; justify-content:space-between; padding-top:6px; border-top:1px solid var(--border-strong); font-size:1.05rem; font-weight:800; color:var(--gold);">
          <span>TOTAL:</span><span class="mono">Rs ${total.toLocaleString()} MUR</span>
        </div>
      </div>
    </div>
    <div style="margin-top:16px; padding:10px 14px; border-radius:8px; background:rgba(128,128,128,0.06); border-left:3px solid var(--emerald); font-size:0.76rem; color:var(--muted); line-height:1.55;">
      <strong style="color:var(--text);">${escHtml(getTenantSettlement().bank_name || 'Bank')} Settlement Details:</strong> <strong>${escHtml(getTenantSettlement().account_holder || '')}</strong> · Acc <span class="mono">${escHtml(getTenantSettlement().account_number || '')}</span> · SWIFT <span class="mono">${escHtml(getTenantSettlement().swift || '')}</span>
    </div>`;
}

function _prefillFinDocSendout(dt, docData, issuer) {
  const { docNumber, clientName, clientEmail, items, subtotal, vat, total, title } = docData;
  const sendEmailEl = document.getElementById('fdSendEmailTo');
  const sendSubjEl = document.getElementById('fdSendEmailSubj');
  const sendWaEl = document.getElementById('fdSendWaTarget');
  const sendBodyEl = document.getElementById('fdSendBody');
  const matchedClient = (typeof allLoadedClients !== 'undefined' && Array.isArray(allLoadedClients))
    ? allLoadedClients.find(c => (c.legal_name || '').toLowerCase() === clientName.toLowerCase())
    : null;
  if (sendEmailEl) sendEmailEl.value = clientEmail || (matchedClient ? String(matchedClient.emails || '').split(/[,;]/)[0].trim() : '');
  if (sendSubjEl) sendSubjEl.value = `${title} #${docNumber} — ${clientName}`;
  if (sendWaEl) sendWaEl.value = matchedClient ? String(matchedClient.whatsapp || matchedClient.phones || '').split(/[,;]/)[0].trim() : '';
  if (sendBodyEl) {
    const itemLines = items.map((it, i) => `${i + 1}. ${it.desc} — Rs ${Number(it.amount_mur || 0).toLocaleString()} MUR`).join('\n');
    const s = typeof getTenantSettlement === 'function' ? getTenantSettlement() : {};
    const juice = dt === 'invoice' && s.juice_phone ? `\n1-Click MCB Juice: mcbjuice://pay?phone=${s.juice_phone}&amount=${total}&ref=${docNumber}` : '';
    sendBodyEl.value =
      `Dear ${clientName},\n\n` +
      `Please find your ${title.toLowerCase()} #${docNumber}:\n` +
      `${itemLines}\n\n` +
      `Subtotal: Rs ${subtotal.toLocaleString()} ${s.currency || 'MUR'}\n` +
      `15% MRA VAT: Rs ${vat.toLocaleString()} ${s.currency || 'MUR'}\n` +
      `TOTAL: Rs ${total.toLocaleString()} ${s.currency || 'MUR'}${juice}\n\n` +
      `${s.bank_name || 'Bank'} Settlement: ${s.account_holder || ''} (${s.account_number || ''}) · SWIFT ${s.swift || ''}\n\n` +
      `Best regards,\n${issuer.name} — ${issuer.tagline}\n${issuer.contact}`;
  }
}

function previewFinDoc(docType, docId) {
  const dt = docType === 'invoice' ? 'invoice' : 'quote';
  const docData = _resolvePreviewFinDocData(dt, docId);
  if (!docData) return;
  const issuer = getIssuerCompany(dt);
  const heading = document.getElementById('finDocPreviewHeading');
  if (heading) heading.textContent = `${docData.title} · ${docData.docNumber}`;
  const sheet = document.getElementById('finDocPreviewSheet');
  if (sheet) sheet.innerHTML = _buildFinDocSheetHtml(docData, issuer);
  _prefillFinDocSendout(dt, docData, issuer);
  showWorkspace('ws-fin-doc-preview');
}

function toggleFinDocSendout(force) {
  const panel = document.getElementById('finDocSendoutPanel');
  if (!panel) return;
  const show = typeof force === 'boolean' ? force : panel.style.display === 'none';
  panel.style.display = show ? 'block' : 'none';
  if (show) panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function sendFinDocViaEmail() {
  const to = (document.getElementById('fdSendEmailTo')?.value || '').trim();
  const subject = (document.getElementById('fdSendEmailSubj')?.value || '').trim();
  const body = (document.getElementById('fdSendBody')?.value || '').trim();
  if (!to || !body) return alert('Recipient Email and Message Body are required.');
  const r = await fetch('/api/deals/send-email', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ to, subject, body }),
  });
  const d = await r.json();
  if (!d.ok && !d.queued && !d.sent) return alert(d.detail || d.error || 'Email send failed.');
  if (typeof showToast === 'function') showToast(d.queued ? `⏳ Email queued for approval (${to})` : `✉️ Email sent to ${to}`, 'success');
}

async function sendFinDocViaWhatsApp() {
  const target = (document.getElementById('fdSendWaTarget')?.value || '').trim();
  const body = (document.getElementById('fdSendBody')?.value || '').trim();
  if (!target || !body) return alert('WhatsApp Phone / JID and Message Body are required.');
  const r = await fetch('/api/whatsapp/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ target, body }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || d.error || 'WhatsApp send failed.');
  if (d.sent_live === false) {
    alert(d.note || 'WhatsApp is not linked — message logged locally only, not sent live.');
    return;
  }
  if (typeof showToast === 'function') showToast(`💬 WhatsApp message sent to ${target}`, 'success');
}

function editFinDoc(docType, docId) {
  const dt = docType === 'invoice' ? 'invoice' : 'quote';
  const doc = (window._finDocsCache[dt] || []).find(x => Number(x.id) === Number(docId));
  if (!doc) return;
  let items = [];
  try { items = JSON.parse(doc.line_items_json || '[]'); } catch (_) {}
  const sel = document.getElementById(dt === 'quote' ? 'quoteExistingClientSelect' : 'invExistingClientSelect');
  if (sel) {
    const match = Array.from(sel.options).find(o => o.value.toLowerCase().startsWith((doc.client_name || '').toLowerCase() + '|'));
    if (match) sel.value = match.value;
    else {
      const opt = new Option(`${doc.client_name}${doc.client_email ? ' (' + doc.client_email + ')' : ''}`, `${doc.client_name}|${doc.client_email || ''}|${doc.client_name}`, true, true);
      sel.add(opt);
    }
  }
  const container = document.getElementById(dt === 'quote' ? 'quoteLineItemsContainer' : 'invLineItemsContainer');
  if (container) {
    const cls = dt === 'quote' ? 'quote-item-row' : 'inv-item-row';
    const dCls = dt === 'quote' ? 'q-desc' : 'i-desc';
    const aCls = dt === 'quote' ? 'q-amt' : 'i-amt';
    const fnCalc = dt === 'quote' ? 'calcLiveQuoteTotal()' : 'calcLiveInvoiceTotal()';
    const fnRem = dt === 'quote' ? 'removeQuoteRow(this)' : 'removeInvRow(this)';
    container.innerHTML = (items.length ? items : [{ desc: '', amount_mur: 0 }]).map(it => `
      <div class="${cls}" style="display:grid; grid-template-columns:2fr 1fr 36px; gap:8px; align-items:center;">
        <input class="field-input ${dCls}" style="font-size:0.82rem;" value="${escHtml(it.desc || '')}" />
        <input class="field-input ${aCls}" type="number" style="font-size:0.82rem;" value="${Number(it.amount_mur || 0)}" oninput="${fnCalc}" />
        <button type="button" class="chip" style="color:var(--rose); padding:4px; font-size:0.78rem;" onclick="${fnRem}">✕</button>
      </div>`).join('');
  }
  const vatCb = document.getElementById(dt === 'quote' ? 'quoteApplyVat' : 'invApplyVat');
  if (vatCb) vatCb.checked = Number(doc.vat_mur || 0) > 0;
  if (dt === 'quote') {
    window._editingQuoteId = doc.id;
    const titleEl = document.getElementById('quoteEditorPageTitle');
    if (titleEl) titleEl.textContent = `Edit Quotation ${doc.doc_number || ''}`.trim();
    showWorkspace('ws-quote-editor');
    if (typeof calcLiveQuoteTotal === 'function') calcLiveQuoteTotal();
  } else {
    window._editingInvId = doc.id;
    const titleEl = document.getElementById('invoiceEditorPageTitle');
    if (titleEl) titleEl.textContent = `Edit Invoice ${doc.doc_number || ''}`.trim();
    showWorkspace('ws-invoice-editor');
    if (typeof calcLiveInvoiceTotal === 'function') calcLiveInvoiceTotal();
  }
  if (typeof showToast === 'function') showToast(`✏️ Loaded ${doc.doc_number} for editing — save to update`, 'info');
}

function resetFinDocEditor(docType) {
  if (docType === 'quote') {
    window._editingQuoteId = null;
    const titleEl = document.getElementById('quoteEditorPageTitle');
    if (titleEl) titleEl.textContent = 'Create Quotation & Proposal';
    showWorkspace('ws-quote-editor');
    setTimeout(() => document.getElementById('quoteExistingClientSelect')?.focus(), 50);
  } else {
    window._editingInvId = null;
    const titleEl = document.getElementById('invoiceEditorPageTitle');
    if (titleEl) titleEl.textContent = 'Create Tax Invoice';
    showWorkspace('ws-invoice-editor');
    setTimeout(() => document.getElementById('invExistingClientSelect')?.focus(), 50);
  }
  if (typeof showToast === 'function') showToast(`Ready to create a new ${docType}`, 'info');
}

function convertSavedQuoteToInvoice(docId) {
  editFinDoc('quote', docId);
  window._editingQuoteId = null;
  if (typeof convertQuoteToInvoice === 'function') convertQuoteToInvoice();
}

async function deleteFinDoc(docType, docId) {
  if (!confirm('Delete this financial document from mau.db?')) return;
  const r = await fetch('/api/fin-docs/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ doc_id: docId }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.error || 'Error deleting document');
  if (typeof showToast === 'function') showToast('🗑️ Document deleted', 'info');
  loadFinDocsTable(docType);
}

function addProductToQuoteFromPicker(sel, mode) {
  if (!sel || !sel.value) return;
  const prod = (allManagementProducts || []).find(p => String(p.product_id) === sel.value);
  if (prod) {
    const setupNum = Number(String(prod.setup || '0').replace(/[^0-9.]/g, '')) || 0;
    const slaNum = Number(String(prod.sla || '0').replace(/[^0-9.]/g, '')) || 0;
    const items = [];
    if (setupNum > 0) items.push([`${prod.name} — Setup / Development`, setupNum]);
    if (slaNum > 0) items.push([`${prod.name} — Monthly SLA Maintenance`, slaNum]);
    if (!items.length) items.push([prod.name, 0]);
    if (mode === 'invoice') {
      const container = document.getElementById('invLineItemsContainer');
      if (container) {
        items.forEach(([desc, price]) => {
          const row = document.createElement('div');
          row.className = 'inv-item-row';
          row.style.cssText = 'display:grid; grid-template-columns: 2fr 1fr 30px; gap:6px; align-items:center;';
          row.innerHTML = `<input class="field-input i-desc" placeholder="Service / Job task description" style="font-size:0.8rem;" value="${escHtml(desc)}" /><input class="field-input i-amt" type="number" placeholder="Price (MUR)" style="font-size:0.8rem;" value="${escHtml(price)}" oninput="calcLiveInvoiceTotal()" /><button class="chip" style="color:var(--rose); padding:2px; font-size:0.75rem;" onclick="removeInvRow(this)">✕</button>`;
          container.appendChild(row);
        });
        if (typeof calcLiveInvoiceTotal === 'function') calcLiveInvoiceTotal();
      }
    } else {
      const qc = document.getElementById('quoteLineItemsContainer');
      const qRows = qc ? qc.querySelectorAll('.quote-item-row') : [];
      if (qRows.length === 1 && (qRows[0].querySelector('.q-desc')?.value || '').trim().startsWith('48-Hour Executive IT Architecture')) {
        qc.innerHTML = '';
      }
      items.forEach(([desc, price]) => addQuickPresetTask(desc, price, 'quote'));
    }
  }
  sel.value = '';
}

async function populateQuoteClientsAndProducts() {
  const seen = new Set();
  const opts = [];
  const addOpt = (company, email, contact) => {
    const key = (company || '').trim();
    if (!key || seen.has(key.toLowerCase())) return;
    seen.add(key.toLowerCase());
    const val = `${key}|${email || ''}|${contact || key}`;
    opts.push(`<option value="${escHtml(val)}">${escHtml(key)}${email ? ' (' + escHtml(email) + ')' : ''}</option>`);
  };
  (allManagementProducts || []).forEach(p => addOpt(p.client || p.name, '', p.client || ''));
  let clients = Array.isArray(allLoadedClients) && allLoadedClients.length ? allLoadedClients : [];
  if (!clients.length) {
    try {
      const d = await apiGetCached('/api/clients/list?limit=150', 30000);
      clients = d.clients || [];
    } catch (_) {}
  }
  clients.slice(0, 150).forEach(c => {
    const email = String(c.emails || '').split(/[,;]/)[0].trim();
    addOpt(c.legal_name, email, c.executive_title || c.legal_name);
  });
  const optsHtml = opts.join('');
  ['quoteExistingClientSelect', 'invExistingClientSelect'].forEach(selId => {
    const sel = document.getElementById(selId);
    if (sel && optsHtml) {
      const prev = sel.value;
      sel.innerHTML = optsHtml;
      if (prev && Array.from(sel.options).some(o => o.value === prev)) sel.value = prev;
    }
  });
  const prodHtml = '<option value="">+ Add Product from Catalog...</option>' +
    (allManagementProducts || []).map(p => `<option value="${escHtml(p.product_id)}">${escHtml(p.name)} — ${escHtml(p.client)} (${escHtml(p.setup)})</option>`).join('');
  ['quoteProductPicker', 'invProductPicker'].forEach(pid => {
    const el = document.getElementById(pid);
    if (el && Array.isArray(allManagementProducts)) el.innerHTML = prodHtml;
  });
}

function addQuickPresetTask(desc, price, mode) {
  if (mode === 'quote') {
    const container = document.getElementById('quoteLineItemsContainer');
    if (container) {
      const row = document.createElement('div');
      row.className = 'quote-item-row';
      row.style.display = 'grid';
      row.style.gridTemplateColumns = '2fr 1fr 30px';
      row.style.gap = '6px';
      row.style.alignItems = 'center';
      row.innerHTML = `<input class="field-input q-desc" style="font-size:0.8rem;" value="${escHtml(desc)}" /><input class="field-input q-amt" type="number" style="font-size:0.8rem;" value="${escHtml(price)}" oninput="calcLiveQuoteTotal()" /><button class="chip" style="color:var(--rose); padding:2px; font-size:0.75rem;" onclick="removeQuoteRow(this)">✕</button>`;
      container.appendChild(row);
      calcLiveQuoteTotal();
    }
  }
}

function _initAllDatesOnBoot() {
  autoDefaultAllDateInputs();
  const tDate = document.getElementById('newTxDate');
  if (tDate && !tDate.value) tDate.value = new Date().toISOString().split('T')[0];
}

function switchProductTab(prodId, btn) {
  document.querySelectorAll('.prod-tab').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');

  const items = document.querySelectorAll('.prod-card-item');
  items.forEach(card => {
    if (prodId === 'all' || card.id === 'pcard-' + prodId) {
      card.style.display = 'block';
    } else {
      card.style.display = 'none';
    }
  });
}

function generateTiktokScriptModal(productName) {
  alert(`🎥 Generating 9:16 TikTok Viral Script for '${productName}'... Check AI Execution Terminal at bottom.`);
  logAiThought(`Generating TikTok video script for '${productName}'...`, 'content.tiktok_script', { product: productName });
}

function generateEbookFunnelModal(ebookTitle, priceUsd) {
  alert(`✉️ Generating 5-Day Email Sales Funnel for '${ebookTitle}' ($${priceUsd})... Check AI Execution Terminal at bottom.`);
  logAiThought(`Generating 5-day email sales funnel for '${ebookTitle}'...`, 'content.ebook_funnel', { ebook: ebookTitle, price_usd: priceUsd });
}

async function launchAiSwarmEmailHarvest() {
  alert('🤖 Launching AI Agent Swarm Email Harvester across all folders... Check terminal for real-time progress.');
  logAiThought('Launching AI Agent Swarm to scan devenpawaray@gmail.com and kevinadlib@gmail.com across all folders...', 'swarm.email_harvest_started');

  try {
    const r = await fetch('/api/swarm/email-harvest', { method: 'POST' });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ AI Swarm Completed!\n${d.message}\nTotal mau.db Clients: ${d.total_mau_db_records}`);
      logAiThought(`AI Swarm Email Harvester finished! Added ${d.new_added_to_mau_db} new clients. Total mau.db records: ${d.total_mau_db_records}.`, 'swarm.email_harvest_completed', {}, d);
      if (typeof loadClientDirectoryTable === 'function') {
        loadClientDirectoryTable();
      }
    }
  } catch (err) {
    alert('Error running AI Swarm Email Harvester.');
  }
}

let allLoadedClients = [];
let totalDatabaseClientsCount = 0;
let clientDirCurrentPage = 1;
let clientDirRowsPerPage = 25;
let clientDirSortColumn = 'legal_name';
let clientDirSortAsc = true;
let clientDirFilteredClients = [];

function loadAiClientEmails() {
  // Null-safe stub for AI Client Emails loader
}

async function loadClientDirectoryTable() {
  const tbody = document.getElementById('clientDirectoryTableBody');
  if (!tbody) return;

  try {
    const d = await apiGetCached('/api/clients/list?limit=10000', 20000);
    if (d.ok && d.clients) {
      allLoadedClients = d.clients;
      totalDatabaseClientsCount = d.total || d.count || d.clients.length;
      filterAndSortClientDirectory();
    }
  } catch (err) {
    if (tbody) tbody.innerHTML = '<tr><td colspan="6" style="padding:16px; color:var(--rose);">Error loading client directory records.</td></tr>';
  }
}

function inferContactCategory(c) {
  const txt = `${c.legal_name || ''} ${c.domains || ''} ${c.conglomerate || ''} ${c.executive_title || ''} ${c.corporate_story || ''}`.toLowerCase();
  if (/ebook|digital book|swallow|nutrition guide|operating manual|cheat sheet|lose weight/.test(txt)) return 'Ebook';
  if (/music|album|hypercubes|vibgyor|krafted/.test(txt)) return 'Music';
  if (/travel|hotel|resort|tour|lounge|hospitality|aviation|airline|dmc/.test(txt)) return 'Hospitality & Travel';
  if (/med|clinic|health|hospital|pharma|doctor|dental|care/.test(txt)) return 'Healthcare';
  if (/ngo|foundation|charity|eres|sourir|association/.test(txt)) return 'NGO';
  if (/tech|software|web|digital|cloud|ai|it |systems|cyber/.test(txt)) return 'Tech & Web';
  return 'B2B Corporate';
}

function filterAndSortClientDirectory() {
  const q = (document.getElementById('clientDirectorySearchInput')?.value || '').toLowerCase().trim();
  const dist = (document.getElementById('clientDirDistrictFilter')?.value || '').toLowerCase().trim();
  const cat = (document.getElementById('clientDirCategoryFilter')?.value || '').trim();

  let filtered = allLoadedClients.map(c => ({ ...c, _category: inferContactCategory(c) }));

  if (q) {
    filtered = filtered.filter(c =>
      (c.legal_name || '').toLowerCase().includes(q) ||
      (c._category || '').toLowerCase().includes(q) ||
      (c.executive_title || '').toLowerCase().includes(q) ||
      (c.primary_domain || '').toLowerCase().includes(q) ||
      (c.primary_email || '').toLowerCase().includes(q) ||
      (c.phones || '').toLowerCase().includes(q) ||
      (c.district || '').toLowerCase().includes(q)
    );
  }

  if (dist) {
    filtered = filtered.filter(c => (c.district || '').toLowerCase().includes(dist));
  }

  if (cat) {
    filtered = filtered.filter(c => c._category === cat);
  }

  // Column Sorting
  filtered.sort((a, b) => {
    let valA = (a[clientDirSortColumn] || '').toString().toLowerCase();
    let valB = (b[clientDirSortColumn] || '').toString().toLowerCase();
    if (valA < valB) return clientDirSortAsc ? -1 : 1;
    if (valA > valB) return clientDirSortAsc ? 1 : -1;
    return 0;
  });

  clientDirFilteredClients = filtered;
  clientDirCurrentPage = 1;
  renderClientDirectoryPage();
}

function sortClientDirectoryTable(colName) {
  if (clientDirSortColumn === colName) {
    clientDirSortAsc = !clientDirSortAsc;
  } else {
    clientDirSortColumn = colName;
    clientDirSortAsc = true;
  }
  filterAndSortClientDirectory();
}

function renderClientDirectoryPage() {
  const tbody = document.getElementById('clientDirectoryTableBody');
  const countBadge = document.getElementById('clientDirCountBadge');
  const summarySpan = document.getElementById('clientDirPaginationSummary');
  const pageLabel = document.getElementById('clientDirPageNumberLabel');

  if (!tbody) return;

  const total = clientDirFilteredClients.length;
  if (countBadge) {
    countBadge.innerText = `${total.toLocaleString()} Verified Clients`;
  }

  if (total === 0) {
    tbody.innerHTML = '<tr><td colspan="8" style="padding:20px; text-align:center; color:var(--muted);">No matching client records found in mau.db.</td></tr>';
    if (summarySpan) summarySpan.innerText = 'Showing 0 to 0 of 0 records';
    if (pageLabel) pageLabel.innerText = 'Page 1 of 1';
    return;
  }

  // Calculate Pagination Slice
  const totalPages = Math.ceil(total / clientDirRowsPerPage);
  if (clientDirCurrentPage > totalPages) clientDirCurrentPage = totalPages;
  if (clientDirCurrentPage < 1) clientDirCurrentPage = 1;

  const startIdx = (clientDirCurrentPage - 1) * clientDirRowsPerPage;
  const endIdx = Math.min(startIdx + clientDirRowsPerPage, total);
  const pageClients = clientDirFilteredClients.slice(startIdx, endIdx);

  if (summarySpan) {
    summarySpan.innerText = `Showing ${(startIdx + 1).toLocaleString()} to ${endIdx.toLocaleString()} of ${total.toLocaleString()} records`;
  }
  if (pageLabel) {
    pageLabel.innerText = `Page ${clientDirCurrentPage.toLocaleString()} of ${totalPages.toLocaleString()}`;
  }

  renderClientDirectoryRows(pageClients);
}

function changeClientDirPageSize() {
  const sel = document.getElementById('clientDirRowsPerPageSelect');
  if (sel) {
    const val = parseInt(sel.value);
    clientDirRowsPerPage = isNaN(val) ? 25 : val;
    clientDirCurrentPage = 1;
    renderClientDirectoryPage();
  }
}

function prevClientDirPage() {
  if (clientDirCurrentPage > 1) {
    clientDirCurrentPage--;
    renderClientDirectoryPage();
  }
}

function nextClientDirPage() {
  const totalPages = Math.ceil(clientDirFilteredClients.length / clientDirRowsPerPage);
  if (clientDirCurrentPage < totalPages) {
    clientDirCurrentPage++;
    renderClientDirectoryPage();
  }
}

function filterClientDirectoryTable() {
  filterAndSortClientDirectory();
}

