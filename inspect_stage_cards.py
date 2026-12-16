import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

for stage_num in range(1, 9):
    pos = c.find(f'id="stage-{stage_num}"')
    if pos != -1:
        end_pos = c.find('</section>', pos)
        stage_html = c[pos:end_pos]
        cards = re.findall(r'<span class="card-title">([^<]+)</span>', stage_html)
        print(f"Stage {stage_num} Card Titles:", cards)
