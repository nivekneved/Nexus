import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace the broken junction after killedOverlay
broken_pattern = r'  </div>\s*<!-- PERSISTENT BOTTOM CHIEF-OF-STAFF PARTNER BAR -->\s*\';\s*return;\s*}'

new_junction = """  </div>

  <script>
    function showStage(num, btn) {
      document.querySelectorAll('.menu-link').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      for (let i = 1; i <= 7; i++) {
        const stageEl = document.getElementById('stage-' + i);
        if (stageEl) stageEl.style.display = num === i ? 'block' : 'none';
      }
      if (num === 2 && typeof prospectsLoaded !== 'undefined' && !prospectsLoaded) searchProspects();
      if (num === 2 && typeof loadAutopilotStatus === 'function') loadAutopilotStatus();
      if (num === 4 && typeof renderAssetPortfolio === 'function') renderAssetPortfolio();
      if (num === 6 && typeof loadSynergyLogs === 'function') loadSynergyLogs();
      if (num === 7 && typeof loadJobsList === 'function') loadJobsList();
    }

    function toggleMenuGroup(groupId) {
      const grp = document.getElementById(groupId);
      if (!grp) return;
      grp.classList.toggle('collapsed');
      const icon = grp.querySelector('.grp-icon');
      if (icon) {
        icon.textContent = grp.classList.contains('collapsed') ? '▶' : '▼';
      }
    }

    function toggleSidebar() {
      const sidebar = document.getElementById('sidebar');
      const topbarMini = document.getElementById('topbarMini');
      if (!sidebar) return;
      sidebar.classList.toggle('closed');
      if (sidebar.classList.contains('closed')) {
        if (topbarMini) topbarMini.classList.remove('hidden');
      } else {
        if (topbarMini) topbarMini.classList.add('hidden');
      }
    }

    async function loadJobsList(filterStatus = '') {
      const r = await fetch('/api/jobs/list' + (filterStatus ? `?status=${encodeURIComponent(filterStatus)}` : ''));
      const d = await r.json();
      const list = document.getElementById('jobsTrackerList');
      if (!list) return;
      list.innerHTML = '';
      const apps = d.applications || [];
      if (!apps.length) {
        list.innerHTML = '<div class="prospect-meta">No job applications recorded yet.</div>';
        return;
      }"""

if re.search(broken_pattern, c):
    c = re.sub(broken_pattern, new_junction, c)
    print("Fixed broken junction!")
else:
    print("Pattern not found, trying fallback replace...")
    pos = c.find("<!-- PERSISTENT BOTTOM CHIEF-OF-STAFF PARTNER BAR -->")
    if pos != -1:
        end_pos = c.find("for (const a of apps)", pos)
        if end_pos != -1:
            c = c[:pos] + new_junction + "\n" + c[end_pos:]
            print("Fallback replace successful!")

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
