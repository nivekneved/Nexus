import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace Stage 1 HTML with perfectly clean & balanced div hierarchy
perfect_stage1 = """    <!-- STAGE 1: MORNING BRIEF & SHIELD -->
    <section id="stage-1">
      <div class="hero">
        <div>
          <div class="eyebrow" id="dateLabel">Loading Mauritius Executive Brief...</div>
          <h1 id="greeting">Good morning, Deven</h1>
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

        <!-- 3b. Active Projects & Cloud Infrastructure Telemetry -->
        <div class="card span-12" style="grid-column: span 12;">
          <div class="card-head">
            <span class="card-title">Active Projects &amp; Infrastructure Telemetry (TravelLounge, Med360, Enn Revenn Sourir)</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">3 Core Projects Online</span>
          </div>
          <div id="activeProjectsInfraGrid" style="display:grid; grid-template-columns: repeat(3, 1fr); gap:12px;">
            <div style="font-size:0.86rem; color:var(--muted); font-style:italic;">Loading infrastructure telemetry...</div>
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

        <!-- 5. Approvals & System Execution -->
        <div class="card span-12" style="grid-column: span 12;">
          <div class="card-head">
            <span class="card-title">Approvals Waiting</span>
            <span class="badge" id="approvalBadge">0 pending</span>
          </div>
          <div id="approvalsBody" style="font-size:0.88rem;color:var(--muted);line-height:1.5;">
            All clear. External emails, WhatsApp broadcasts, and payments pause here if manually flagged for your 1-click sign-off.
          </div>
        </div>
      </div>
    </section>"""

st1_pos = c.find('<!-- STAGE 1: MORNING BRIEF & SHIELD -->')
st2_pos = c.find('<!-- STAGE 2: CLIENT STATUS & MULTI-INPUT INTAKE -->')

if st1_pos != -1 and st2_pos != -1:
    c = c[:st1_pos] + perfect_stage1 + "\n\n    " + c[st2_pos:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Rewrote Stage 1 with perfectly balanced HTML divs!")
