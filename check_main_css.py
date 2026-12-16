import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

pos_main = c.find('main {')
print("main CSS rules:")
while pos_main != -1:
    end = c.find('}', pos_main)
    print(c[pos_main:end+1])
    pos_main = c.find('main {', end)
