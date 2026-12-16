import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

sections = [m.group(0) for m in re.finditer(r'<section id=["\']stage-\d+["\']', c)]
print("All stage section tags in index.html:", sections)

# Print parent containers around main
pos_main = c.find('<main>')
print("\nHTML around <main>:")
print(c[pos_main-200:pos_main+200])
