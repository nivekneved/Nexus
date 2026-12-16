with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Fix detached async from loadMorningBrief
c = c.replace('async\n    function syncOverrideUI', 'function syncOverrideUI')
c = c.replace('async\r\n    function syncOverrideUI', 'function syncOverrideUI')
c = c.replace('function loadMorningBrief()', 'async function loadMorningBrief()')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Fixed async syntax error on loadMorningBrief!")
