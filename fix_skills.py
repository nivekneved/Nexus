with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

c = c.replace('<span class="step-num" style="background:var(--emerald);color:#fff;">⚡</span> Skill Library', '<span class="step-num" style="background:var(--emerald);color:#fff;">⚡</span> Skills')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
