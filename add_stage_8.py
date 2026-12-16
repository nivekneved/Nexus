import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

stage_8_html = """
    <!-- STAGE 8: SKILL LIBRARY & LAUNCHPAD -->
    <section id="stage-8" style="display:none;">
      <div class="hero">
        <div>
          <div class="eyebrow">Stage 8 · System Capability Launchpad</div>
          <h1>Skill Library & Task Launcher</h1>
          <p class="hero-sub">Direct access to all 14 modular executive skills. Select any skill and tool, configure inputs, and launch execution in 1 click.</p>
        </div>
      </div>

      <div class="bento">
        <!-- Left: Skill & Tool Selector -->
        <div class="card span-5">
          <div class="card-head">
            <span class="card-title">14 Installed Skills</span>
            <span class="badge" id="skillCountBadge">Loading...</span>
          </div>
          <div class="field-grid" style="grid-template-columns:1fr;gap:10px;">
            <div>
              <label style="font-size:0.75rem;font-weight:600;color:var(--accent);text-transform:uppercase;margin-bottom:4px;display:block;">1. Select Skill Module</label>
              <select class="field-select" id="slSkillSelect" onchange="onSkillSelectChange()">
                <option value="">Select Skill...</option>
              </select>
            </div>
            <div>
              <label style="font-size:0.75rem;font-weight:600;color:var(--accent);text-transform:uppercase;margin-bottom:4px;display:block;">2. Select Skill Tool</label>
              <select class="field-select" id="slToolSelect" onchange="onToolSelectChange()">
                <option value="">Select Tool...</option>
              </select>
            </div>
          </div>
          <div class="prospect-meta" id="slToolDoc" style="margin:10px 0 14px;font-style:italic;color:var(--muted);">Select a skill and tool above to configure parameters.</div>

          <div id="slParamsForm" class="field-grid" style="grid-template-columns:1fr;gap:10px;"></div>

          <div style="margin-top:16px;">
            <button class="btn-primary" style="width:100%;" onclick="runSkillLibraryTask()">⚡ Launch Task Now</button>
          </div>
        </div>

        <!-- Right: Execution Output & JSON Viewer -->
        <div class="card span-7">
          <div class="card-head">
            <span class="card-title">Task Output &amp; Result</span>
            <button class="chip" onclick="copyText(document.getElementById('slOutputPane').textContent)">Copy Output</button>
          </div>
          <div class="draft-pane" id="slOutputPane" style="min-height:380px;font-family:monospace;white-space:pre-wrap;">Select a tool, set parameters, and click "Launch Task Now" to execute.</div>
        </div>
      </div>
    </section>
"""

# Insert Stage 8 html before </main>
pos_main = c.find('</main>')
if pos_main != -1:
    c = c[:pos_main] + stage_8_html + c[pos_main:]

stage_8_js = """
    // ---- STAGE 8: SKILL LIBRARY LOGIC ----
    let rawSkillsData = {};

    async function loadSkillLibrary() {
      if (Object.keys(rawSkillsData).length > 0) return;
      const r = await fetch('/api/copilot/skills');
      const d = await r.json();
      if (!d.ok) return;
      rawSkillsData = d.skills || {};

      const skillSelect = document.getElementById('slSkillSelect');
      skillSelect.innerHTML = '<option value="">Select Skill...</option>';
      let count = 0;
      for (const name in rawSkillsData) {
        count++;
        const opt = document.createElement('option');
        opt.value = name;
        opt.textContent = `${name} (${Object.keys(rawSkillsData[name].tools || {}).length} tools)`;
        skillSelect.appendChild(opt);
      }
      document.getElementById('skillCountBadge').textContent = `${count} Skills Installed`;
    }

    function onSkillSelectChange() {
      const skillName = document.getElementById('slSkillSelect').value;
      const toolSelect = document.getElementById('slToolSelect');
      toolSelect.innerHTML = '<option value="">Select Tool...</option>';
      document.getElementById('slParamsForm').innerHTML = '';
      document.getElementById('slToolDoc').textContent = 'Select a tool to configure parameters.';

      if (!skillName || !rawSkillsData[skillName]) return;

      const tools = rawSkillsData[skillName].tools || {};
      for (const toolName in tools) {
        const opt = document.createElement('option');
        opt.value = toolName;
        opt.textContent = toolName;
        toolSelect.appendChild(opt);
      }
    }

    function onToolSelectChange() {
      const skillName = document.getElementById('slSkillSelect').value;
      const toolName = document.getElementById('slToolSelect').value;
      const form = document.getElementById('slParamsForm');
      form.innerHTML = '';

      if (!skillName || !toolName || !rawSkillsData[skillName]?.tools[toolName]) return;

      const toolInfo = rawSkillsData[skillName].tools[toolName];
      document.getElementById('slToolDoc').textContent = toolInfo.doc || `Tool: ${toolName}`;

      const params = toolInfo.parameters || [];
      if (params.length === 0) {
        form.innerHTML = '<div class="prospect-meta">This tool accepts no input parameters. Click Launch Task to execute.</div>';
        return;
      }

      for (const p of params) {
        const fieldWrap = document.createElement('div');
        const lbl = document.createElement('label');
        lbl.style.cssText = 'font-size:0.75rem;font-weight:600;color:var(--accent);text-transform:uppercase;margin-bottom:4px;display:block;';
        lbl.textContent = `${p.name} ${p.required ? '*' : ''}`;

        const inp = document.createElement('input');
        inp.className = 'field-input';
        inp.dataset.paramName = p.name;
        inp.value = p.default || '';
        inp.placeholder = p.name;

        fieldWrap.appendChild(lbl);
        fieldWrap.appendChild(inp);
        form.appendChild(fieldWrap);
      }
    }

    async function runSkillLibraryTask() {
      const skillName = document.getElementById('slSkillSelect').value;
      const toolName = document.getElementById('slToolSelect').value;
      const pane = document.getElementById('slOutputPane');

      if (!skillName || !toolName) {
        pane.textContent = 'Please select a Skill and Tool first.';
        return;
      }

      const args = {};
      const inputs = document.querySelectorAll('#slParamsForm input');
      inputs.forEach(inp => {
        args[inp.dataset.paramName] = inp.value.trim();
      });

      pane.textContent = `Executing ${skillName}.${toolName} with args:\\n${JSON.stringify(args, null, 2)}\\n\\nPlease wait...`;

      try {
        const r = await fetch(`/api/copilot/run/${skillName}/${toolName}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ args })
        });
        const d = await r.json();
        pane.textContent = formatResult(d);
      } catch (err) {
        pane.textContent = `Error executing tool: ${err.message}`;
      }
    }
"""

# Insert Stage 8 JS into showStage and append helper functions
c = c.replace("document.getElementById('stage-7').style.display = num === 7 ? 'block' : 'none';",
              "document.getElementById('stage-7').style.display = num === 7 ? 'block' : 'none';\n      if (document.getElementById('stage-8')) document.getElementById('stage-8').style.display = num === 8 ? 'block' : 'none';\n      if (num === 8) loadSkillLibrary();")

pos_script = c.find('async function loadJobsList')
if pos_script != -1:
    c = c[:pos_script] + stage_8_js + "\n\n    " + c[pos_script:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Added Stage 8 Skill Library UI successfully!")
