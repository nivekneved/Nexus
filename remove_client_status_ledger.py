import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Find Client Status Ledger card in Stage 2 and remove it
ledger_card_pattern = r'<!-- Live Client Status Table -->[\s\S]*?</table>\s*</div>\s*</div>'
c = re.sub(ledger_card_pattern, '', c)

# Fallback string replace if regex pattern misses
ledger_str = '<div class="card span-12" style="grid-column: span 12;">\n          <div class="card-head">\n            <span class="card-title">Client Status Ledger</span>'
if ledger_str in c:
    pos = c.find(ledger_str)
    pos_end = c.find('</div>\n        </div>\n      </div>\n    </section>', pos)
    if pos_end != -1:
        c = c[:pos] + c[pos_end + len('</div>\n        </div>'):]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Removed Client Status Ledger card from Stage 2 successfully!")
