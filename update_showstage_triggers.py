with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

showstage_code = """function showStage(num, btn) {
      document.querySelectorAll('.menu-link').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      for (let i = 1; i <= 9; i++) {
        const stageEl = document.getElementById('stage-' + i);
        if (stageEl) stageEl.style.display = num === i ? 'block' : 'none';
      }
      if (num === 1) loadMorningBrief();
      if (num === 2) loadClientStatusLedger();
      if (num === 4) { loadClientsDirectory(); loadDealRoomOffers(); }
      if (num === 8) loadJobsList();
      if (num === 9) loadSkillLibrary();
    }"""

pos1 = c.find('function showStage(')
if pos1 != -1:
    pos2 = c.find('function toggleMenuGroup(', pos1)
    if pos2 != -1:
        c = c[:pos1] + showstage_code + "\n\n    " + c[pos2:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated showStage triggers successfully!")
