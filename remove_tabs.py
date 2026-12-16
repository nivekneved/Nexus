import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

c = re.sub(r'<div class="tab-row">[\s\S]*?</button>\s*</div>', '', c)
c = c.replace('<div class="tab-row">', '')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
