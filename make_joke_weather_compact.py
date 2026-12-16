import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

compact_stage1 = """    <!-- STAGE 1: MORNING BRIEF & SHIELD -->
    <section id="stage-1">
      <div class="hero">
        <div>
          <div class="eyebrow" id="dateLabel">Loading Mauritius Executive Brief...</div>
          <h1 id="greeting">Good morning, Deven</h1>
        </div>
      </div>

      <div class="bento">
        <!-- 1. Daily Morning Joke Card (Compact span-6) -->
        <div class="card span-6" style="grid-column: span 6; padding: 14px 16px; background: linear-gradient(135deg, rgba(212,175,55,0.08) 0%, rgba(16,185,129,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head" style="margin-bottom:6px;">
            <span class="card-title" style="color:var(--accent); font-size:0.85rem;">Daily Morning Joke</span>
            <span class="badge" style="background:var(--accent-soft);color:var(--accent); font-size:0.72rem;">Start with a smile</span>
          </div>
          <div id="dailyJokeBox" style="font-size:0.92rem; font-weight:500; line-height:1.45; color:var(--text);">
            Loading morning humor...
          </div>
        </div>

        <!-- 2. Mauritius Weather & Cyclone Warning Alert Card (Compact span-6) -->
        <div class="card span-6" style="grid-column: span 6; padding: 14px 16px;">
          <div class="card-head" style="margin-bottom:6px;">
            <span class="card-title" style="font-size:0.85rem;">Mauritius Weather &amp; Warning Status</span>
            <span class="badge" id="mauAlertBadge" style="font-size:0.72rem;">Checking MMS...</span>
          </div>
          <div id="mauAlertBanner" style="padding:6px 10px; border-radius:8px; background:rgba(128,128,128,0.06); border:1px solid var(--border);">
            <div id="mauAlertTitle" style="font-weight:700; font-size:0.88rem; margin-bottom:2px;">Fetching live weather data...</div>
            <div id="mauAlertDetails" style="font-size:0.8rem; color:var(--muted); line-height:1.3;">—</div>
          </div>
        </div>

        <!-- 3. Active Projects & Cloud Infrastructure Telemetry -->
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
    c = c[:st1_pos] + compact_stage1 + "\n\n    " + c[st2_pos:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated Morning Joke and Mauritius Weather into compact side-by-side span-6 cards successfully!")
