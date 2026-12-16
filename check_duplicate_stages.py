import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

matches = re.findall(r'id=["\']stage-\d+["\']', c)
print("All stage section IDs in index.html:", matches)

# Find positions of all stage-2 occurrences
pos_list = [m.start() for m in re.finditer(r'id=["\']stage-2["\']', c)]
print("Stage-2 positions:", pos_list)
