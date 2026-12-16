with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

import re
print("--- JS function ---")
print(re.search(r'function toggleMenuGroup[\s\S]*?}\n    }', c).group(0))

print("\n--- HTML classes ---")
for m in re.finditer(r'<div class="menu-group" id="grp-[^"]+">', c):
    print(m.group(0))
