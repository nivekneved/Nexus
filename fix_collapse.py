import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Fix the CSS toggle logic
# Ensure we don't have conflicting transition logic, and force the collapsed height to strictly 0 with no padding/margin
css_fix = """
    .menu-items {
      display: flex; flex-direction: column; overflow: hidden;
      max-height: 800px; transition: max-height 0.3s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.3s ease;
      opacity: 1;
    }
    .menu-group.collapsed .menu-items {
      max-height: 0; opacity: 0; pointer-events: none;
    }
"""

c = re.sub(r'\.menu-items \{[\s\S]*?\.menu-group\.collapsed \.menu-items \{ max-height: 0; \}', css_fix, c)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
