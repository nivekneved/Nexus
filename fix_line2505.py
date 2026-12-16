with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if line.strip() == 'async':
        continue
    new_lines.append(line)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Deleted line with standalone async successfully!")
