import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Fix showStage loop to include Stage 8 (i <= 8)
c = c.replace('for (let i = 1; i <= 7; i++)', 'for (let i = 1; i <= 8; i++)')
c = c.replace('i <= 7', 'i <= 8')

# 2. Add syncOverrideUI definition right before loadMorningBrief or toggleCreatorOverride
sync_func_js = """
    function syncOverrideUI(active) {
      const banner = document.getElementById('overrideBanner');
      if (banner) banner.classList.toggle('active', !!active);
      const btn = document.getElementById('panicBtn');
      if (btn) {
        btn.textContent = active ? '⚡ Override Active' : 'Creator Override';
      }
    }
"""

if 'function syncOverrideUI' not in c:
    pos = c.find('function toggleCreatorOverride')
    if pos != -1:
        c = c[:pos] + sync_func_js + "\n    " + c[pos:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Applied fix for syncOverrideUI and Stage 8 loop!")
