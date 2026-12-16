import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

st1_start = c.find('<section id="stage-1">')
st1_end = c.find('</section>', st1_start) + len('</section>')

st1_html = c[st1_start:st1_end]

depth = 0
lines = st1_html.splitlines()
for idx, l in enumerate(lines, 1):
    opens = l.count('<div')
    closes = l.count('</div>')
    depth += (opens - closes)
    if opens or closes:
        print(f"Line {idx:3d} [Depth {depth:2d}] (+{opens}/-{closes}): {l.strip()[:80]}")
