with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

c = c.replace('async\n    function syncOverrideUI', 'function syncOverrideUI')
c = c.replace('async\n\n    function syncOverrideUI', 'function syncOverrideUI')
c = c.replace('async\n', '\n')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Cleaned standalone async!")
