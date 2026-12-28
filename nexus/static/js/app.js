async function renameWhatsAppContact(jid, currentName) {
  const newName = prompt('Enter contact name for ' + (currentName || jid) + ':', currentName || '');
  if (!newName || !newName.trim()) return;
  try {
    const r = await fetch('/api/whatsapp/rename-contact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_jid: jid, chat_name: newName.trim() })
    });
    const d = await r.json();
    if (d.ok) {
      if (typeof showToast === 'function') showToast(`Renamed to ${d.chat_name}`);
      await loadWhatsAppMessages(false);
    }
  } catch (_) {}
}

async function blockSelectedWhatsAppContacts() {
  const checked = Array.from(document.querySelectorAll('.wa-contact-cb:checked')).map(cb => ({
    chat_jid: cb.getAttribute('data-jid') || '',
    chat_name: cb.getAttribute('data-name') || ''
  })).filter(c => c.chat_jid);
  if (!checked.length) {
    if (typeof showToast === 'function') showToast('Select one or more contacts first.', 'error');
    return;
  }
  await blockWhatsAppContacts(checked);
}

async function blockWhatsAppContacts(contacts) {
  try {
    const r = await fetch('/api/whatsapp/block', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ contacts })
    });
    const d = await r.json();
    if (d.ok) {
      if (typeof showToast === 'function') showToast(`Blocked ${d.blocked_added || contacts.length} contact(s).`);
      if (contacts.some(c => c.chat_jid === _waSelectedChat || c.chat_name === _waSelectedChat)) {
        selectWhatsAppContact('', '');
      }
      await loadWhatsAppMessages(false);
      await loadBlockedWhatsAppContacts();
    }
  } catch (_) {}
}

async function unblockWhatsAppContact(jid) {
  try {
    const r = await fetch('/api/whatsapp/unblock', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ contacts: [{ chat_jid: jid }] })
    });
    const d = await r.json();
    if (d.ok) {
      if (typeof showToast === 'function') showToast('Contact unblocked.');
      await loadWhatsAppMessages(false);
      await loadBlockedWhatsAppContacts();
    }
  } catch (_) {}
}

async function loadBlockedWhatsAppContacts() {
  const listEl = document.getElementById('waBlockedList');
  const cntEl = document.getElementById('waBlockedCount');
  if (!listEl) return;
  try {
    const r = await fetch('/api/whatsapp/blocked');
    const d = await r.json();
    const blocked = d.blocked || [];
    if (cntEl) cntEl.textContent = String(blocked.length);
    if (!blocked.length) {
      listEl.innerHTML = '<div style="color:var(--muted);">No blocked contacts.</div>';
      return;
    }
    listEl.innerHTML = blocked.map(b => `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; padding:4px 6px; background:rgba(0,0,0,0.2); border-radius:4px;">
        <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escHtml(b.chat_name || b.chat_jid)}</span>
        <button type="button" class="chip" style="padding:1px 6px; font-size:0.68rem; color:var(--emerald); cursor:pointer;" onclick="unblockWhatsAppContact('${escHtml(b.chat_jid)}')">Unblock</button>
      </div>
    `).join('');
  } catch (_) {}
}

function selectWhatsAppContact(name, jid) {
  _waSelectedChat = name || jid || '';
  _waSelectedJid = jid || '';
  const searchEl = document.getElementById('waSearchInput');
  if (searchEl) searchEl.value = name || '';
  const targetEl = document.getElementById('waSendTarget');
  if (targetEl && (jid || name)) targetEl.value = jid || name;
  const aiBtn = document.getElementById('waAiBriefBtn');
  if (aiBtn) aiBtn.style.display = _waSelectedChat ? 'inline-block' : 'none';
  renderWhatsAppContactsList();
  renderWhatsAppTable();
}

async function draftWhatsAppReply() {
  const target = document.getElementById('waSendTarget')?.value.trim() || _waSelectedJid || _waSelectedChat;
  const bodyEl = document.getElementById('waSendBody');
  if (!target || !bodyEl) {
    if (typeof showToast === 'function') showToast('Select a contact first.', 'error');
    return;
  }
  const prev = bodyEl.placeholder;
  bodyEl.placeholder = 'Drafting reply...';
  try {
    const r = await fetch('/api/whatsapp/draft-reply', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_jid: _waSelectedJid || target, chat_name: _waSelectedChat || target })
    });
    const d = await r.json();
    if (d.ok && d.draft) {
      bodyEl.value = d.draft;
      if (typeof showToast === 'function') showToast(`Draft ready (${d.source || 'ai'})`);
    }
  } catch (_) {}
  bodyEl.placeholder = prev;
}

async function generateWhatsAppAiBrief() {
  const fBrief = document.getElementById('waFilteredBrief');
  if (!fBrief || !_waSelectedChat) return;
  const st = window._waState || {};
  const q = _waSelectedChat.toLowerCase();
  const rows = (st.rows || []).filter(m => `${m.chat_name} ${m.chat_jid} ${m.sender_name}`.toLowerCase().includes(q)).slice(0, 25);
  if (!rows.length) return;
  const transcript = rows.map(r => `[${r.iso_time}] ${r.sender_name || r.direction}: ${r.body}`).join('\n');
  fBrief.innerHTML = '<div class="mono" style="color:var(--gold);">Generating AI summary...</div>';
  try {
    const r = await fetch('/api/copilot/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt: `Summarize this WhatsApp conversation with "${_waSelectedChat}" concisely (key topics, commitments, next action):\n\n${transcript}`,
        mode: 'fast'
      })
    });
    const d = await r.json();
    const summary = (d.answer || d.reply || '').trim() || 'Could not generate AI summary.';
    fBrief.innerHTML = `<div class="mono" style="color:var(--accent); font-weight:700; margin-bottom:4px;">AI CHAT SUMMARY · ${escHtml(_waSelectedChat)}</div><div>${escHtml(summary)}</div>`;
  } catch (_) {
    fBrief.innerHTML = '<span style="color:var(--rose);">AI summary unavailable right now.</span>';
  }
}

function sortWhatsAppMessages(key) {
  const st = window._waState;
  st.sortDir = (st.sortKey === key && st.sortDir === 'asc') ? 'desc' : 'asc';
  st.sortKey = key;
  renderWhatsAppTable();
}

function renderWhatsAppTable() {
  const tbody = document.getElementById('waMessagesTbody');
  if (!tbody) return;
  const q = (document.getElementById('waSearchInput')?.value || '').toLowerCase().trim();
  const st = window._waState;
  let rows = (st.rows || []).filter(m => !q || `${m.chat_name} ${m.sender_name} ${m.direction} ${m.body} ${m.iso_time}`.toLowerCase().includes(q));
  const k = st.sortKey || 'iso_time';
  const dir = st.sortDir === 'asc' ? 1 : -1;
  rows.sort((a, b) => String(a[k] || '').localeCompare(String(b[k] || '')) * dir);

  const fBrief = document.getElementById('waFilteredBrief');
  if (fBrief) {
    if (q) {
      const inCnt = rows.filter(r => r.direction === 'inbound').length;
      const outCnt = rows.filter(r => r.direction === 'outbound').length;
      const latest = rows.slice(0, 5).map(r => `<div><span class="mono" style="color:var(--muted);">[${escHtml(r.iso_time || '')}]</span> <strong>${escHtml(r.sender_name || r.direction || '')}:</strong> ${escHtml(r.body || '')}</div>`).join('');
      fBrief.style.display = 'block';
      fBrief.innerHTML = rows.length
        ? `<div class="mono" style="color:var(--accent); font-weight:700; margin-bottom:4px;">FILTERED BRIEF "${escHtml(q)}" — ${rows.length} msg(s) (${inCnt} in · ${outCnt} out)</div>${latest}`
        : `<span style="color:var(--muted);">No synced WhatsApp messages matching "${escHtml(q)}" yet.</span>`;
    } else {
      fBrief.style.display = 'none';
      fBrief.innerHTML = '';
    }
  }

  tbody.innerHTML = rows.map((m, idx) => `
    <tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
      <td style="padding:6px 4px; text-align:center;"><input type="checkbox" class="row-select-cb" /></td>
      <td style="padding:6px 6px; color:var(--muted);" class="mono">${idx + 1}</td>
      <td style="padding:7px 8px; white-space:nowrap;" class="mono">${escHtml(m.iso_time || '')}</td>
      <td style="padding:7px 8px; font-weight:700; color:var(--accent);">${escHtml(m.chat_name || m.chat_jid || '')}</td>
      <td style="padding:7px 8px;">${escHtml(m.sender_name || '')}</td>
      <td style="padding:7px 8px;" class="mono">${escHtml(m.direction || '')}</td>
      <td style="padding:7px 8px; max-width:460px;">
        ${escHtml(m.body || '')}
        ${m.media_file ? (m.media_type === 'audio'
          ? `<div style="margin-top:4px;"><audio controls preload="none" src="/api/whatsapp/media/${escHtml(m.media_file)}" style="height:28px; max-width:240px;"></audio></div>`
          : `<div style="margin-top:4px;"><a href="/api/whatsapp/media/${escHtml(m.media_file)}" target="_blank" class="chip" style="background:var(--accent-soft); color:var(--accent); text-decoration:none; font-size:0.7rem;">📎 View ${escHtml(m.media_type || 'Media')} ↗</a></div>`) : ''}
      </td>
      <td style="padding:7px 8px; text-align:right; white-space:nowrap;">
        <button type="button" class="chip" style="background:rgba(236,204,104,0.15); color:var(--gold); font-size:0.68rem;" onclick="editWhatsAppMessage(${Number(m.id)})">✏️ Edit</button>
        <button type="button" class="chip" style="background:rgba(255,107,107,0.15); color:#ff6b6b; font-size:0.68rem;" onclick="deleteWhatsAppMessage(${Number(m.id)})">🗑️ Delete</button>
      </td>
    </tr>
  `).join('') || '<tr><td colspan="8" style="padding:12px; color:var(--muted);">No WhatsApp messages synced yet. Run <code>cd aiCodes\\whatsapp_bridge; npm run sync</code> once to link &amp; sync.</td></tr>';
}

async function editWhatsAppMessage(id) {
  const row = (window._waState?.rows || []).find(m => Number(m.id) === Number(id));
  const nextBody = prompt('Edit WhatsApp message / note:', row ? (row.body || '') : '');
  if (nextBody === null) return;
  const r = await fetch('/api/whatsapp/update', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, body: nextBody }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error updating message');
  loadWhatsAppMessages(false);
}

async function sendWhatsAppMessage() {
  const target = (document.getElementById('waSendTarget')?.value || '').trim();
  const body = (document.getElementById('waSendBody')?.value || '').trim();
  if (!target || !body) return alert('Recipient phone/JID and message are required.');
  const r = await fetch('/api/whatsapp/send', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ target, body }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error sending WhatsApp message');
  document.getElementById('waSendBody').value = '';
  if (typeof showToast === 'function') showToast(d.note || '✅ WhatsApp message processed', d.sent_live ? 'success' : 'info');
  loadWhatsAppMessages(false);
}

async function loadOsintLiveStats() {
  try {
    const r = await fetch('/api/osint/stats');
    const d = await r.json();
    if (!d.ok) return;
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = Number(v || 0).toLocaleString(); };
    setTxt('osintTotalClientsCount', d.total_entities || 0);
    setTxt('osintEmailsCount', Math.max(0, Number(d.total_entities || 0) - Number(d.ready_missing_email || 0)));
    setTxt('osintPhonesCount', d.osint_ready || 0);
    setTxt('osintDomainsCount', d.ready_missing_socials || 0);
  } catch (_) {}
}

async function runMultiSkillOsintLaunch() {
  const company = (document.getElementById('osintTargetCompany')?.value || '').trim();
  const phone = (document.getElementById('osintTargetPhone')?.value || '').trim();
  const email = (document.getElementById('osintTargetEmail')?.value || '').trim();
  const domain = (document.getElementById('osintTargetDomain')?.value || '').trim();
  const outBox = document.getElementById('osintOutputBox');

  if (!company && !phone && !email && !domain) {
    return alert('Provide at least one anchor: Full Name/Company, Phone, Email, or Domain.');
  }

  const skills = Array.from(document.querySelectorAll('.osint-skill-chk:checked')).map(c => c.value);
  if (outBox) outBox.textContent = '🧠 Running Multi-Skill Chained Public OSINT...';

  const report = [];
  try {
    if (skills.includes('osint_chain') || !skills.length) {
      const r1 = await fetch('/api/osint/enrich-single-client', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ client_name: company, domain, email, phone }),
      });
      const d1 = await r1.json();
      report.push('=== 1. CHAINED PUBLIC OSINT (skills/osint) ===\n' + JSON.stringify(d1, null, 2));
    }
    if (skills.includes('deep_linkedin') && (company || domain)) {
      const r2 = await fetch('/api/osint/linkedin-search', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: `${company} ${domain}`.trim(), limit: 6 }),
      });
      const d2 = await r2.json();
      report.push('=== 2. DEEP LINKEDIN PUBLIC SCRAPER ===\n' + JSON.stringify(d2, null, 2));
    }
    if (outBox) outBox.textContent = report.join('\n\n');
    loadOsintLiveStats();
    if (typeof showToast === 'function') showToast('✅ Multi-Skill OSINT scan complete', 'success');
  } catch (e) {
    if (outBox) outBox.textContent = 'Error: ' + e.message;
  }
}

async function deleteWhatsAppMessage(id) {
  if (!confirm(`Delete WhatsApp message #${id} from mau.db?`)) return;
  const r = await fetch('/api/whatsapp/delete', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id }),
  });
  const d = await r.json();
  if (!d.ok) return alert(d.detail || 'Error deleting message');
  loadWhatsAppMessages(false);
}
