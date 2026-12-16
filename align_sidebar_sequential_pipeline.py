import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Define 100% sequential, clean sidebar HTML following the exact 9-step client acquisition lifecycle
sequential_sidebar = """
    <div class="sidebar-menu">
      <button class="menu-link active" onclick="showStage(1, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; border-left: 3px solid var(--emerald); font-weight: 600;">
        1. Morning Brief
      </button>

      <button class="menu-link" onclick="showStage(2, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        2. Client Status (Intake Hub)
      </button>

      <button class="menu-link" onclick="showStage(9, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        3. Target Intelligence (OSINT)
      </button>

      <button class="menu-link" onclick="showStage(4, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        4. Client Detail Sheet
      </button>

      <button class="menu-link" onclick="showStage(6, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        5. Value Pitch &amp; Proposals
      </button>

      <button class="menu-link" onclick="showStage(3, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        6. Advisory &amp; Contracts (SOW/MSA)
      </button>

      <button class="menu-link" onclick="showStage(5, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        7. Quant &amp; Risk Stewardship
      </button>

      <button class="menu-link" onclick="showStage(7, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        8. Job Applications
      </button>

      <button class="menu-link" onclick="showStage(8, this)" style="background:var(--bg-card); margin: 0 8px 6px 8px; border-radius: 6px; font-weight: 600;">
        9. Skills &amp; Task Launcher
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
          <button class="menu-link" style="color:var(--amber);" id="panicBtn" onclick="toggleCreatorOverride()">Creator Override Active</button>
          <button class="menu-link" style="color:var(--rose);" onclick="killAllNow()">KILL ALL</button>
        </div>
      </div>
    </div>
"""

pos_start = c.find('<div class="sidebar-menu">')
pos_end = c.find('</aside>')
if pos_start != -1 and pos_end != -1:
    c = c[:pos_start] + sequential_sidebar + c[pos_end:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Aligned sidebar menu into 100% sequential step-by-step acquisition lifecycle successfully!")
