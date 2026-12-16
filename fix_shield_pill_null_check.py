with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

old_pill_js = """// Shield pill
      const tb = briefData.time_block;
      const pill = document.getElementById('shieldPill');
      pill.className = 'shield-pill ' + (tb.status === 'PROTECTED_OFFLINE_BLOCK' ? 'shield-protected' : tb.status === 'EXECUTIVE_WINDOW_OK' ? 'shield-exec' : 'shield-flex');
      document.getElementById('shieldTitle').textContent = tb.block;
      document.getElementById('shieldDesc').textContent = tb.action;"""

new_pill_js = """// Shield pill
      const tb = briefData.time_block;
      const pill = document.getElementById('shieldPill');
      if (pill) {
        pill.className = 'shield-pill ' + (tb.status === 'PROTECTED_OFFLINE_BLOCK' ? 'shield-protected' : tb.status === 'EXECUTIVE_WINDOW_OK' ? 'shield-exec' : 'shield-flex');
        const st = document.getElementById('shieldTitle');
        const sd = document.getElementById('shieldDesc');
        if (st) st.textContent = tb.block;
        if (sd) sd.textContent = tb.action;
      }"""

c = c.replace(old_pill_js, new_pill_js)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Made shieldPill null-safe in loadMorningBrief successfully!")
