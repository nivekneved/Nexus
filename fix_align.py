import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Fix the alignment and centering issues in the sidebar menu CSS
css_fix = '''    .sidebar-menu {
      flex: 1; overflow-y: auto; padding: 12px 0;
    }
    .menu-group { margin-bottom: 8px; }
    .menu-title {
      font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em;
      color: var(--subtle); padding: 8px 16px; cursor: pointer;
      display: flex; justify-content: space-between; align-items: center;
      user-select: none; text-align: left;
    }
    .menu-title:hover { color: var(--muted); }
    .menu-items {
      display: flex; flex-direction: column; overflow: hidden;
      max-height: 500px; transition: max-height 0.3s ease;
    }
    .menu-group.collapsed .menu-items { max-height: 0; }

    .menu-link {
      padding: 10px 16px 10px 24px; color: var(--muted);
      text-decoration: none; font-size: 0.88rem; font-weight: 500;
      cursor: pointer; transition: background 150ms ease, color 150ms ease;
      display: flex; align-items: center; gap: 8px; border: 0; background: transparent; text-align: left; width: 100%;
    }'''

c = re.sub(r'\.sidebar-menu \{[\s\S]*?\.menu-link\.active \.step-num \{', css_fix + '\n    .menu-link.active { background: var(--bg-card); color: var(--text); border-right: 3px solid var(--accent); font-weight: 600; }\n    .step-num { width: 20px; height: 20px; border-radius: 50%; font-size: 0.7rem; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; background: rgba(128,128,128,0.16); color: var(--muted); flex-shrink: 0; }\n    .menu-link.active .step-num {', c)

# Standardize the menu links to all use left alignment and remove any weird center logic
sidebar_html_start = c.find('<div class="sidebar-menu">')
sidebar_html_end = c.find('</aside>')
sidebar_html = c[sidebar_html_start:sidebar_html_end]

# Remove weird center alignment inline styles if any exist
sidebar_html = re.sub(r'style="[^"]*text-align:\s*center[^"]*"', '', sidebar_html)

# Also fix the inner HTML buttons so they don't center their contents
sidebar_html = re.sub(r'<button class="menu-link"[^>]*>', lambda m: m.group(0).replace('justify-content: center;', ''), sidebar_html)

c = c[:sidebar_html_start] + sidebar_html + c[sidebar_html_end:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
