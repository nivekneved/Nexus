import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

for i in range(1, 10):
    pos_start = c.find(f'id="stage-{i}"')
    if pos_start != -1:
        # Find next section tag or end of main
        pos_next = c.find('<section id=', pos_start + 10)
        if pos_next == -1:
            pos_next = c.find('</main>', pos_start)
        section_snippet = c[pos_start:pos_next]
        open_divs = section_snippet.count('<div')
        close_divs = section_snippet.count('</div>')
        open_sec = section_snippet.count('<section')
        close_sec = section_snippet.count('</section>')
        print(f"Stage {i}: divs ({open_divs} open / {close_divs} close), sections ({open_sec} open / {close_sec} close)")
