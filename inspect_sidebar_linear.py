with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

start = c.find('<div class="sidebar-menu">')
end = c.find('</aside>')
print(c[start:end])
