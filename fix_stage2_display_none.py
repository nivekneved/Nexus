with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update <section id="stage-2"> to have style="display:none;"
c = c.replace('<section id="stage-2">', '<section id="stage-2" style="display:none;">')

# 2. Call showStage(1) on initial script execution to guarantee clean initial page isolation
c = c.replace('loadMorningBrief(); loadSkillLibrary();', 'showStage(1); loadMorningBrief(); loadSkillLibrary();')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added style='display:none;' to Stage 2 and showStage(1) on startup successfully!")
