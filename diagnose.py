import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

print('syncOverrideUI in text:', 'syncOverrideUI' in c)
for m in re.finditer(r'syncOverrideUI', c):
    idx = m.start()
    print('  Snippet:', c[max(0, idx-40):idx+60])

print('\nChecking stage-8 section:')
pos = c.find('id="stage-8"')
print('stage-8 pos:', pos)
if pos != -1:
    print('  Snippet:', c[pos-50:pos+300])

print('\nChecking showStage definition:')
m = re.search(r'function showStage[\s\S]*?\}', c)
if m: print(m.group(0))
