import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

m = re.search(r'<div class="sidebar-menu">[\s\S]*?</aside>', c)
if m:
    print(m.group(0))
else:
    print("Not found")
