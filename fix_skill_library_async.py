with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

c = c.replace('function loadSkillLibrary()', 'async function loadSkillLibrary()')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Fixed loadSkillLibrary async syntax!")
