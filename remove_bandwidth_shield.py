import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Pattern to find and remove Bandwidth Shield card
bw_pattern = r'<!-- 3\. Creator Business Brief \(Bandwidth Shield\) -->[\s\S]*?</div>\s*</div>\s*</div>'

c = re.sub(bw_pattern, '', c)

# Update Mauritius Weather card to span 12 columns full width
c = c.replace(
    '<!-- 2. Mauritius Weather & Cyclone Warning Alert Card -->\n        <div class="card span-6" style="grid-column: span 6;">',
    '<!-- 2. Mauritius Weather & Cyclone Warning Alert Card -->\n        <div class="card span-12" style="grid-column: span 12;">'
)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Removed Bandwidth Shield card and updated Weather card to full width successfully!")
