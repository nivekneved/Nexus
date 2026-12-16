import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

sections = re.findall(r'<section id="stage-\d+"[\s\S]*?</section>', c)
print(f"Found {len(sections)} sections")
for i, s in enumerate(sections, 1):
    print(f"\n--- STAGE {i} ---")
    hero = re.search(r'<div class="hero">[\s\S]*?</div>\s*</div>', s)
    if hero:
        print("Hero:", hero.group(0)[:200].replace('\n', ' '))
    divs = re.findall(r'<div id="[^"]+"', s)
    print("Inner div IDs:", divs)
