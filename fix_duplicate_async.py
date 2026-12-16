with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

c = c.replace('async async function', 'async function')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Fixed duplicate async keyword in index.html!")
