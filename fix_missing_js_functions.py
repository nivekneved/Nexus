import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Make pulse element lookups null-safe in loadMorningBrief
old_pulse_code = """      // Pulse
      document.getElementById('pulseCompanies').textContent = Number(briefData.pulse.mau_companies).toLocaleString();
      document.getElementById('pulseAgents').textContent = briefData.pulse.working_agents;
      document.getElementById('pulseLeads').textContent = briefData.pulse.leads_in_pipeline;
      document.getElementById('pulseSkills').textContent = briefData.pulse.active_skills;"""

new_pulse_code = """      // Pulse (Null-Safe)
      if (briefData.pulse) {
        const pc = document.getElementById('pulseCompanies'); if (pc) pc.textContent = Number(briefData.pulse.mau_companies).toLocaleString();
        const pa = document.getElementById('pulseAgents'); if (pa) pa.textContent = briefData.pulse.working_agents;
        const pl = document.getElementById('pulseLeads'); if (pl) pl.textContent = briefData.pulse.leads_in_pipeline;
        const ps = document.getElementById('pulseSkills'); if (ps) ps.textContent = briefData.pulse.active_skills;
      }"""

c = c.replace(old_pulse_code, new_pulse_code)

# 2. Add missing toggleCreatorOverride and killAllNow JS functions
missing_sys_js = """
    async function toggleCreatorOverride(explicitState) {
      const currentState = (typeof briefData !== 'undefined' && briefData) ? !!briefData.creator_override : false;
      const targetState = typeof explicitState === 'boolean' ? explicitState : !currentState;
      try {
        const r = await fetch('/api/creator/override', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ enabled: targetState })
        });
        const d = await r.json();
        if (d.ok) {
          if (typeof briefData !== 'undefined' && briefData) briefData.creator_override = d.creator_override;
          syncOverrideUI(d.creator_override);
        }
      } catch (err) {
        console.error('Failed to toggle Creator Override', err);
      }
    }

    async function killAllNow() {
      if (!confirm('⚡ INSTANT RED KILL SWITCH: Are you sure you want to stop all activities and terminate the server immediately?')) return;
      try {
        await fetch('/api/system/kill', { method: 'POST' });
        alert('System terminated. Server is offline.');
      } catch (err) {
        alert('Kill switch dispatched. Server terminating.');
      }
    }
"""

pos_sync = c.find('function syncOverrideUI(')
if pos_sync != -1:
    c = c[:pos_sync] + missing_sys_js + "\n\n    " + c[pos_sync:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Fixed pulse null checks and added missing toggleCreatorOverride and killAllNow functions successfully!")
