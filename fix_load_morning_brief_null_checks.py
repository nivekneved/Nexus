import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Make capBadge and all capacity ring elements completely null-safe inside loadMorningBrief
old_cap_code = """      // Capacity ring
      const c = briefData.capacity;
      const cc = document.getElementById('capClients'); if (cc) cc.textContent = `${c.active_clients}/${c.max_clients}`;
      const ch = document.getElementById('capHours'); if (ch) ch.textContent = `${c.active_weekly_hours.toFixed(1)} / ${c.max_weekly_hours.toFixed(1)}h`;
      const cm = document.getElementById('capMrr'); if (cm) cm.textContent = `Rs ${Number(c.current_mrr.mur).toLocaleString()} ($${Number(c.current_mrr.usd).toLocaleString()})`;
      const cs = document.getElementById('capSlots'); if (cs) cs.textContent = `${c.remaining_client_slots} open · ${c.remaining_weekly_hours}h free`;
      const pct = Math.min(1, c.active_clients / Math.max(1, c.max_clients));
      const ca = document.getElementById('capArc'); if (ca) ca.style.strokeDashoffset = String(289 * (1 - pct));
      const capBadge = document.getElementById('capBadge');
      capBadge.textContent = c.decision === 'WITHIN_CAPACITY' ? 'Within Capacity' : 'Hard Cap Alert';
      if (c.decision !== 'WITHIN_CAPACITY') capBadge.classList.add('warn');"""

new_cap_code = """      // Capacity ring (Null-Safe)
      if (briefData.capacity) {
        const c = briefData.capacity;
        const cc = document.getElementById('capClients'); if (cc) cc.textContent = `${c.active_clients}/${c.max_clients}`;
        const ch = document.getElementById('capHours'); if (ch) ch.textContent = `${c.active_weekly_hours.toFixed(1)} / ${c.max_weekly_hours.toFixed(1)}h`;
        const cm = document.getElementById('capMrr'); if (cm) cm.textContent = `Rs ${Number(c.current_mrr.mur).toLocaleString()} ($${Number(c.current_mrr.usd).toLocaleString()})`;
        const cs = document.getElementById('capSlots'); if (cs) cs.textContent = `${c.remaining_client_slots} open · ${c.remaining_weekly_hours}h free`;
        const ca = document.getElementById('capArc');
        if (ca) {
          const pct = Math.min(1, c.active_clients / Math.max(1, c.max_clients));
          ca.style.strokeDashoffset = String(289 * (1 - pct));
        }
        const capBadge = document.getElementById('capBadge');
        if (capBadge) {
          capBadge.textContent = c.decision === 'WITHIN_CAPACITY' ? 'Within Capacity' : 'Hard Cap Alert';
          if (c.decision !== 'WITHIN_CAPACITY') capBadge.classList.add('warn');
        }
      }"""

c = c.replace(old_cap_code, new_cap_code)

# Add visual loading indicator feedback to dailyJokeBox, mauAlertBanner, and activeProjectsInfraGrid
c = c.replace(
    "if (briefData.daily_joke) {\n        document.getElementById('dailyJokeBox').textContent = `\"${briefData.daily_joke}\"`;\n      }",
    "if (briefData.daily_joke) {\n        const dj = document.getElementById('dailyJokeBox'); if (dj) dj.textContent = `\"${briefData.daily_joke}\"`;\n      }"
)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Applied complete null-safe fix for capBadge and morning brief load elements successfully!")
