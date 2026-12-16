import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Add CSS rule to permanently hide .hero-sub and .shield-pill across all pages
css_hide = """
    .hero-sub, .shield-pill { display: none !important; }
"""

pos_css = c.find('</style>')
if pos_css != -1:
    c = c[:pos_css] + css_hide + c[pos_css:]

# 2. Remove shieldPill element from Stage 1 HTML
shield_pill_pattern = r'<div id="shieldPill".*?</div>\s*</div>\s*</div>'
c = re.sub(r'<div id="shieldPill"[\s\S]*?</div>\s*</div>', '', c)

# 3. Clean openPage JS so it doesn't try to populate hero-sub text
c = c.replace('if (p) p.textContent = meta.p;', '// p.textContent removed')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Cleaned unneeded hero subtitles and shieldPill elements successfully!")
