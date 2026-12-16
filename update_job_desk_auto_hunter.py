import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Card html to insert into Stage 7 bento
auto_hunter_card = """
        <!-- Top: Autonomous Job Search & Auto-Apply Control Panel -->
        <div class="card span-12" style="grid-column: span 12; background: linear-gradient(135deg, rgba(16,185,129,0.08) 0%, rgba(212,175,55,0.06) 100%); border: 1px solid var(--border-strong);">
          <div class="card-head">
            <span class="card-title">Autonomous Daily Job Hunter (Mauritius Boards)</span>
            <span class="badge" style="background:var(--emerald-soft);color:var(--emerald);">Auto-Tailor CV &amp; Apply</span>
          </div>
          <div class="field-grid" style="grid-template-columns: 2fr 1fr 1fr; gap:10px;">
            <input class="field-input" id="jobHuntKeywords" value="IT, Developer, CTO, Technical Director" placeholder="Search Keywords (e.g. IT, Developer, CTO)" />
            <button class="btn-primary" onclick="searchJobBoardsOnline()">🔍 Search Local Boards</button>
            <button class="btn-primary" style="background:var(--emerald);color:#fff;" onclick="runAutoJobHunter()">⚡ Auto-Tailor &amp; Apply All</button>
          </div>
          <div id="jobHuntStatusBox" style="font-size:0.86rem; color:var(--muted); margin-top:10px; line-height:1.45;">
            Enter keywords above to search MyJob.mu, CareerHub.mu, Jobs.mu, and enterprise portals autonomously...
          </div>
        </div>
"""

pos_stage7_bento = c.find('<!-- STAGE 7: JOB APPLICATION & TRACKER DESK -->')
if pos_stage7_bento != -1:
    pos_bento = c.find('<div class="bento">', pos_stage7_bento)
    if pos_bento != -1:
        c = c[:pos_bento + len('<div class="bento">')] + "\n" + auto_hunter_card + c[pos_bento + len('<div class="bento">'):]

# Add JS functions for job search and auto-hunt
auto_hunter_js = """
    async function searchJobBoardsOnline() {
      const kw = document.getElementById('jobHuntKeywords').value.trim() || 'IT, Developer, CTO';
      const statusBox = document.getElementById('jobHuntStatusBox');
      statusBox.innerHTML = 'Searching local Mauritius job boards (MyJob.mu, CareerHub, enterprise portals)...';
      try {
        const r = await fetch('/api/jobs/search-boards?keywords=' + encodeURIComponent(kw));
        const d = await r.json();
        if (!d.ok || !d.jobs || !d.jobs.length) {
          statusBox.innerHTML = '<span style="color:var(--amber);">No job vacancies found for those keywords. Try different terms.</span>';
          return;
        }
        let html = `<strong>Found ${d.jobs.length} Matching Job Listings for "${escHtml(kw)}":</strong><div style="display:grid;gap:6px;margin-top:8px;">`;
        for (const j of d.jobs) {
          html += `<div style="padding:6px 10px;border-radius:6px;background:rgba(128,128,128,0.06);display:flex;justify-content:space-between;align-items:center;">`
               + `<div><strong>${escHtml(j.job_title)}</strong> — ${escHtml(j.company_name)} <span style="color:var(--muted);font-size:0.8rem;">(${escHtml(j.recipient_email)})</span></div>`
               + `<button class="chip" style="padding:2px 8px;" onclick="prefillJobForm('${escHtml(j.job_title)}', '${escHtml(j.company_name)}', '${escHtml(j.recipient_email)}', '${escHtml(j.job_description)}')">Select</button>`
               + `</div>`;
        }
        html += `</div>`;
        statusBox.innerHTML = html;
      } catch (err) {
        statusBox.innerHTML = '<span style="color:var(--rose);">Error querying local job boards.</span>';
      }
    }

    function prefillJobForm(title, comp, email, desc) {
      document.getElementById('jobTitle').value = title;
      document.getElementById('jobCompany').value = comp;
      document.getElementById('jobEmail').value = email;
      document.getElementById('jobDesc').value = desc;
      window.scrollTo({ top: document.getElementById('jobTitle').offsetTop - 100, behavior: 'smooth' });
    }

    async function runAutoJobHunter() {
      const kw = document.getElementById('jobHuntKeywords').value.trim() || 'IT, Developer, CTO';
      const statusBox = document.getElementById('jobHuntStatusBox');
      statusBox.innerHTML = '⚡ <strong>Autonomous Job Hunter Running:</strong> Searching boards, auto-tailoring CV &amp; Cover Letter PDFs, generating 90-Day Briefs, and dispatching applications...';
      try {
        const r = await fetch('/api/jobs/auto-hunt', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ keywords: kw, limit: 5 })
        });
        const d = await r.json();
        if (d.ok) {
          statusBox.innerHTML = `<span style="color:var(--emerald);"><strong>✓ Autonomous Run Complete:</strong> Processed ${d.applications_created} applications out of ${d.discovered_jobs_count} discovered jobs. Skipped duplicates: ${d.skipped_duplicates.join(', ') || 'None'}.</span>`;
          loadJobsList();
        } else {
          statusBox.innerHTML = '<span style="color:var(--rose);">Autonomous run encountered an issue.</span>';
        }
      } catch (err) {
        statusBox.innerHTML = '<span style="color:var(--rose);">Error executing autonomous job hunter.</span>';
      }
    }
"""

pos_load_jobs = c.find('async function loadJobsList(')
if pos_load_jobs != -1:
    c = c[:pos_load_jobs] + auto_hunter_js + "\n\n    " + c[pos_load_jobs:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Injected Autonomous Job Hunter Control Panel successfully!")
