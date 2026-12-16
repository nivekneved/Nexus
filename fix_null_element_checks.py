import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Make movesList, rhythmList, pulse elements null-safe in loadMorningBrief
null_safe_js = """
      // Moves
      const ml = document.getElementById('movesList');
      if (ml && briefData.top_moves) {
        ml.innerHTML = '';
        for (const m of briefData.top_moves) {
          const div = document.createElement('div');
          div.className = 'move-item';
          div.innerHTML = `<div><div class="move-title">${m.title}</div><div class="move-sub">${m.subtitle}</div></div>`;
          const btn = document.createElement('button');
          btn.className = 'btn-primary';
          btn.textContent = 'Prepare';
          btn.onclick = () => runMove(m.action_skill, m.action_tool, m.action_args, m.title);
          div.appendChild(btn);
          ml.appendChild(div);
        }
      }

      // Rhythm
      const rl = document.getElementById('rhythmList');
      if (rl && briefData.sacred_blocks) {
        rl.innerHTML = '';
        for (const b of briefData.sacred_blocks) {
          const row = document.createElement('div');
          row.className = 'rhythm-row ' + (b.protected ? 'protected' : 'exec');
          row.innerHTML = `<span>${b.name}</span><span class="rhythm-time">${b.start}–${b.end}</span>`;
          rl.appendChild(row);
        }
      }
"""

# Replace in index.html
pos = c.find("// Moves\n      const ml = document.getElementById('movesList');")
if pos != -1:
    end_pos = c.find("// Approvals\n", pos)
    if end_pos != -1:
        c = c[:pos] + null_safe_js + "\n\n      " + c[end_pos:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Applied null-safe checks for movesList and rhythmList in loadMorningBrief!")
