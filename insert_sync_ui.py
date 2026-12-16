with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

sync_js = """
    function syncOverrideUI(active) {
      const banner = document.getElementById('overrideBanner');
      if (banner) banner.classList.toggle('active', !!active);
      const btn = document.getElementById('panicBtn');
      if (btn) {
        btn.textContent = active ? '⚡ Override Active' : 'Creator Override';
      }
    }

"""

pos = c.find('function loadMorningBrief')
if pos != -1 and 'function syncOverrideUI' not in c:
    c = c[:pos] + sync_js + c[pos:]
    with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
        f.write(c)
    print("Inserted syncOverrideUI successfully!")
else:
    print("Already present or loadMorningBrief not found")
