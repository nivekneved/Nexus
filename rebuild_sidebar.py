import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

new_sidebar = """
    <div class="sidebar-menu">

      <button class="menu-link active" onclick="showStage(1, this)" style="background:var(--bg-card); margin: 0 8px 8px 8px; border-radius: 6px; border-left: 3px solid var(--emerald); font-weight: 600;">
        Morning Brief
      </button>

      <div class="menu-group" id="grp-dealdesk">
        <div class="menu-title" onclick="toggleMenuGroup('grp-dealdesk')">
          Deal Desk <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="showStage(2, this); setDealTab('outreach', this)">4-Sentence Outreach</button>
          <button class="menu-link" onclick="showStage(2, this); setDealTab('audit', this)">48h IT Audit (Rs 35k)</button>
          <button class="menu-link" onclick="showStage(2, this); setDealTab('license', this)">14-Day White-Label</button>
        </div>
      </div>

      <div class="menu-group" id="grp-advisory">
        <div class="menu-title" onclick="toggleMenuGroup('grp-advisory')">
          Advisory <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="showStage(3, this); setAdvTab('audit', this)">Risk Auditor</button>
          <button class="menu-link" onclick="showStage(3, this); setAdvTab('sow', this)">Contract (SOW)</button>
        </div>
      </div>

      <div class="menu-group" id="grp-ipstudio">
        <div class="menu-title" onclick="toggleMenuGroup('grp-ipstudio')">
          IP Studio <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="showStage(4, this); setStudioTab('dealroom', this)">EN/FR Deal Room</button>
          <button class="menu-link" onclick="showStage(4, this); setStudioTab('repo', this)">Repo Scanner</button>
          <button class="menu-link" onclick="showStage(4, this); setStudioTab('factory', this)">Playbooks</button>
          <button class="menu-link" onclick="showStage(4, this); setStudioTab('ios', this)">iOS Cloud Build</button>
        </div>
      </div>

      <div class="menu-group" id="grp-quant">
        <div class="menu-title" onclick="toggleMenuGroup('grp-quant')">
          Quant & Audit <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="showStage(5, this); setQuantTab('risk', this)">Risk Calculator</button>
          <button class="menu-link" onclick="showStage(5, this); setQuantTab('screen', this)">Market Screener</button>
          <button class="menu-link" onclick="showStage(5, this); setQuantTab('backtest', this)">SMA Backtester</button>
          <button class="menu-link" onclick="showStage(5, this); setQuantTab('audit', this)">Weekly Audit</button>
        </div>
      </div>

      <div class="menu-group" id="grp-content">
        <div class="menu-title" onclick="toggleMenuGroup('grp-content')">
          Content & Synergy <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="showStage(6, this); setContentTab('post', this)">Post Writer</button>
          <button class="menu-link" onclick="showStage(6, this); setContentTab('video', this)">Video Script</button>
          <button class="menu-link" onclick="showStage(6, this); setContentTab('repurpose', this)">Viral Hooks</button>
          <button class="menu-link" onclick="showStage(6, this); setContentTab('brief', this)">Brand Brief</button>
          <button class="menu-link" onclick="showStage(6, this); setContentTab('monetize', this)">Sales Assets</button>
        </div>
      </div>

      <button class="menu-link" onclick="showStage(7, this)" style="background:var(--bg-card); margin: 0 8px 8px 8px; border-radius: 6px;">
        Job Applications
      </button>

      <button class="menu-link" onclick="showStage(8, this)" style="background:var(--bg-card); margin: 0 8px 8px 8px; border-radius: 6px;">
        Skills
      </button>

      <div class="menu-group" id="grp-sys" style="margin-top:24px;">
        <div class="menu-title" onclick="toggleMenuGroup('grp-sys')" style="background:rgba(212, 175, 55, 0.15); color:var(--accent);">
          System Controls <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" id="paperBtn" onclick="openMorningPaper()">Morning Paper</button>
          <button class="menu-link" onclick="speakBrief()">Speak Brief</button>
          <a class="menu-link" href="/local-ai/" target="_blank">Voice Studio</a>
          <button class="menu-link" id="themeBtn" onclick="toggleTheme()">Toggle Theme</button>
        </div>
      </div>

      <div class="menu-group" id="grp-danger" style="margin-top:24px;">
        <div class="menu-title" onclick="toggleMenuGroup('grp-danger')" style="background:rgba(244, 63, 94, 0.15); color:var(--rose);">
          Danger Zone <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" style="color:var(--amber);" id="panicBtn" onclick="toggleCreatorOverride()">Creator Override</button>
          <button class="menu-link" style="color:var(--rose);" onclick="killAllNow()">KILL ALL</button>
        </div>
      </div>
    </div>
"""

start = c.find('<div class="sidebar-menu">')
end = c.find('</aside>')
if start != -1 and end != -1:
    c = c[:start] + new_sidebar + c[end:]

# Update the CSS for precise left-alignment without centered flex issues
css_fix = """
    .sidebar-menu { flex: 1; overflow-y: auto; padding: 12px 0; }
    .menu-group { margin-bottom: 2px; }
    .menu-title {
      font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;
      color: var(--text); padding: 10px 16px; cursor: pointer;
      display: flex; align-items: center; /* No space-between */
      user-select: none; text-align: left; background: var(--bg-card);
      font-weight: 600; border-radius: 6px; margin: 0 8px 4px 8px;
      transition: background 150ms ease;
    }
    .menu-title .grp-icon { margin-left: auto; font-size: 0.7rem; opacity: 0.7; }
    .menu-title:hover { background: rgba(128,128,128,0.1); }

    .menu-items {
      display: flex; flex-direction: column; overflow: hidden;
      max-height: 800px; transition: max-height 0.3s ease;
    }
    .menu-group.collapsed .menu-items { max-height: 0; }

    .menu-link {
      padding: 8px 16px 8px 24px; color: var(--subtle);
      text-decoration: none; font-size: 0.85rem; font-weight: 500;
      cursor: pointer; transition: background 150ms ease, color 150ms ease;
      display: flex; align-items: center; border: 0; background: transparent; text-align: left; width: 100%;
    }
    .menu-link:hover { color: var(--text); background: rgba(128,128,128,0.04); }
    .menu-link.active {
      color: var(--accent); background: rgba(128,128,128,0.06); font-weight: 600;
      border-left: 3px solid var(--accent); padding-left: 21px;
    }
"""

c = re.sub(r'\.sidebar-menu \{[\s\S]*?\.menu-link\.active \.dot\.empty \{[^}]*\}', css_fix, c)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
