import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

sections = re.findall(r'<section id="stage-\d+".*?>.*?</section>', c, re.DOTALL)
for i, s in enumerate(sections):
    print(f'Stage {i+1} length: {len(s)}')
