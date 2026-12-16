import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Remove the floating partner dock entirely
c = re.sub(r'<div class="partner-dock">[\s\S]*?</div>\s*</div>', '', c)
c = re.sub(r'<div class="partner-dock">[\s\S]*?</button>\s*</div>', '', c)
c = re.sub(r'<div class="partner-dock">[\s\S]*?</section>', '</section>', c)

# Use triple quotes for Python replacement safely
new_sidebar = """
    <div class="sidebar-menu">
      <div class="menu-group" id="grp-core">
        <div class="menu-title" onclick="toggleMenuGroup('grp-core')"><span class="dot" style="background:var(--emerald);"></span> Core Stages <span class="grp-icon">▼</span></div>
        <div class="menu-items">
          <button class="menu-link active" onclick="showStage(1, this)"><span class="dot empty"></span> Morning Brief</button>

          <div class="menu-group" id="grp-dealdesk">
            <div class="menu-title sub" onclick="toggleMenuGroup('grp-dealdesk')"><span class="dot empty"></span> Deal Desk <span class="grp-icon">▼</span></div>
            <div class="menu-items">
              <button class="menu-link" onclick="showStage(2, this); setDealTab('outreach', this)">4-Sentence Outreach</button>
              <button class="menu-link" onclick="showStage(2, this); setDealTab('audit', this)">48h IT Audit (Rs 35k)</button>
              <button class="menu-link" onclick="showStage(2, this); setDealTab('license', this)">14-Day White-Label</button>
            </div>
          </div>

          <div class="menu-group" id="grp-advisory">
            <div class="menu-title sub" onclick="toggleMenuGroup('grp-advisory')"><span class="dot empty"></span> Advisory <span class="grp-icon">▼</span></div>
            <div class="menu-items">
              <button class="menu-link" onclick="showStage(3, this); setAdvTab('audit', this)">Risk Auditor</button>
              <button class="menu-link" onclick="showStage(3, this); setAdvTab('sow', this)">Contract (SOW)</button>
            </div>
          </div>

          <div class="menu-group" id="grp-ipstudio">
            <div class="menu-title sub" onclick="toggleMenuGroup('grp-ipstudio')"><span class="dot empty"></span> IP Studio <span class="grp-icon">▼</span></div>
            <div class="menu-items">
              <button class="menu-link" onclick="showStage(4, this); setStudioTab('dealroom', this)">EN/FR Deal Room</button>
              <button class="menu-link" onclick="showStage(4, this); setStudioTab('repo', this)">Repo Scanner</button>
              <button class="menu-link" onclick="showStage(4, this); setStudioTab('factory', this)">Playbooks</button>
              <button class="menu-link" onclick="showStage(4, this); setStudioTab('ios', this)">iOS Cloud Build</button>
            </div>
          </div>

          <div class="menu-group" id="grp-quant">
            <div class="menu-title sub" onclick="toggleMenuGroup('grp-quant')"><span class="dot empty"></span> Quant & Audit <span class="grp-icon">▼</span></div>
            <div class="menu-items">
              <button class="menu-link" onclick="showStage(5, this); setQuantTab('risk', this)">Risk Calculator</button>
              <button class="menu-link" onclick="showStage(5, this); setQuantTab('screen', this)">Market Screener</button>
              <button class="menu-link" onclick="showStage(5, this); setQuantTab('backtest', this)">SMA Backtester</button>
              <button class="menu-link" onclick="showStage(5, this); setQuantTab('audit', this)">Weekly Audit</button>
            </div>
          </div>

          <div class="menu-group" id="grp-content">
            <div class="menu-title sub" onclick="toggleMenuGroup('grp-content')"><span class="dot empty"></span> Content & Synergy <span class="grp-icon">▼</span></div>
            <div class="menu-items">
              <button class="menu-link" onclick="showStage(6, this); setContentTab('post', this)">Post Writer</button>
              <button class="menu-link" onclick="showStage(6, this); setContentTab('video', this)">Video Script</button>
              <button class="menu-link" onclick="showStage(6, this); setContentTab('repurpose', this)">Viral Hooks</button>
              <button class="menu-link" onclick="showStage(6, this); setContentTab('brief', this)">Brand Brief</button>
              <button class="menu-link" onclick="showStage(6, this); setContentTab('monetize', this)">Sales Assets</button>
            </div>
          </div>

          <button class="menu-link" onclick="showStage(7, this)"><span class="dot empty"></span> Job Applications</button>
          <button class="menu-link" onclick="showStage(8, this)"><span class="dot empty"></span> Skills</button>
        </div>
      </div>

      <div class="menu-group" id="grp-sys" style="margin-top:24px;">
        <div class="menu-title" onclick="toggleMenuGroup('grp-sys')"><span class="dot" style="background:var(--accent);"></span> System Controls <span class="grp-icon">▼</span></div>
        <div class="menu-items">
          <button class="menu-link" id="paperBtn" onclick="openMorningPaper()"><span class="dot empty"></span> Morning Paper</button>
          <button class="menu-link" onclick="speakBrief()"><span class="dot empty"></span> Speak Brief</button>
          <a class="menu-link" href="/local-ai/" target="_blank"><span class="dot empty"></span> Voice Studio</a>
          <button class="menu-link" id="themeBtn" onclick="toggleTheme()"><span class="dot empty"></span> Toggle Theme</button>
        </div>
      </div>

      <div class="menu-group" id="grp-danger" style="margin-top:24px;">
        <div class="menu-title" onclick="toggleMenuGroup('grp-danger')"><span class="dot" style="background:var(--rose);"></span> Danger Zone <span class="grp-icon">▼</span></div>
        <div class="menu-items">
          <button class="menu-link" style="color:var(--amber);" id="panicBtn" onclick="toggleCreatorOverride()"><span class="dot empty"></span> Creator Override</button>
          <button class="menu-link" style="color:var(--rose);" onclick="killAllNow()"><span class="dot empty"></span> KILL ALL</button>
        </div>
      </div>
    </div>
"""

start = c.find('<div class="sidebar-menu">')
end = c.find('</aside>')
if start != -1 and end != -1:
    c = c[:start] + new_sidebar + c[end:]

# Update the CSS for the dot and precise left-alignment without padding oddities
css_fix = """
    .sidebar-menu { flex: 1; overflow-y: auto; padding: 12px 0; }
    .menu-group { margin-bottom: 2px; }
    .menu-title {
      font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;
      color: var(--text); padding: 10px 16px; cursor: pointer;
      display: flex; justify-content: space-between; align-items: center;
      user-select: none; text-align: left; background: var(--bg-card);
      font-weight: 600; border-radius: 6px; margin: 0 8px 4px 8px;
      transition: background 150ms ease;
    }
    .menu-title:hover { background: rgba(128,128,128,0.1); }
    .menu-title.sub {
      background: transparent; color: var(--muted); padding: 8px 16px; font-size: 0.75rem; margin: 0; border-radius: 0;
    }
    .menu-title.sub:hover { color: var(--text); background: rgba(128,128,128,0.04); }

    .menu-items {
      display: flex; flex-direction: column; overflow: hidden;
      max-height: 800px; transition: max-height 0.3s ease;
    }
    .menu-group.collapsed .menu-items { max-height: 0; }

    .menu-link {
      padding: 8px 16px 8px 24px; color: var(--subtle);
      text-decoration: none; font-size: 0.85rem; font-weight: 500;
      cursor: pointer; transition: background 150ms ease, color 150ms ease;
      display: flex; align-items: center; gap: 10px; border: 0; background: transparent; text-align: left; width: 100%;
    }
    .menu-group .menu-group .menu-link {
      padding-left: 44px; font-size: 0.8rem;
    }
    .menu-link:hover { color: var(--text); background: rgba(128,128,128,0.04); }
    .menu-link.active {
      color: var(--accent); background: rgba(128,128,128,0.06); font-weight: 600;
    }
    .dot {
      width: 8px; height: 8px; border-radius: 50%; background: var(--accent); flex-shrink: 0;
    }
    .dot.empty {
      background: transparent; border: 1px solid var(--subtle);
    }
    .menu-link.active .dot.empty { background: var(--accent); border-color: var(--accent); }
"""

c = re.sub(r'\.sidebar-menu \{[\s\S]*?\.menu-link\.active \.step-num \{', css_fix, c)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
