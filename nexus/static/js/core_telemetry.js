
(function installSmartFetchDedup() {
  const origFetch = window.fetch.bind(window);
  const inFlight = new Map();
  const ttlCache = new Map();
  const TTL_MS = 15000;
  window.fetch = function(input, init) {
    const method = ((init && init.method) || 'GET').toUpperCase();
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    if (method !== 'GET') {
      ttlCache.clear();
      return origFetch(input, init);
    }
    if (!url.startsWith('/api/') || url.startsWith('/api/sites/uptime-signal')) {
      return origFetch(input, init);
    }
    const now = Date.now();
    const cached = ttlCache.get(url);
    if (cached && (now - cached.ts) < TTL_MS) {
      return Promise.resolve(cached.resp.clone());
    }
    if (inFlight.has(url)) {
      return inFlight.get(url).then(r => r.clone());
    }
    const p = origFetch(input, init).then(r => {
      inFlight.delete(url);
      if (r.ok) ttlCache.set(url, { ts: Date.now(), resp: r.clone() });
      return r;
    }).catch(err => {
      inFlight.delete(url);
      throw err;
    });
    inFlight.set(url, p);
    return p.then(r => r.clone());
  };
})();

function escHtml(val) {
  return String(val == null ? '' : val)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

const apiPostJson = (url, body) =>
  fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });

function safeUrl(url) {
  const s = String(url == null ? '' : url).trim();
  return /^https?:\/\//i.test(s) ? escHtml(s) : '#';
}

function showToast(message, type = 'info', duration = 4000) {
  const container = document.getElementById('toastContainer');
  if (!container) {
    console.log(`[TOAST ${type.toUpperCase()}]: ${message}`);
    return;
  }

  const toast = document.createElement('div');
  toast.className = 'toast-item';
  toast.style.cssText = `
    background: #11141c;
    color: #e2e8f0;
    border: 1px solid ${type === 'success' ? '#2ed573' : type === 'error' ? '#ff4757' : type === 'warning' ? '#eccc68' : type === 'loading' ? '#70a1ff' : '#1e2433'};
    border-left: 4px solid ${type === 'success' ? '#2ed573' : type === 'error' ? '#ff4757' : type === 'warning' ? '#eccc68' : type === 'loading' ? '#70a1ff' : '#2ed573'};
    padding: 12px 16px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-family: 'Inter', sans-serif;
    box-shadow: 0 10px 30px rgba(0,0,0,0.8);
    pointer-events: auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  `;

  const icon = type === 'success' ? '✅' : type === 'error' ? '❌' : type === 'warning' ? '⚠️' : type === 'loading' ? '⏳' : 'ℹ️';

  toast.innerHTML = `
    <div style="display:flex; align-items:center; gap:8px;">
      <span style="font-size:1.1rem;">${icon}</span>
      <span style="line-height:1.4;">${escHtml(message)}</span>
    </div>
    <button style="background:none; border:none; color:#8b9bb4; cursor:pointer; font-size:0.9rem;" onclick="this.parentElement.remove()">✕</button>
  `;

  container.appendChild(toast);

  if (type !== 'loading' && duration > 0) {
    setTimeout(() => {
      if (toast.parentElement) toast.remove();
    }, duration);
  }

  return toast;
}

const PAGE_META = {
      'target-intel': { stage: 9, eyebrow: 'Target Intelligence · OSINT Reconnaissance', h1: 'Target Intelligence & OSINT Reconnaissance', p: 'Perform technical OSINT reconnaissance on any corporate target. Live DNS TXT/MX deliverability audits, SSL subdomain discovery, web tech stack fingerprinting, and automated sales angle generation.' },

      'client-status': { stage: 2, eyebrow: 'Client Intake & Auto-Enrichment', h1: 'Client Status & Multi-Input Intake' },
      'deal-outreach': { stage: 6, tabFunc: () => setContentTab('monetize'), eyebrow: 'Value Pitch · Warm Executive Outreach', h1: '4-Sentence Warm Executive Outreach' },
      'deal-audit': { stage: 2, tabFunc: () => setDealTab('audit'), eyebrow: 'Deal Desk · Audit Offer', h1: '48-Hour Executive IT Architecture Audit', p: 'Package flat-fee 48-hour IT & Vendor Risk Audits (Rs 35,000 flat fee).' },
      'deal-license': { stage: 2, tabFunc: () => setDealTab('license'), eyebrow: 'Deal Desk · Software Licensing', h1: '14-Day White-Label Turnkey Deployment', p: 'Pitch battle-tested software assets (TravelTech, WhatsApp, Med360) in 14 days.' },

      'adv-audit': { stage: 3, tabFunc: () => setAdvTab('audit'), eyebrow: 'Advisory · Vendor Risk', h1: 'Vendor & PR Risk Auditor', p: 'Blunt executive RAG scorecard checking vendor lock-in, over-engineering, and DPA 2017 compliance.' },
      'adv-sow': { stage: 3, tabFunc: () => setAdvTab('sow'), eyebrow: 'Advisory · Retainers', h1: 'Fractional CTO Statement of Work (SOW)', p: 'Bilingual (EN/FR) monthly retainer agreements excluding routine hands-on coding.' },

      'st-dealroom': { stage: 4, tabFunc: () => setStudioTab('dealroom'), eyebrow: 'IP Studio · Commercial Pitch', h1: 'EN/FR Commercial Deal Room', p: '1-page commercial pitch, SaaS license & IP buyout pricing (MUR / USD / EUR), and 10-min demo script.' },
      'st-repo': { stage: 4, tabFunc: () => setStudioTab('repo'), eyebrow: 'IP Studio · Codebase Extraction', h1: 'Repo Architecture & White-Label Sanitizer', p: 'Scan local folders to generate ARCHITECTURE.md with Mermaid diagrams or white-label tenant config templates.' },
      'st-factory': { stage: 4, tabFunc: () => setStudioTab('factory'), eyebrow: 'IP Studio · SaaS Factory', h1: '1-Day Micro-SaaS & Executive Playbooks', p: 'Turn operational bottlenecks into coding-agent MVP specs or 1-page executive playbooks.' },
      'st-ios': { stage: 4, tabFunc: () => setStudioTab('ios'), eyebrow: 'IP Studio · Mobile Builds', h1: 'Cloud iOS (EAS) Plan & Technical ROI Translator', p: 'Mac-free Expo EAS cloud iOS build checklist and EN/FR technical-to-ROI sales converter.' },

      'q-risk': { stage: 5, tabFunc: () => setQuantTab('risk'), eyebrow: 'Quant Lab · Capital Preservation', h1: '1–2% Strict Position Risk Calculator', p: 'Calculate exact share quantity and stop-loss sizing with strict 2.0% risk clamping.' },
      'q-screen': { stage: 5, tabFunc: () => setQuantTab('screen'), eyebrow: 'Quant Lab · Market Screener', h1: 'Local Technical Indicator Screener', p: 'Screen stocks locally for SMA20/50 crossovers, RSI14 momentum, and ATR14 volatility.' },
      'q-backtest': { stage: 5, tabFunc: () => setQuantTab('backtest'), eyebrow: 'Quant Lab · Backtester', h1: 'SMA Crossover Strategy Backtester', p: 'Run historical simulation on SPY or custom tickers reporting Sharpe, Max Drawdown, and Slippage.' },
      'q-audit': { stage: 5, tabFunc: () => setQuantTab('audit'), eyebrow: 'Quant Lab · Executive Leverage', h1: 'Weekly Leverage & Energy Audit', p: 'Classify tasks into High-Leverage Ownership vs. Low-Leverage Execution to delegate or drop.' },

      'ct-post': { stage: 6, tabFunc: () => setContentTab('post'), eyebrow: 'Content Studio · Social Publishing', h1: 'Executive Post Writer & 0–100 Grader', p: 'Write and grade executive EN/FR social posts on scroll-stop hook, numbers, and zero-fluff authority.' },
      'ct-video': { stage: 6, tabFunc: () => setContentTab('video'), eyebrow: 'Content Studio · Video Production', h1: '9:16 Vertical Video Storyboarder', p: 'Create 45s scene-by-scene script breakdowns with live phone preview and local voiceover.' },
      'ct-repurpose': { stage: 6, tabFunc: () => setContentTab('repurpose'), eyebrow: 'Content Studio · Growth Hooks', h1: 'Viral Hooks & 5-Day Repurposer', p: 'Generate 6 proven executive hooks (EN/FR) and repurpose a core thesis into a 5-day week plan.' },
      'ct-brief': { stage: 6, tabFunc: () => setContentTab('brief'), eyebrow: 'Content Studio · Brand System', h1: 'Shared Brand Brief Settings', p: 'Configure persistent brand positioning, target audience, core offers, and default CTAs.' },
      'ct-monetize': { stage: 6, tabFunc: () => setContentTab('monetize'), eyebrow: 'Content Studio · Revenue Assets', h1: 'Enterprise Sales Asset Monetizer', p: 'Generate B2B Video Sales Letters, Board Briefing PDFs, Whitepapers, and LinkedIn Sales Sequences.' }
    };

    function openPage(pageKey, btn) {
      const meta = PAGE_META[pageKey];
      if (!meta) return;
      showStage(meta.stage, btn);

      const stageEl = document.getElementById('stage-' + meta.stage);
      if (stageEl) {
        const eyebrow = stageEl.querySelector('.eyebrow');
        const h1 = stageEl.querySelector('h1');
        const p = stageEl.querySelector('.hero-sub');
        if (eyebrow) eyebrow.textContent = meta.eyebrow;
        if (h1) h1.textContent = meta.h1;
        // p.textContent removed
      }

      if (typeof meta.tabFunc === 'function') {
        meta.tabFunc();
      }

      // Explicit Page Isolation Rules to eliminate redundant card clutter
      if (meta.stage === 3) {
        // Advisory isolation
        const auditCard = document.getElementById('advAuditCard');
        const sowCard = document.getElementById('advSowCard');
        if (auditCard && sowCard) {
          if (pageKey === 'adv-audit') {
            auditCard.style.display = 'block'; auditCard.style.gridColumn = 'span 12';
            sowCard.style.display = 'none';
          } else {
            auditCard.style.display = 'none';
            sowCard.style.display = 'block'; sowCard.style.gridColumn = 'span 12';
          }
        }
      }

      if (meta.stage === 5) {
        // Quant & Audit isolation
        const quantCard = document.getElementById('quantLabCard');
        const auditCard = document.getElementById('weeklyAuditCard');
        if (quantCard && auditCard) {
          if (pageKey === 'q-audit') {
            quantCard.style.display = 'none';
            auditCard.style.display = 'block'; auditCard.style.gridColumn = 'span 12';
          } else {
            quantCard.style.display = 'block'; quantCard.style.gridColumn = 'span 12';
            auditCard.style.display = 'none';
          }
        }
      }

      if (meta.stage === 6) {
        // Content Studio isolation
        const studioCard = document.getElementById('contentStudioCard');
        const synergyCard = document.getElementById('synergyEngineCard');
        const logCard = document.getElementById('synergyLogCard');
        if (studioCard && synergyCard) {
          if (pageKey === 'synergy') {
            studioCard.style.display = 'none';
            synergyCard.style.display = 'block'; synergyCard.style.gridColumn = 'span 6';
            if (logCard) { logCard.style.display = 'block'; logCard.style.gridColumn = 'span 6'; }
          } else {
            studioCard.style.display = 'block'; studioCard.style.gridColumn = 'span 12';
            synergyCard.style.display = 'none';
            if (logCard) logCard.style.display = 'none';
          }
        }
      }
    }

function renderTelemetryInstruments(infraData, localTime) {
  try {
    const el = document.getElementById('telemetrySummary');
    if (el && infraData) {
      el.textContent = JSON.stringify(infraData);
    }
  } catch (e) {
    // suppress
  }
}

function startLiveTelemetryLoop() {
  // Safe background telemetry heartbeat
}

async function loadNewsTicker(force = false) {
  const newsText = document.getElementById('mauNewsText');
  if (!newsText) return;
  if (!force && window._newsLoadedOnce) return;
  if (window._newsInFlight) return window._newsInFlight;
  window._newsInFlight = (async () => {
    try {
      const res = await fetch('/api/news/mauritius');
      const data = await res.json();
      window._newsLoadedOnce = true;
    if (data && data.sources && data.sources.length > 0) {
      let headlines = [];
      data.sources.forEach(src => {
        if (src.headlines && src.headlines.length > 0) {
          src.headlines.forEach(h => headlines.push({ title: h.title, url: h.url, source: src.source }));
        }
      });
      if (headlines.length > 0) {
        let index = 0;
        const updateHeadline = () => {
          const item = headlines[index % headlines.length];
          newsText.innerHTML = `<a href="${safeUrl(item.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--text); text-decoration:none; font-weight:500;" title="${escHtml(item.source)}">${escHtml(item.title)}</a> <span style="font-size:0.68rem; color:var(--accent); font-weight:600; margin-left:4px;">[${escHtml(item.source)}]</span>`;
          index++;
        };
        updateHeadline();
        if (!window._newsTickerInterval) {
          window._newsTickerInterval = setInterval(updateHeadline, 7000);
        }
      } else {
        newsText.textContent = "Live Headlines Stream Active (Le Mauricien / L'Express / Défi Média).";
      }
    } else {
      newsText.textContent = "Live Headlines Stream Active (Le Mauricien / L'Express / Défi Média).";
    }
  } catch (err) {
    newsText.textContent = "Live Headlines Stream Active (Le Mauricien / L'Express / Défi Média).";
  } finally {
    window._newsInFlight = null;
  }
  })();
  return window._newsInFlight;
}

function _renderBriefHeaderAndShield(d) {
  const dl = document.getElementById('dateLabel'); if (dl) dl.textContent = `${d.date_label} · ${d.local_time} MUT`;
  const gr = document.getElementById('greeting'); if (gr) gr.textContent = `${d.date_label} — ${d.local_time} MUT`;
  const tb = d.time_block;
  const pill = document.getElementById('shieldPill');
  if (pill && tb) {
    pill.className = 'shield-pill ' + (tb.status === 'PROTECTED_OFFLINE_BLOCK' ? 'shield-protected' : tb.status === 'EXECUTIVE_WINDOW_OK' ? 'shield-exec' : 'shield-flex');
    const st = document.getElementById('shieldTitle');
    const sd = document.getElementById('shieldDesc');
    if (st) st.textContent = tb.block;
    if (sd) sd.textContent = tb.action;
  }
}

function _renderBriefCapacity(c) {
  if (!c) return;
  const cc = document.getElementById('capClients'); if (cc) cc.textContent = `${c.active_clients}/${c.max_clients}`;
  const ch = document.getElementById('capHours'); if (ch) ch.textContent = `${c.active_weekly_hours.toFixed(1)} / ${c.max_weekly_hours.toFixed(1)}h`;
  const cm = document.getElementById('capMrr'); if (cm) cm.textContent = `Rs ${Number(c.current_mrr.mur).toLocaleString()} ($${Number(c.current_mrr.usd).toLocaleString()})`;
  const cs = document.getElementById('capSlots'); if (cs) cs.textContent = `${c.remaining_client_slots} open · ${c.remaining_weekly_hours}h free`;
  const ca = document.getElementById('capArc');
  if (ca) {
    const pct = Math.min(1, c.active_clients / Math.max(1, c.max_clients));
    ca.style.strokeDashoffset = String(289 * (1 - pct));
  }
  const capBadge = document.getElementById('capBadge');
  if (capBadge) {
    capBadge.textContent = c.decision === 'WITHIN_CAPACITY' ? 'Within Capacity' : 'Hard Cap Alert';
    if (c.decision !== 'WITHIN_CAPACITY') capBadge.classList.add('warn');
  }
}

function _renderBriefWeatherAndHoliday(al, cal) {
  if (al) {
    const badge = document.getElementById('mauAlertBadge');
    const banner = document.getElementById('mauAlertBanner');
    const titleEl = document.getElementById('mauAlertTitle');
    const detailsEl = document.getElementById('mauAlertDetails');
    if (banner) banner.title = `${al.title || ''} — ${al.details || ''}`.trim();
    if (al.level === 'SEVERE') {
      if (badge) { badge.textContent = 'CLASS IV WARNING'; badge.className = 'badge err'; }
      if (titleEl) { titleEl.textContent = al.title; titleEl.style.display = 'inline'; }
      if (detailsEl) detailsEl.textContent = al.details;
      if (banner) { banner.style.borderColor = 'var(--rose)'; banner.style.background = 'rgba(244,63,94,0.12)'; }
    } else if (al.level === 'HIGH' || al.level === 'MODERATE') {
      if (badge) { badge.textContent = al.level + ' ALERT'; badge.className = 'badge warn'; }
      if (titleEl) { titleEl.textContent = al.title; titleEl.style.display = 'inline'; }
      if (detailsEl) detailsEl.textContent = al.details;
      if (banner) { banner.style.borderColor = 'var(--amber)'; banner.style.background = 'rgba(245,158,11,0.12)'; }
    } else {
      if (badge) { badge.textContent = 'Fine Weather'; badge.className = 'badge'; }
      if (titleEl) { titleEl.textContent = al.title; titleEl.style.display = 'none'; }
      const compactDetails = (al.details || '').replace(/^Fine weather across Mauritius\s*·\s*/i, '').replace(/Temperature:\s*/i, '').replace(/Wind:\s*/i, '');
      if (detailsEl) detailsEl.textContent = compactDetails || 'Mauritius OK';
      if (banner) { banner.style.borderColor = 'var(--border)'; banner.style.background = 'rgba(128,128,128,0.06)'; }
    }
  }
  if (cal) {
    const calBadge = document.getElementById('mauCalBadge');
    const calDetails = document.getElementById('mauCalDetails');
    if (calBadge && calDetails) {
      if (cal.is_public_holiday) {
        calBadge.textContent = 'Public Holiday';
        calBadge.className = 'badge warn';
        calDetails.textContent = `${cal.public_holiday_name} · ${cal.school_status}`;
      } else {
        calBadge.textContent = cal.school_status;
        calBadge.className = 'badge';
        calDetails.textContent = cal.next_public_holiday ? `Next: ${cal.next_public_holiday}` : (cal.is_school_holiday ? 'No holiday today' : 'Regular day');
      }
    }
  }
}

function _renderBriefMovesAndRhythm(d) {
  const ml = document.getElementById('movesList');
  if (ml && d.top_moves) {
    ml.innerHTML = '';
    for (const m of d.top_moves) {
      const div = document.createElement('div');
      div.className = 'move-item';
      div.innerHTML = `<div><div class="move-title">${escHtml(m.title)}</div><div class="move-sub">${escHtml(m.subtitle)}</div></div>`;
      const btn = document.createElement('button');
      btn.className = 'btn-primary';
      btn.textContent = 'Prepare';
      btn.onclick = () => runMove(m.action_skill, m.action_tool, m.action_args, m.title);
      div.appendChild(btn);
      ml.appendChild(div);
    }
  }
  const rl = document.getElementById('rhythmList');
  if (rl && d.sacred_blocks) {
    rl.innerHTML = '';
    for (const b of d.sacred_blocks) {
      const row = document.createElement('div');
      row.className = 'rhythm-row ' + (b.protected ? 'protected' : 'exec');
      row.innerHTML = `<span>${escHtml(b.name)}</span><span class="rhythm-time">${escHtml(b.start)}–${escHtml(b.end)}</span>`;
      rl.appendChild(row);
    }
  }
  const pend = d.pending_approvals || [];
  const ab = document.getElementById('approvalBadge'); if (ab) ab.textContent = `${pend.length} pending`;
  if (pend.length > 0) {
    const body = document.getElementById('approvalsBody');
    if (body) {
      body.innerHTML = pend.map(p =>
        `<div style="margin-bottom:8px;"><strong>${escHtml(p.tool)}</strong> — <button class="btn-primary" onclick="resolveApp('${escHtml(p.id)}',true)">Approve</button> <button class="btn-ghost" onclick="resolveApp('${escHtml(p.id)}',false)">Deny</button></div>`
      ).join('');
    }
  }
  if (d.pulse) {
    const pc = document.getElementById('pulseCompanies'); if (pc) pc.textContent = Number(d.pulse.mau_companies).toLocaleString();
    const pa = document.getElementById('pulseAgents'); if (pa) pa.textContent = d.pulse.working_agents;
    const pl = document.getElementById('pulseLeads'); if (pl) pl.textContent = d.pulse.leads_in_pipeline;
    const ps = document.getElementById('pulseSkills'); if (ps) ps.textContent = d.pulse.active_skills;
  }
}

async function loadMorningBrief() {
  if (window._briefInFlight) return window._briefInFlight;
  window._briefInFlight = (async () => {
    try {
      const r = await fetch('/api/brief/morning');
      briefData = await r.json();
      syncOverrideUI(briefData.creator_override);
      _renderBriefHeaderAndShield(briefData);
      _renderBriefCapacity(briefData.capacity);
      if (briefData.active_projects_infra) {
        renderTelemetryInstruments(briefData.active_projects_infra, briefData.local_time || '');
        startLiveTelemetryLoop();
      }
      _renderBriefWeatherAndHoliday(briefData.mauritius_alerts, briefData.mauritius_calendar);
      if (typeof loadAiClientEmails === 'function') loadAiClientEmails();
      _renderBriefMovesAndRhythm(briefData);
      renderMorningInteractions(briefData.interactions || [], briefData.interaction_counts || {});
    } finally {
      window._briefInFlight = null;
    }
  })();
  return window._briefInFlight;
}

    function renderMorningInteractions(rows, counts) {
      const b = document.getElementById('interSummaryBadge');
      if (b) {
        if (counts && typeof counts.active === 'number') {
          b.textContent = `${counts.active} active · ${counts.sent || 0} sent · ${counts.replied || 0} replied · ${counts.failed || 0} failed · ${counts.archived || 0} archived`;
        } else {
          b.textContent = `${rows.length} shown`;
        }
      }
      const list = document.getElementById('morningInterList');
      if (!list) return;
      list.innerHTML = '';
      const selAll = document.getElementById('interSelectAll');
      if (selAll) selAll.checked = false;
      if (!rows.length) {
        list.innerHTML = '<div class="prospect-row"><div class="prospect-name">No active interactions</div><div class="prospect-meta">Sent deals, job applications, and WhatsApp follow-ups appear here with live status.</div></div>';
        return;
      }
      for (const t of rows) {
        const st = (t.status || 'sent').toLowerCase();
        const stLabel = st === 'replied' ? '🔥 REPLIED' : (st === 'won' ? '✓ WON' : (st === 'failed' ? '✗ FAILED' : (st === 'archived' ? '🗄 ARCHIVED' : '✓ SENT')));
        const row = document.createElement('div');
        row.className = 'prospect-row';
        row.style.cursor = 'default';
        row.innerHTML =
          `<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">` +
            `<label style="display:flex;align-items:center;gap:10px;cursor:pointer;flex:1;min-width:220px;">` +
              `<input type="checkbox" class="inter-cb" value="${escHtml(t.client_email)}" />` +
              `<div><div class="prospect-name">${escHtml(t.company)} <span class="badge${st === 'failed' || st === 'archived' ? ' warn' : ''}" style="font-size:0.68rem;padding:2px 8px;margin-left:6px;">${stLabel}</span></div>` +
              `<div class="prospect-meta">✉ ${escHtml(t.client_email)} · ${t.msg_count || 1} msg(s) · ${escHtml(t.last_time || '')} · ${escHtml((t.last_preview || '').slice(0, 90))}</div></div>` +
            `</label>` +
            `<div style="display:flex;gap:6px;flex-shrink:0;">` +
              `<button class="chip" onclick="jumpToThread('${escHtml(t.client_email)}')">💬 Open</button>` +
              (st !== 'archived' ? `<button class="chip" style="border-color:var(--amber);color:var(--amber);" onclick="archiveOneInteraction('${escHtml(t.client_email)}')">Archive</button>` : '') +
            `</div>` +
          `</div>`;
        list.appendChild(row);
      }
    }

    async function loadMorningInteractions() {
      const showArch = document.getElementById('interShowArch').checked;
      const r = await fetch(`/api/deals/conversations?include_archived=${showArch ? 'true' : 'false'}`);
      const d = await r.json();
      renderMorningInteractions(d.threads || [], null);
    }

    function toggleSelectAllInteractions(checked) {
      document.querySelectorAll('.inter-cb').forEach(cb => { cb.checked = checked; });
    }

    async function archiveOneInteraction(emailAddr) {
      await fetch('/api/deals/conversations/archive-bulk', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ emails: [emailAddr] })
      });
      loadMorningBrief(); loadSkillLibrary();
    }

    async function archiveSelectedInteractions() {
      const emails = Array.from(document.querySelectorAll('.inter-cb:checked')).map(cb => cb.value);
      if (!emails.length) return;
      await fetch('/api/deals/conversations/archive-bulk', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ emails })
      });
      loadMorningBrief(); loadSkillLibrary();
    }

    function jumpToThread(emailAddr) {
      showStage(2, document.querySelectorAll('.menu-link')[1]);
      openConversationThread(emailAddr);
    }

    async function resolveApp(id, ok) {
      await fetch(`/api/guard/approve/${id}?approved=${ok}`, { method: 'POST' });
      loadMorningBrief(); loadSkillLibrary();
    }

    // Toggle menu group
    function toggleMenuGroup(groupId) {
      const grp = document.getElementById(groupId);
      grp.classList.toggle('collapsed');
      const icon = grp.querySelector('.grp-icon');
      if (grp.classList.contains('collapsed')) {
        icon.textContent = '▶';
      } else {
        icon.textContent = '▼';
      }
    }

    function toggleRubriqueSection(forceCollapsed) {
      const grid = document.getElementById('rubriqueCardsGrid');
      const icon = document.getElementById('rubriqueToggleIcon');
      if (!grid) return;
      const shouldCollapse = typeof forceCollapsed === 'boolean'
        ? forceCollapsed
        : grid.style.display !== 'none';
      grid.style.display = shouldCollapse ? 'none' : 'grid';
      if (icon) icon.textContent = shouldCollapse ? '▶' : '▼';
      try { localStorage.setItem('rubriqueCollapsed', shouldCollapse ? '1' : '0'); } catch (_) {}
    }

    function toggleActiveProductsSection(forceCollapsed) {
      const body = document.getElementById('activeProductsBody');
      const icon = document.getElementById('activeProductsToggleIcon');
      if (!body) return;
      const shouldCollapse = typeof forceCollapsed === 'boolean'
        ? forceCollapsed
        : body.style.display !== 'none';
      body.style.display = shouldCollapse ? 'none' : 'block';
      if (icon) icon.textContent = shouldCollapse ? '▶' : '▼';
      try { localStorage.setItem('activeProductsCollapsed', shouldCollapse ? '1' : '0'); } catch (_) {}
    }

    function _restoreCollapsedSections() {
      try {
        if (localStorage.getItem('rubriqueCollapsed') === '1') toggleRubriqueSection(true);
        if (localStorage.getItem('activeProductsCollapsed') === '1') toggleActiveProductsSection(true);
      } catch (_) {}
    }

    // Toggle Sidebar
    function toggleSidebar() {
      const sidebar = document.getElementById('sidebar');
      const topbarMini = document.getElementById('topbarMini');
      sidebar.classList.toggle('closed');
      if (sidebar.classList.contains('closed')) {
        topbarMini.classList.remove('hidden');
      } else {
        topbarMini.classList.add('hidden');
      }
    }

    // Adjust UI if window resizes
    window.addEventListener('resize', () => {
      if (window.innerWidth <= 820) {
        document.getElementById('sidebar').classList.add('closed');
        document.getElementById('topbarMini').classList.remove('hidden');
      } else {
        document.getElementById('sidebar').classList.remove('closed');
        document.getElementById('topbarMini').classList.add('hidden');
      }
    });

    // On-demand only: no recurring background polling for briefs/emails (webapp client monitor runs separately)
    // Initial loadMorningBrief() + loadSkillLibrary() run inside bootAiDevenApp() after all modules load.

function toggleTelemetryCardMin(prodId) {
  const body = document.getElementById('teleBody_' + prodId);
  const icon = document.getElementById('teleIcon_' + prodId);
  if (body) {
    const isHidden = body.style.display === 'none';
    body.style.display = isHidden ? 'block' : 'none';
    if (icon) icon.textContent = isHidden ? '▲' : '▼';
  }
}

function closeTelemetryCard(prodId) {
  const body = document.getElementById('teleBody_' + prodId);
  if (body) {
    const parent = body.closest('div');
    if (parent) parent.style.display = 'none';
  }
}

async function submitVerifiedPaymentForm() {
  const clientName = (document.getElementById('payClientName')?.value || '').trim();
  const amt = parseFloat(document.getElementById('payAmountMur')?.value || '0');
  const provider = document.getElementById('payProvider')?.value || 'MCB_JUICE';
  const txRef = (document.getElementById('payTxRef')?.value || '').trim();
  const notice = document.getElementById('payNoticeBox');

  if (!amt || amt <= 0) {
    alert('Please enter a valid payment amount in MUR.');
    return;
  }
  if (!txRef || txRef.length < 4) {
    alert('Please enter a valid payment transaction reference #.');
    return;
  }

  if (notice) notice.innerHTML = '⚡ Verifying payment reference with provider...';

  try {
    const r = await fetch('/api/copilot/run/payment_gateway/record_verified_payment', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lead_id: 1, offer_id: 1, amount_mur: amt, provider: provider, transaction_reference: txRef })
    });
    const d = await r.json();

    if (d.ok && d.result && d.result.ok) {
      if (notice) notice.innerHTML = `<span style="color:var(--emerald);">✓ Payment Verified &amp; Recorded: Rs ${amt.toLocaleString()} MUR (Ref: ${txRef}).</span>`;
      logAiThought('Verifying official payment provider reference in database and calculating net cashflow after fees.', 'payment_gateway.record_verified_payment', { amount_mur: amt, provider: provider, ref: txRef }, { status: 'verified', net_mur: amt });
      document.getElementById('payAmountMur').value = '';
      document.getElementById('payTxRef').value = '';
      loadInboundAiReplyList();
      loadRevenueMetrics();
    } else {
      const err = (d.result && d.result.error) || d.error || 'Payment verification failed.';
      if (notice) notice.innerHTML = `<span style="color:var(--rose);">${err}</span>`;
    }
  } catch (err) {
    if (notice) notice.innerHTML = '<span style="color:var(--rose);">Error verifying payment.</span>';
  }
}

async function scoreAndGenerateAssetForm() {
  const title = (document.getElementById('oppTitle')?.value || '').trim();
  const demand = parseInt(document.getElementById('oppDemand')?.value || '8');
  const wtp = parseInt(document.getElementById('oppWtp')?.value || '8');
  const price = floatVal(document.getElementById('oppPrice')?.value || '35000');
  const days = parseInt(document.getElementById('oppDays')?.value || '7');
  const resultBox = document.getElementById('oppResultBox');

  if (!title) {
    alert('Offer / Product Name required.');
    return;
  }

  if (resultBox) resultBox.innerHTML = '⚡ Scoring opportunity &amp; generating HTML landing page asset...';

  try {
    const r = await fetch('/api/copilot/run/revenue_engine/score_opportunity', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: title, description: 'Commercial offer', demand: demand, willingness_to_pay: wtp, time_to_sale_days: days, delivery_complexity: 3, profit_margin_pct: 85.0 })
    });
    const d = await r.json();

    if (d.ok && d.result && d.result.ok) {
      const score = d.result.score;
      const viable = d.result.is_viable;

      // Generate LP HTML
      const rLp = await fetch('/api/copilot/run/revenue_engine/generate_landing_page', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ offer_name: title, price_mur: price, value_proposition: 'Turnkey architecture & flat-fee audit.', target_audience: 'Executive Directors' })
      });
      const dLp = await rLp.json();
      const lpFile = (dLp.result && dLp.result.file_path) ? dLp.result.file_path.split('\\').pop().split('/').pop() : 'landing_page.html';

      if (resultBox) {
        resultBox.innerHTML = `<span style="color:var(--emerald);">✓ Opportunity Score: <strong>${score}/10</strong> (Viable: ${viable}).<br/>Generated HTML Landing Page: <code>output/landing_pages/${lpFile}</code></span>`;
      logAiThought(`Evaluating commercial viability for '${title}'. Calculated Score = ${score}/10 (Viable: ${viable}). Generating real dark-mode HTML sales landing page.`, 'revenue_engine.generate_landing_page', { title, price_mur: price }, { score: score, viable: viable, file_path: `output/landing_pages/${lpFile}` });
      }
    }
  } catch (err) {
    if (resultBox) resultBox.innerHTML = '<span style="color:var(--rose);">Error scoring opportunity.</span>';
  }
}

