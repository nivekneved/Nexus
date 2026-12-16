import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

start = c.find('<div class="menu-group" id="grp-dealdesk">')
print(c[start:start+500])
