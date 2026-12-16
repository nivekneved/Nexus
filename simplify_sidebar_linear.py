import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace the sidebar with flat, clean, non-collapsible main links matching the linear workflow
linear_sidebar = """
    <div class="sidebar-menu">
      <button class="menu-link active" onclick="showStage(1, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; border-left: 3px solid var(--emerald); font-weight: 600;">
        Morning Brief
      </button>

      <button class="menu-link" onclick="showStage(2, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        Find New Clients
      </button>

      <button class="menu-link" onclick="openPage('deal-outreach', this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        Target Intelligence (OSINT)
      </button>

      <button class="menu-link" onclick="openPage('st-dealroom', this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        Client Detail Sheet
      </button>

      <button class="menu-link" onclick="openPage('ct-monetize', this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        Value Pitch & Proposals
      </button>

      <button class="menu-link" onclick="showStage(7, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        Job Applications
      </button>

      <button class="menu-link" onclick="showStage(8, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        Skills
      </button>

      <div class="menu-group" id="grp-sys" style="margin-top:20px;">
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

      <div class="menu-group" id="grp-danger" style="margin-top:16px;">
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
    c = c[:start] + linear_sidebar + c[end:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Simplified sidebar menu to flat linear workflow successfully!")
