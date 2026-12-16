import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Ensure function loadSkillLibrary is async
c = c.replace('function loadSkillLibrary()', 'async function loadSkillLibrary()')

# 2. Update showStage to trigger loadSkillLibrary when num === 8
old_showstage = """function showStage(num, btn) {
      document.querySelectorAll('.menu-link').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      for (let i = 1; i <= 8; i++) {
        const stageEl = document.getElementById('stage-' + i);
        if (stageEl) stageEl.style.display = num === i ? 'block' : 'none';
      }"""

new_showstage = """function showStage(num, btn) {
      document.querySelectorAll('.menu-link').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      for (let i = 1; i <= 8; i++) {
        const stageEl = document.getElementById('stage-' + i);
        if (stageEl) stageEl.style.display = num === i ? 'block' : 'none';
      }
      if (num === 8) loadSkillLibrary();"""

c = c.replace(old_showstage, new_showstage)

# 3. Add loadSkillLibrary() call in initial load
c = c.replace('loadMorningBrief();', 'loadMorningBrief(); loadSkillLibrary();')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Fixed Skill Library trigger in showStage and loadSkillLibrary async!")
