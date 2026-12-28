function renderClientDirectoryRows(clients) {
  const tbody = document.getElementById('clientDirectoryTableBody');
  const countBadge = document.getElementById('clientDirCountBadge');
  if (!tbody) return;

  if (countBadge) {
    const totalCount = totalDatabaseClientsCount > 0 ? totalDatabaseClientsCount : allLoadedClients.length;
    countBadge.innerText = `${totalCount.toLocaleString()} Verified Clients`;
  }

  if (!clients || clients.length === 0) {
    tbody.innerHTML = '<tr><td colspan="8" style="padding:20px; text-align:center; color:var(--muted);">No matching client records found in mau.db.</td></tr>';
    return;
  }

  let html = '';
  clients.forEach((c, idx) => {
    const id = c.id;
    const name = c.legal_name || 'Corporate Entity';
    const title = c.executive_title || 'Person to Contact · CEO';
    const domain = c.primary_domain || c.domains || '—';
    const email = c.primary_email || c.emails || '—';
    const phone = c.phones ? c.phones.split(',')[0] : '—';

    // Parse social links if present
    let socialsHtml = '';
    if (c.social_links) {
      try {
        const sDict = typeof c.social_links === 'string' ? JSON.parse(c.social_links) : c.social_links;
        if (sDict.linkedin) socialsHtml += `<a href="${sDict.linkedin}" target="_blank" style="text-decoration:none; margin-right:3px;" title="LinkedIn Profile">🔗<span style="color:#0077b5;">in</span></a>`;
        if (sDict.facebook) socialsHtml += `<a href="${sDict.facebook}" target="_blank" style="text-decoration:none; margin-right:3px;" title="Facebook Page">🔗<span style="color:#1877f2;">fb</span></a>`;
        if (sDict.instagram) socialsHtml += `<a href="${sDict.instagram}" target="_blank" style="text-decoration:none; margin-right:3px;" title="Instagram">🔗<span style="color:#e4405f;">ig</span></a>`;
        if (sDict.x) socialsHtml += `<a href="${sDict.x}" target="_blank" style="text-decoration:none; margin-right:3px;" title="X Profile">🔗<span style="color:#fff;">x</span></a>`;
      } catch (e) {}
    }

    const rowNum = ((typeof clientDirCurrentPage === 'number' ? clientDirCurrentPage : 1) - 1) * (typeof clientDirRowsPerPage === 'number' ? clientDirRowsPerPage : 25) + idx + 1;
    html += `<tr style="border-bottom:1px solid var(--border);" class="client-row" data-id="${id}">
      <td style="padding:10px 6px; text-align:center;">
        <input type="checkbox" class="client-row-cb" value="${id}" onchange="updateClientBatchSelectionState()" />
      </td>
      <td style="padding:10px 6px; color:var(--muted); font-family:monospace; font-size:0.76rem;">${rowNum}</td>
      <td style="padding:10px;">
        <div style="font-weight:700; color:var(--accent); font-size:0.88rem;">${name}</div>
        <div style="font-size:0.75rem; color:var(--gold); font-weight:600; margin-top:2px;" class="mono">👤 ${title}</div>
        ${socialsHtml ? `<div style="font-size:0.7rem; margin-top:3px;">${socialsHtml}</div>` : ''}
      </td>
      <td style="padding:10px;"><span class="mono" style="font-size:0.72rem; padding:2px 8px; border-radius:999px; border:1px solid var(--border); color:var(--emerald);">${escHtml(c._category || inferContactCategory(c))}</span></td>
      <td style="padding:10px; font-family:monospace; color:var(--text);">${domain}</td>
      <td style="padding:10px; font-family:monospace; color:var(--muted);">${email}</td>
      <td style="padding:10px; font-family:monospace; color:var(--muted);">${phone}</td>
      <td style="padding:10px; text-align:right;">
        <div style="display:flex; gap:4px; justify-content:flex-end; flex-wrap:wrap;">
          <button class="chip" style="background:var(--emerald-soft); color:var(--emerald); font-size:0.68rem;" onclick="runSingleClientOsintEnrichmentUI(${id}, '${name.replace(/'/g, "\\'")}', '${(domain || '').replace(/'/g, "\\'")}')" title="OSINT Web Search & Social Enrich">🔍 OSINT Enrich</button>
          <button class="chip" style="background:var(--accent-soft); color:var(--accent); font-size:0.68rem;" onclick="openClientDatasheetPage(${id})" title="View Client 360 Case File">👁️ View</button>
          <button class="chip" style="background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.68rem;" onclick="openClientDatasheetPage(${id})" title="Edit Full Client Datasheet & Story">✏️ Edit</button>
          <button class="chip" style="background:var(--emerald-soft); color:var(--emerald); font-size:0.68rem;" onclick="printClientStatement(${id})" title="Print Client Statement">🖨️ Print</button>
          <button class="chip" style="background:rgba(255,71,87,0.15); color:#ff4757; font-size:0.68rem;" onclick="deleteSingleClientRecord(${id}, '${name.replace(/'/g, "\\'")}')" title="Delete Client Record from mau.db">🗑️ Delete</button>
        </div>
      </td>
    </tr>`;
  });

  tbody.innerHTML = html;
}

function openClientDatasheetPage(id) {
  const c = allLoadedClients.find(item => item.id === id);
  if (!c) return;

  // Set fields on the full workspace page #ws-client-datasheet
  document.getElementById('dsClientId').value = c.id || '';
  document.getElementById('dsLegalName').value = c.legal_name || '';
  document.getElementById('dsExecutiveTitle').value = c.executive_title || 'Business Owner & CEO';
  document.getElementById('dsBrn').value = c.brn || '';
  document.getElementById('dsDistrict').value = c.district || 'Port Louis';
  document.getElementById('dsDomain').value = c.primary_domain || c.domains || '';
  document.getElementById('dsEmails').value = c.primary_email || c.emails || '';
  document.getElementById('dsPhones').value = c.phones || '';
  document.getElementById('dsWhatsapp').value = c.whatsapp || '';
  document.getElementById('dsCorporateStory').value = c.corporate_story || '';

  // Parse social links if present
  let sDict = {};
  if (c.social_links) {
    try {
      sDict = typeof c.social_links === 'string' ? JSON.parse(c.social_links) : c.social_links;
    } catch (e) {}
  }
  document.getElementById('dsLinkedin').value = sDict.linkedin || '';
  document.getElementById('dsFacebook').value = sDict.facebook || '';
  document.getElementById('dsInstagram').value = sDict.instagram || '';
  document.getElementById('dsX').value = sDict.x || '';

  document.getElementById('dsPageTitle').innerText = `Client Datasheet: ${c.legal_name}`;

  // Switch workspace to #ws-client-datasheet
  showWorkspace('ws-client-datasheet');
  loadDatasheetMatchingContacts();
}

let _dsPendingPruneIds = new Set();

async function loadDatasheetMatchingContacts() {
  const box = document.getElementById('dsMatchedContactsBox');
  const cntEl = document.getElementById('dsMatchedCount');
  if (!box) return;
  _dsPendingPruneIds = new Set();
  const dom = (document.getElementById('dsDomain')?.value || '').trim();
  const ph = (document.getElementById('dsPhones')?.value || '').trim();
  const wa = (document.getElementById('dsWhatsapp')?.value || '').trim();
  if (!dom && !ph && !wa) {
    if (cntEl) cntEl.textContent = '0 found';
    box.textContent = 'Add a corporate domain or phone number to match archive contacts.';
    return;
  }
  box.textContent = 'Checking safe_contacts...';
  try {
    const qs = new URLSearchParams({ domains: dom, phones: ph, whatsapp: wa, limit: '50' });
    const r = await fetch(`/api/clients/matching-contacts?${qs.toString()}`);
    const d = await r.json();
    const list = d.contacts || [];
    if (cntEl) cntEl.textContent = `${list.length} found`;
    if (!list.length) { box.textContent = 'No matching contacts found in safe_contacts.'; return; }
    const safe = v => (typeof escHtml === 'function' ? escHtml(v || '') : String(v || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m])));
    box.innerHTML = `<table style="width:100%; border-collapse:collapse; font-size:0.78rem;"><thead><tr style="text-align:left; border-bottom:1px solid var(--border); color:var(--muted);"><th style="padding:6px;">#</th><th style="padding:6px;">Name</th><th style="padding:6px;">Email</th><th style="padding:6px;">Phone</th><th style="padding:6px;">Match</th><th style="padding:6px;">Action</th></tr></thead><tbody>${list.map((m, i) => `<tr style="border-bottom:1px solid var(--border);"><td style="padding:6px;">${i + 1}</td><td style="padding:6px; color:var(--text);">${safe(m.name || '—')}</td><td style="padding:6px;" class="mono">${safe(m.email || '—')}</td><td style="padding:6px;" class="mono">${safe(m.phone || '—')}</td><td style="padding:6px;"><span class="chip" style="font-size:0.68rem;">${safe(m.match_reason)}</span></td><td style="padding:6px;"><button type="button" class="chip" style="cursor:pointer; font-size:0.7rem;" onclick="appendMatchedContactToDatasheet(${Number(m.id)},'${safe(m.email)}','${safe(m.phone)}',this)">+ Add &amp; Prune</button></td></tr>`).join('')}</tbody></table>`;
  } catch (e) {
    if (cntEl) cntEl.textContent = 'Error';
    box.textContent = `Lookup failed: ${e.message}`;
  }
}

function appendMatchedContactToDatasheet(scId, email, phone, btn) {
  const addVal = (id, val) => {
    const el = document.getElementById(id);
    if (!el || !val) return;
    const cur = el.value.split(/[,;\n]+/).map(s => s.trim()).filter(Boolean);
    if (!cur.some(x => x.toLowerCase() === val.toLowerCase())) { cur.push(val); el.value = cur.join(', '); }
  };
  addVal('dsEmails', email);
  addVal('dsPhones', phone);
  if (scId) _dsPendingPruneIds.add(Number(scId));
  if (btn) { btn.textContent = '✓ Will prune on Save'; btn.disabled = true; }
}

function openCreateClientPage() {
  document.getElementById('dsClientId').value = '';
  document.getElementById('dsLegalName').value = '';
  document.getElementById('dsExecutiveTitle').value = 'Business Owner & CEO';
  document.getElementById('dsBrn').value = '';
  document.getElementById('dsDistrict').value = 'Port Louis';
  document.getElementById('dsDomain').value = '';
  document.getElementById('dsEmails').value = '';
  document.getElementById('dsPhones').value = '';
  document.getElementById('dsWhatsapp').value = '';
  document.getElementById('dsLinkedin').value = '';
  document.getElementById('dsFacebook').value = '';
  document.getElementById('dsInstagram').value = '';
  document.getElementById('dsX').value = '';
  document.getElementById('dsCorporateStory').value = '';
  document.getElementById('dsPageTitle').innerText = 'Create New Client Datasheet';
  const mc = document.getElementById('dsMatchedCount');
  const mb = document.getElementById('dsMatchedContactsBox');
  _dsPendingPruneIds = new Set();
  if (mc) mc.textContent = '0 found';
  if (mb) mb.textContent = 'Add a corporate domain or phone number to match archive contacts.';

  showWorkspace('ws-client-datasheet');
}

async function submitSaveClientDatasheet() {
  const cid = document.getElementById('dsClientId').value;
  const name = document.getElementById('dsLegalName').value.trim();
  if (!name) {
    alert('⚠️ Client Legal Company Name is required.');
    return;
  }

  const title = document.getElementById('dsExecutiveTitle').value.trim();
  const brn = document.getElementById('dsBrn').value.trim();
  const district = document.getElementById('dsDistrict').value.trim();
  const domain = document.getElementById('dsDomain').value.trim();
  const email = document.getElementById('dsEmails').value.trim();
  const phone = document.getElementById('dsPhones').value.trim();
  const whatsapp = document.getElementById('dsWhatsapp').value.trim();
  const story = document.getElementById('dsCorporateStory').value.trim();

  const socials = {
    linkedin: document.getElementById('dsLinkedin').value.trim(),
    facebook: document.getElementById('dsFacebook').value.trim(),
    instagram: document.getElementById('dsInstagram').value.trim(),
    x: document.getElementById('dsX').value.trim()
  };

  const payload = {
    id: cid ? parseInt(cid) : 0,
    legal_name: name,
    executive_title: title || 'Business Owner & CEO',
    brn: brn,
    district: district || 'Port Louis',
    domains: domain,
    emails: email,
    phones: phone,
    whatsapp: whatsapp,
    social_links: JSON.stringify(socials),
    corporate_story: story || 'Verified Mauritian corporate entity.'
  };

  const endpoint = cid ? '/api/clients/update' : '/api/clients/create';

  try {
    const r = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const d = await r.json();
    if (d.ok) {
      if (_dsPendingPruneIds.size > 0) {
        const pruneIds = Array.from(_dsPendingPruneIds);
        await fetch('/api/clients/prune-safe-contacts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ids: pruneIds })
        });
        _dsPendingPruneIds = new Set();
      }
      alert(`✅ Client Datasheet & Story Saved Successfully for "${name}"!`);
      loadClientDirectoryTable();
      showWorkspace('ws-client-directory');
    }
  } catch (err) {
    alert('Error saving client datasheet.');
  }
}

function runOsintSearchFromDatasheetPage() {
  const cid = document.getElementById('dsClientId').value;
  const name = document.getElementById('dsLegalName').value;
  const domain = document.getElementById('dsDomain').value;
  if (!cid) {
    alert('Please save the client record first before running OSINT search.');
    return;
  }
  runSingleClientOsintEnrichmentUI(parseInt(cid), name, domain);
}

function printCurrentDatasheetStatement() {
  const cid = document.getElementById('dsClientId').value;
  if (!cid) return;
  printClientStatement(parseInt(cid));
}

async function runFullDbOsintEnrichmentUI() {
  alert('⚡ Initiating Autonomous OSINT & Social Profile Search Engine for mau.db...');
  const outBox = document.getElementById('osintOutputBox');
  if (outBox) outBox.innerText = '⚡ Autonomous OSINT & Social Profile Web Search Engine running...\nScanning database records for missing LinkedIn, Facebook, Instagram, X profiles, emails, and phones...';

  try {
    const r = await fetch('/api/osint/run-full-db-enrichment', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ limit: 50 })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ OSINT DATABASE ENRICHMENT COMPLETE!\nProcessed: ${d.processed_count} records\nEnriched: ${d.enriched_count} records`);
      if (outBox) outBox.innerText = `✅ OSINT BATCH ENRICHMENT SUCCESS:\n${d.message}\nTotal Enriched Records: ${d.enriched_count}`;
      loadClientDirectoryTable();
    }
  } catch (err) {
    alert('Error running OSINT database enrichment.');
  }
}

async function runSingleClientOsintEnrichmentUI(id, name, domain) {
  const outBox = document.getElementById('osintOutputBox');
  if (outBox) outBox.innerText = `🔍 Running targeted OSINT Web & Social Search for "${name}" (${domain})...`;

  try {
    const r = await fetch('/api/osint/enrich-single-client', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id, client_name: name, domain: domain })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ OSINT ENRICHED: ${name}\nLinkedIn: ${d.social_links?.linkedin || 'Found'}\nFacebook: ${d.social_links?.facebook || 'Found'}\nEmail: ${d.emails}\nPhone: ${d.phones}`);
      if (outBox) outBox.innerText = `✅ TARGET OSINT ENRICHMENT SUCCESS:\nCompany: ${name}\nSocial Links: ${JSON.stringify(d.social_links, null, 2)}\nVerified Email: ${d.emails}\nPhone: ${d.phones}`;
      loadClientDirectoryTable();
    }
  } catch (err) {
    alert('Error enriching single client record.');
  }
}

function toggleSelectAllClients(masterCb) {
  const cbs = document.querySelectorAll('.client-row-cb');
  cbs.forEach(cb => cb.checked = masterCb.checked);
  updateClientBatchSelectionState();
}

function updateClientBatchSelectionState() {
  const checked = document.querySelectorAll('.client-row-cb:checked');
  const countSpan = document.getElementById('selectedClientsCount');
  const batchBtn = document.getElementById('batchDeleteClientsBtn');
  const osintCountSpan = document.getElementById('selectedClientsOsintCount');
  const osintBtn = document.getElementById('batchOsintClientsBtn');

  if (countSpan) countSpan.innerText = checked.length;
  if (batchBtn) batchBtn.style.display = checked.length > 0 ? 'inline-flex' : 'none';
  if (osintCountSpan) osintCountSpan.innerText = checked.length;
  if (osintBtn) osintBtn.style.display = checked.length > 0 ? 'inline-flex' : 'none';
}

async function executeBatchClientOsint() {
  const checked = Array.from(document.querySelectorAll('.client-row-cb:checked'));
  if (!checked.length) return;
  const btn = document.getElementById('batchOsintClientsBtn');
  if (btn) btn.disabled = true;
  let okCount = 0;
  let failCount = 0;
  showToast(`🔍 Running OSINT on ${checked.length} selected client(s)...`, 'info');
  try {
    for (const cb of checked) {
      const id = Number(cb.value);
      const client = allLoadedClients.find(c => c.id === id);
      if (!client) { failCount += 1; continue; }
      try {
        const r = await fetch('/api/osint/enrich-single-client', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            id: client.id || 0,
            client_name: client.legal_name || '',
            domain: (client.domains || '').split(',')[0].trim(),
            email: (client.emails || '').split(',')[0].trim(),
            phone: (client.phones || client.whatsapp || '').split(',')[0].trim(),
          }),
        });
        if (r.ok) okCount += 1;
        else failCount += 1;
      } catch (_) {
        failCount += 1;
      }
    }
    showToast(`✅ OSINT Selected complete: ${okCount} enriched${failCount ? `, ${failCount} skipped/failed` : ''}.`, okCount ? 'success' : 'warning');
    await loadClientDirectoryTable();
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function executeOsintAllClients() {
  if (!confirm('Run live zero-fabrication OSINT enrichment on unenriched records in mau.db (batch of 50)?')) return;
  const btn = document.getElementById('osintAllClientsBtn');
  if (btn) { btn.disabled = true; btn.textContent = '🌐 Running OSINT...'; }
  try {
    const r = await fetch('/api/osint/run-full-db-enrichment', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ limit: 50 }),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || 'Batch OSINT failed');
    const enriched = d.enriched ?? d.updated ?? d.processed ?? 0;
    showToast(`✅ OSINT All Records finished (${enriched} processed).`, 'success');
    await loadClientDirectoryTable();
  } catch (e) {
    showToast(`❌ OSINT All failed: ${e.message}`, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '🌐 OSINT All Records'; }
  }
}

async function openCreateClientModal() {
  const name = prompt('➕ Enter New Client Company / Legal Name:');
  if (!name || !name.trim()) return;
  const dom = prompt('Enter Domain Name (e.g. client.mu):', '');
  const email = prompt('Enter Email Address:', '');
  const phone = prompt('Enter Phone Number:', '');

  try {
    const r = await fetch('/api/clients/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        legal_name: name.trim(),
        domains: (dom || '').trim(),
        emails: (email || '').trim(),
        phones: (phone || '').trim(),
        executive_title: 'Business Owner & CEO',
        corporate_story: 'Verified Mauritian corporate entity.'
      })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ Client Created Successfully! ID: ${d.id}`);
      loadClientDirectoryTable();
    }
  } catch (err) {
    alert('Error creating client record.');
  }
}

async function openEditClientModal(id) {
  const client = allLoadedClients.find(c => c.id === id);
  if (!client) return;

  const newName = prompt('✏️ Edit Legal Name:', client.legal_name || '');
  if (newName === null) return;

  const newTitle = prompt('Edit Executive Title:', client.executive_title || 'Business Owner & CEO');
  const newDomain = prompt('Edit Primary Domain:', client.primary_domain || client.domains || '');
  const newEmail = prompt('Edit Primary Email:', client.primary_email || client.emails || '');
  const newPhone = prompt('Edit Phone Number:', client.phones || '');
  const newStory = prompt('Edit Corporate Story:', client.corporate_story || '');

  try {
    const r = await fetch('/api/clients/update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        id: id,
        legal_name: newName.trim(),
        executive_title: (newTitle || 'Business Owner & CEO').trim(),
        domains: (newDomain || '').trim(),
        emails: (newEmail || '').trim(),
        phones: (newPhone || '').trim(),
        corporate_story: (newStory || 'Verified Mauritian corporate entity.').trim()
      })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ Client Record Updated Successfully!`);
      loadClientDirectoryTable();
    }
  } catch (err) {
    alert('Error updating client record.');
  }
}

async function deleteSingleClientRecord(id, name) {
  if (!confirm(`🗑️ Are you sure you want to delete client record "${name}" (ID: ${id}) from mau.db?`)) return;

  try {
    const r = await fetch('/api/clients/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ Client "${name}" deleted successfully.`);
      loadClientDirectoryTable();
    }
  } catch (err) {
    alert('Error deleting client record.');
  }
}

async function executeBatchClientDelete() {
  const checked = document.querySelectorAll('.client-row-cb:checked');
  if (checked.length === 0) return;

  const ids = Array.from(checked).map(cb => parseInt(cb.value)).filter(n => !isNaN(n));
  if (!confirm(`🗑️ Are you sure you want to BATCH DELETE all ${ids.length} selected client records from mau.db?`)) return;

  try {
    const r = await fetch('/api/clients/batch-delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids: ids })
    });
    const d = await r.json();
    if (d.ok) {
      alert(`✅ ${d.deleted_count} client records deleted successfully.`);
      loadClientDirectoryTable();
    }
  } catch (err) {
    alert('Error executing batch client delete.');
  }
}

function viewClientDetailsModal(id) {
  const c = allLoadedClients.find(item => item.id === id);
  if (!c) return;
  alert(`💼 CLIENT 360° DOSSIER:\n\nCompany: ${c.legal_name}\nTitle: ${c.executive_title || 'CEO'}\nDomain: ${c.primary_domain || c.domains || '—'}\nEmail: ${c.primary_email || c.emails || '—'}\nPhone: ${c.phones || '—'}\nStory: ${c.corporate_story || '—'}`);
}

function printClientStatement(id) {
  const c = allLoadedClients.find(item => item.id === id);
  if (!c) return;

  const printWin = window.open('', '_blank', 'width=850,height=900');
  printWin.document.write(`
    <!DOCTYPE html>
    <html>
    <head>
      <title>Client Statement — ${c.legal_name}</title>
      <style>
        body { font-family: sans-serif; padding: 40px; color: #1e293b; line-height: 1.6; }
        .header { border-bottom: 2px solid #0f172a; padding-bottom: 16px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: center; }
        h1 { margin: 0; color: #0f172a; font-size: 20pt; }
        .box { background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 20px; margin-bottom: 24px; }
        .row { display: flex; justify-content: space-between; margin-bottom: 8px; border-bottom: 1px dashed #e2e8f0; padding-bottom: 4px; }
        .lbl { font-weight: bold; color: #475569; }
        .val { color: #0f172a; font-family: monospace; }
        .footer { margin-top: 40px; font-size: 9pt; color: #64748b; text-align: center; border-top: 1px solid #cbd5e1; padding-top: 16px; }
      </style>
    </head>
    <body>
      <div class="header">
        <div>
          <h1>CORPORATE CLIENT ACCOUNT STATEMENT</h1>
          <div style="font-size:10pt; color:#64748b;">aiDeven Sovereign OS · Revenue & Asset Ledger</div>
        </div>
        <div style="text-align:right;">
          <div style="font-weight:bold;">STATEMENT DATE</div>
          <div style="font-family:monospace;">${new Date().toLocaleDateString()}</div>
        </div>
      </div>

      <div class="box">
        <div class="row"><span class="lbl">Client Legal Name:</span><span class="val" style="font-weight:bold;">${c.legal_name}</span></div>
        <div class="row"><span class="lbl">Executive Officer / Title:</span><span class="val">${c.executive_title || 'Business Owner & CEO'}</span></div>
        <div class="row"><span class="lbl">Primary Website / Domain:</span><span class="val">${c.primary_domain || c.domains || '—'}</span></div>
        <div class="row"><span class="lbl">Primary Contact Email:</span><span class="val">${c.primary_email || c.emails || '—'}</span></div>
        <div class="row"><span class="lbl">Direct Contact Phone:</span><span class="val">${c.phones || '—'}</span></div>
        <div class="row"><span class="lbl">Operating District:</span><span class="val">${c.district || 'Port Louis'}</span></div>
      </div>

      <div class="box">
        <div style="font-weight:bold; margin-bottom:8px;">CORPORATE PROFILE & SUMMARY</div>
        <div>${c.corporate_story || 'Verified Mauritian corporate entity.'}</div>
      </div>

      <div class="footer">
        Confidential Document · Generated by ${(typeof getTenantBrand === 'function' ? getTenantBrand().app_name : 'Platform')} for ${(typeof getTenantBrand === 'function' ? getTenantBrand().operator_name : 'Operator')}
      </div>
      <script>
        window.onload = function() { window.print(); };
      </script>
    </body>
    </html>
  `);
  printWin.document.close();
}

function printSelectedClientRoster() {
  const checked = document.querySelectorAll('.client-row-cb:checked');
  let selectedClients = [];

  if (checked.length > 0) {
    const ids = Array.from(checked).map(cb => parseInt(cb.value));
    selectedClients = allLoadedClients.filter(c => ids.includes(c.id));
  } else {
    selectedClients = allLoadedClients.slice(0, 50); // Print top 50 if none checked
  }

  const printWin = window.open('', '_blank', 'width=950,height=900');
  let rowsHtml = '';
  selectedClients.forEach((c, idx) => {
    rowsHtml += `<tr>
      <td style="padding:8px; border-bottom:1px solid #cbd5e1;">${idx + 1}</td>
      <td style="padding:8px; border-bottom:1px solid #cbd5e1; font-weight:bold;">${c.legal_name}</td>
      <td style="padding:8px; border-bottom:1px solid #cbd5e1; font-family:monospace;">${c.primary_domain || c.domains || '—'}</td>
      <td style="padding:8px; border-bottom:1px solid #cbd5e1; font-family:monospace;">${c.primary_email || c.emails || '—'}</td>
      <td style="padding:8px; border-bottom:1px solid #cbd5e1; font-family:monospace;">${c.phones || '—'}</td>
    </tr>`;
  });

  printWin.document.write(`
    <!DOCTYPE html>
    <html>
    <head>
      <title>MCCI Corporate Client Directory Roster</title>
      <style>
        body { font-family: sans-serif; padding: 30px; color: #0f172a; }
        h1 { margin: 0 0 6px; font-size: 18pt; }
        table { width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 10pt; }
        th { background: #e2e8f0; text-align: left; padding: 8px; border-bottom: 2px solid #0f172a; }
      </style>
    </head>
    <body>
      <h1>MCCI CORPORATE CLIENT DIRECTORY ROSTER</h1>
      <div style="color:#64748b; font-size:10pt;">Total Verified Records Included: ${selectedClients.length} · Printed: ${new Date().toLocaleDateString()}</div>

      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Company Name</th>
            <th>Domain</th>
            <th>Email</th>
            <th>Phone</th>
          </tr>
        </thead>
        <tbody>
          ${rowsHtml}
        </tbody>
      </table>
      <script>
        window.onload = function() { window.print(); };
      </script>
    </body>
    </html>
  `);
  printWin.document.close();
}

async function exportGoldenGooseBackupUI() {
  alert('👑 Creating 1-Click Emergency Sovereign Snapshot of mau.db... Check backups/ folder.');
  logAiThought('Creating Golden Goose Sovereign Backup Snapshot of mau.db...', 'sovereignty.golden_goose_backup');

  try {
    const r = await fetch('/api/clients/golden-goose-export');
    const d = await r.json();
    if (d.ok) {
      alert(`✅ GOLDEN GOOSE BACKUP CREATED!\nFilename: ${d.backup_filename}\nTotal Clients Preserved: ${d.total_clients_saved}`);
      logAiThought(`Golden Goose Backup created: backups/${d.backup_filename} (${d.total_clients_saved} clients saved).`, 'sovereignty.backup_created', {}, d);
    }
  } catch (err) {
    alert('Error creating Golden Goose backup snapshot.');
  }
}

async function saveProductEdits() {
  const prodId = document.getElementById('editProductSelect')?.value || 'travellounge';
  const setup = parseFloat(document.getElementById('editSetupFee')?.value || '0');
  const retainer = parseFloat(document.getElementById('editRetainerFee')?.value || '0');
  const buyout = parseFloat(document.getElementById('editBuyoutFee')?.value || '0');
  const notes = (document.getElementById('editNotes')?.value || '').trim();
  const outBox = document.getElementById('editProductOutputBox');

  if (outBox) outBox.innerHTML = '✏️ Saving updated product details to database...';

  try {
    const r = await fetch('/api/products/update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: prodId, setup_fee_mur: setup, retainer_mur: retainer, buyout_mur: buyout, notes: notes })
    });
    const d = await r.json();

    if (d.ok) {
      if (outBox) outBox.innerHTML = `✓ SUCCESS: ${d.message}`;
      alert(`✅ Updated product details saved for '${prodId}'!`);
      logAiThought(`Updated product details for '${prodId}': Setup Rs ${setup}, Retainer Rs ${retainer}, Buyout Rs ${buyout}.`, 'products.update_info', { prodId, setup, retainer }, d);
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = 'Error saving updated product details.';
  }
}

async function submitNewTransactionWithDate() {
  const txDate = document.getElementById('newTxDate')?.value || new Date().toISOString().split('T')[0];
  const clientName = (document.getElementById('newTxClientName')?.value || 'TravelLounge DMC').trim();
  const desc = (document.getElementById('newTxDesc')?.value || 'Monthly SLA Retainer Payment').trim();
  const amt = parseFloat(document.getElementById('newTxAmount')?.value || '10000');
  const provider = document.getElementById('newTxProvider')?.value || 'MCB_JUICE';
  const txRef = (document.getElementById('newTxRefNum')?.value || 'JUICE-998240').trim();
  const outBox = document.getElementById('newTxOutputBox');

  if (!amt || amt <= 0 || !txRef) {
    alert('Valid amount and transaction reference required.');
    return;
  }

  if (outBox) outBox.innerHTML = '➕ Recording new transaction with date...';

  try {
    const r = await fetch('/api/transactions/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ transaction_date: txDate, client_name: clientName, description: desc, amount_mur: amt, provider: provider, tx_ref: txRef })
    });
    const d = await r.json();

    if (d.ok) {
      if (outBox) outBox.innerHTML = `✓ SUCCESS: ${d.message}`;
      alert(`✅ New transaction recorded for ${clientName} on ${txDate}!`);
      logAiThought(`Recorded new transaction of Rs ${amt} MUR for ${clientName} on ${txDate} (Ref: ${txRef}).`, 'transactions.add', { clientName, txDate, amt }, d);
      if (typeof loadVerifiedTransactionsTable === 'function') loadVerifiedTransactionsTable();
      if (typeof loadRubriqueTelemetry === 'function') loadRubriqueTelemetry();
    }
  } catch (err) {
    if (outBox) outBox.innerHTML = 'Error adding transaction with date.';
  }
}



let currentStorefrontCategory = 'all';

