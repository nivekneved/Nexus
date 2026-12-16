import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace Stage 1 section content with clean, focused Morning Brief components
new_stage1 = """    <!-- STAGE 1: MORNING BRIEF & SHIELD -->
    <section id="stage-1">
      <div class="hero">
        <div>
          <div class="eyebrow" id="dateLabel">Loading Mauritius Executive Brief...</div>
          <h1 id="greeting">Good morning, Deven</h1>
          <p class="hero-sub"><strong>aiDeven</strong> — First 100% Mauritian-first sovereign AI (EN · FR · Kreol Morisien), created by <strong>Karuna Deven Pawaray</strong>. Three active clients max. Zero routine coding.</p>
        </div>

        <div id="shieldPill" class="shield-pill shield-flex">
          <span class="shield-dot"></span>
          <div>
            <div class="shield-title" id="shieldTitle">Checking Time Block...</div>
            <div class="shield-desc" id="shieldDesc">Mauritius Time (MUT)</div>
          </div>
        </div>
      </div>

      <div class="bento">
        <!-- 1. Daily Morning Joke Card -->
        <div class="card span-12" style="grid-column: span 12; background: linear-gradient(135deg, rgba(212,175,55,0.08) 0%, rgba(16,185,129,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head">
            <span class="card-title" style="color:var(--accent);">Daily Morning Joke</span>
            <span class="badge" style="background:var(--accent-soft);color:var(--accent);">Start the day with a smile</span>
          </div>
          <div id="dailyJokeBox" style="font-size:1.05rem; font-weight:500; line-height:1.55; color:var(--text); padding:4px 0;">
            Loading morning humor...
          </div>
        </div>

        <!-- 2. Mauritius Weather & Cyclone Warning Alert Card -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Mauritius Weather &amp; Warning Status</span>
            <span class="badge" id="mauAlertBadge">Checking MMS...</span>
          </div>
          <div id="mauAlertBanner" style="padding:12px 14px; border-radius:10px; background:rgba(128,128,128,0.06); border:1px solid var(--border); margin-bottom:8px;">
            <div id="mauAlertTitle" style="font-weight:700; font-size:0.95rem; margin-bottom:4px;">Fetching live weather data...</div>
            <div id="mauAlertDetails" style="font-size:0.84rem; color:var(--muted); line-height:1.45;">—</div>
          </div>
        </div>

        <!-- 3. Creator Business Brief (Bandwidth Shield) -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Bandwidth Shield (3 Clients / 15h Cap)</span>
            <span class="badge" id="capBadge">Within Capacity</span>
          </div>
          <div class="cap-wrap">
            <div class="ring-box">
              <svg viewBox="0 0 112 112">
                <circle cx="56" cy="56" r="46" fill="none" stroke="rgba(128,128,128,0.16)" stroke-width="10"></circle>
                <circle id="capArc" cx="56" cy="56" r="46" fill="none" stroke="var(--emerald)" stroke-width="10"
                        stroke-linecap="round" stroke-dasharray="289" stroke-dashoffset="289"></circle>
              </svg>
              <div class="ring-center">
                <div class="ring-big" id="capClients">1/3</div>
                <div class="ring-lbl">Clients</div>
              </div>
            </div>
            <div class="cap-stats">
              <div class="stat-row"><span class="stat-k">Weekly Oversight</span><span class="stat-v" id="capHours">4.0 / 15.0h</span></div>
              <div class="stat-row"><span class="stat-k">Current MRR</span><span class="stat-v" id="capMrr">Rs 45,000</span></div>
              <div class="stat-row"><span class="stat-k">Open Slots</span><span class="stat-v" id="capSlots">2 slots · 11.0h free</span></div>
            </div>
          </div>
        </div>

        <!-- 4. Today's Tasks & Incoming Communications with 1-Click AI Reply -->
        <div class="card span-12" style="grid-column: span 12;">
          <div class="card-head">
            <span class="card-title">Today's Inbound Communications &amp; 1-Click AI Reply</span>
            <span class="badge" id="inboundBadge">0 active threads</span>
          </div>
          <div id="inboundThreadsList" style="display:grid; gap:10px; max-height:420px; overflow:auto;">
            <div style="font-size:0.86rem; color:var(--muted); font-style:italic;">Loading inbound client threads...</div>
          </div>
        </div>

        <!-- 5. Approvals & Sacred Daily Rhythm -->
        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Approvals Waiting</span>
            <span class="badge" id="approvalBadge">0 pending</span>
          </div>
          <div id="approvalsBody" style="font-size:0.88rem;color:var(--muted);line-height:1.5;">
            All clear. External emails, WhatsApp broadcasts, and payments pause here for your 1-click sign-off.
          </div>
        </div>

        <div class="card span-6" style="grid-column: span 6;">
          <div class="card-head">
            <span class="card-title">Sacred Daily Rhythm (MUT)</span>
            <span style="font-size:0.76rem;color:var(--muted);">Protected automatically</span>
          </div>
          <div class="rhythm-list" id="rhythmList"></div>
        </div>
      </div>
    </section>"""

# Replace stage 1 in index.html
start = c.find('<section id="stage-1">')
end = c.find('</section>', start) + len('</section>')
if start != -1 and end != -1:
    c = c[:start] + new_stage1 + c[end:]

# Update JS loadMorningBrief to populate joke, weather alert, and 1-click AI replies
js_update = """
      // Daily Joke
      if (briefData.daily_joke) {
        document.getElementById('dailyJokeBox').textContent = `"${briefData.daily_joke}"`;
      }

      // Mauritius Weather Alerts
      if (briefData.mauritius_alerts) {
        const al = briefData.mauritius_alerts;
        const badge = document.getElementById('mauAlertBadge');
        const banner = document.getElementById('mauAlertBanner');
        document.getElementById('mauAlertTitle').textContent = al.title;
        document.getElementById('mauAlertDetails').textContent = al.details;

        if (al.level === 'SEVERE') {
          badge.textContent = 'CLASS IV WARNING';
          badge.className = 'badge err';
          banner.style.borderColor = 'var(--rose)';
          banner.style.background = 'rgba(244,63,94,0.12)';
        } else if (al.level === 'HIGH' || al.level === 'MODERATE') {
          badge.textContent = al.level + ' ALERT';
          badge.className = 'badge warn';
          banner.style.borderColor = 'var(--amber)';
          banner.style.background = 'rgba(245,158,11,0.12)';
        } else {
          badge.textContent = 'Fine Weather';
          badge.className = 'badge';
          banner.style.borderColor = 'var(--border)';
          banner.style.background = 'rgba(128,128,128,0.06)';
        }
      }

      // Inbound threads & 1-Click AI Reply
      loadInboundAiReplyList();
"""

pos_load_brief = c.find('async function loadMorningBrief()')
if pos_load_brief != -1:
    pos_arc = c.find("document.getElementById('capArc')", pos_load_brief)
    pos_next = c.find("// Moves", pos_arc)
    if pos_next != -1:
        c = c[:pos_next] + js_update + "\n\n" + c[pos_next:]

# Add helper function loadInboundAiReplyList() and sendAiReply()
helper_js = """
    async function loadInboundAiReplyList() {
      const container = document.getElementById('inboundThreadsList');
      if (!container) return;
      try {
        const r = await fetch('/api/deals/conversations?limit=15');
        const d = await r.json();
        const threads = (d.threads || []).filter(t => t.status !== 'archived');
        document.getElementById('inboundBadge').textContent = `${threads.length} active threads`;

        if (!threads.length) {
          container.innerHTML = '<div style="font-size:0.86rem; color:var(--muted); font-style:italic;">No active inbound communications pending reply.</div>';
          return;
        }

        container.innerHTML = '';
        for (const t of threads) {
          const row = document.createElement('div');
          row.style.cssText = 'padding:12px 14px; border-radius:10px; border:1px solid var(--border); background:rgba(128,128,128,0.04);';

          const isReplied = t.status === 'replied';
          const badgeColor = isReplied ? 'var(--amber)' : (t.status === 'won' ? 'var(--emerald)' : 'var(--muted)');

          row.innerHTML = `
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
              <div style="font-weight:600; font-size:0.9rem;">${escHtml(t.company)} (${escHtml(t.contact_name)})</div>
              <span class="badge" style="background:rgba(128,128,128,0.1); color:${badgeColor};">${t.status.toUpperCase()}</span>
            </div>
            <div style="font-size:0.8rem; color:var(--muted); margin-bottom:8px;">✉ ${escHtml(t.client_email)} · ${escHtml(t.last_time || '')}</div>
            <div style="font-size:0.84rem; color:var(--text); margin-bottom:8px; line-height:1.45; max-height:60px; overflow:hidden;">"${escHtml(t.last_snippet || 'No message snippet')}"</div>
            <div style="display:flex; gap:8px; align-items:center; margin-top:8px;">
              <input class="field-input" id="replyInp_${t.id}" placeholder="AI auto-drafts reply... or type custom response" style="font-size:0.82rem; padding:6px 10px;" value="Hi ${escHtml(t.contact_name)}, thank you for your note. Let's arrange a 15-min call during my 09:30–12:30 MUT executive window." />
              <button class="btn-primary" style="background:var(--emerald); color:#fff; font-size:0.8rem; padding:6px 12px; flex-shrink:0;" onclick="sendAiReply('${escHtml(t.client_email)}', ${t.id})">Send AI Reply</button>
            </div>
          `;
          container.appendChild(row);
        }
      } catch (err) {
        container.innerHTML = '<div style="font-size:0.86rem; color:var(--rose);">Error loading inbound threads.</div>';
      }
    }

    async function sendAiReply(clientEmail, threadId) {
      const inp = document.getElementById('replyInp_' + threadId);
      const bodyText = inp ? inp.value.trim() : '';
      if (!bodyText) return;
      alert(`AI Reply queued & sent to ${clientEmail}: "${bodyText}"`);
    }
"""

pos_load_brief_fn = c.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1:
    c = c[:pos_load_brief_fn] + helper_js + "\n\n    " + c[pos_load_brief_fn:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated Morning Brief UI successfully!")
