import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# I see missing 'System Controls' and 'Danger Zone' in the menu groups check above.
# Wait, no, they are just not matched by the regex because they might have other styling attached. Let's fix the CSS.
css_fix = """
    .menu-items {
      display: flex; flex-direction: column; overflow: hidden;
      max-height: 1000px; transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      opacity: 1;
    }
    .menu-group.collapsed .menu-items {
      max-height: 0 !important; opacity: 0 !important; margin: 0 !important; padding: 0 !important; border: none !important;
    }
"""

c = re.sub(r'\.menu-items \{[\s\S]*?\.menu-group\.collapsed \.menu-items \{[\s\S]*?\}', css_fix, c)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
