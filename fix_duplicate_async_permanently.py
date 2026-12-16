import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace any occurrence of multiple asyncs like "async async function" with a single "async function"
c = re.sub(r'(?:async\s+)+async\s+function', 'async function', c)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Permanently fixed duplicate async keyword in index.html!")
