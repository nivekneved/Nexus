import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update the sidebar menu to use openPage(...) calls
new_sidebar = """
    <div class="sidebar-menu">
      <button class="menu-link active" onclick="showStage(1, this)" style="background:var(--bg-card); margin: 0 8px 8px 8px; border-radius: 6px; border-left: 3px solid var(--emerald); font-weight: 600;">
        Morning Brief
      </button>

      <div class="menu-group" id="grp-dealdesk">
        <div class="menu-title" onclick="toggleMenuGroup('grp-dealdesk')">
          Deal Desk <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="openPage('deal-outreach', this)">4-Sentence Outreach</button>
          <button class="menu-link" onclick="openPage('deal-audit', this)">48h IT Audit (Rs 35k)</button>
          <button class="menu-link" onclick="openPage('deal-license', this)">14-Day White-Label</button>
        </div>
      </div>

      <div class="menu-group" id="grp-advisory">
        <div class="menu-title" onclick="toggleMenuGroup('grp-advisory')">
          Advisory <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="openPage('adv-audit', this)">Risk Auditor</button>
          <button class="menu-link" onclick="openPage('adv-sow', this)">Contract (SOW)</button>
        </div>
      </div>

      <div class="menu-group" id="grp-ipstudio">
        <div class="menu-title" onclick="toggleMenuGroup('grp-ipstudio')">
          IP Studio <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="openPage('st-dealroom', this)">EN/FR Deal Room</button>
          <button class="menu-link" onclick="openPage('st-repo', this)">Repo Scanner</button>
          <button class="menu-link" onclick="openPage('st-factory', this)">Playbooks</button>
          <button class="menu-link" onclick="openPage('st-ios', this)">iOS Cloud Build</button>
        </div>
      </div>

      <div class="menu-group" id="grp-quant">
        <div class="menu-title" onclick="toggleMenuGroup('grp-quant')">
          Quant & Audit <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="openPage('q-risk', this)">Risk Calculator</button>
          <button class="menu-link" onclick="openPage('q-screen', this)">Market Screener</button>
          <button class="menu-link" onclick="openPage('q-backtest', this)">SMA Backtester</button>
          <button class="menu-link" onclick="openPage('q-audit', this)">Weekly Audit</button>
        </div>
      </div>

      <div class="menu-group" id="grp-content">
        <div class="menu-title" onclick="toggleMenuGroup('grp-content')">
          Content & Synergy <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" onclick="openPage('ct-post', this)">Post Writer</button>
          <button class="menu-link" onclick="openPage('ct-video', this)">Video Script</button>
          <button class="menu-link" onclick="openPage('ct-repurpose', this)">Viral Hooks</button>
          <button class="menu-link" onclick="openPage('ct-brief', this)">Brand Brief</button>
          <button class="menu-link" onclick="openPage('ct-monetize', this)">Sales Assets</button>
        </div>
      </div>

      <button class="menu-link" onclick="showStage(7, this)" style="background:var(--bg-card); margin: 0 8px 8px 8px; border-radius: 6px;">
        Job Applications
      </button>

      <button class="menu-link" onclick="showStage(8, this)" style="background:var(--bg-card); margin: 0 8px 8px 8px; border-radius: 6px;">
        Skills
      </button>

      <div class="menu-group" id="grp-sys" style="margin-top:24px;">
        <div class="menu-title" onclick="toggleMenuGroup('grp-sys')" style="background:rgba(212, 175, 55, 0.15); color:var(--accent);">
          System Controls <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" id="paperBtn" onclick="openMorningPaper()">Morning Paper</button>
          <button class="menu-link" onclick="speakBrief()">Speak Brief</button>
          <a class="menu-link" href="/local-ai/" target="_blank">Voice Studio</a>
          <button class="menu-link" id="themeBtn" onclick="toggleTheme()">Toggle Theme</button>
        </div>
      </div>

      <div class="menu-group" id="grp-danger" style="margin-top:24px;">
        <div class="menu-title" onclick="toggleMenuGroup('grp-danger')" style="background:rgba(244, 63, 94, 0.15); color:var(--rose);">
          Danger Zone <span class="grp-icon">▼</span>
        </div>
        <div class="menu-items">
          <button class="menu-link" style="color:var(--amber);" id="panicBtn" onclick="toggleCreatorOverride()">Creator Override</button>
          <button class="menu-link" style="color:var(--rose);" onclick="killAllNow()">KILL ALL</button>
        </div>
      </div>
    </div>
"""

start = c.find('<div class="sidebar-menu">')
end = c.find('</aside>')
if start != -1 and end != -1:
    c = c[:start] + new_sidebar + c[end:]

# 2. Add openPage function and metadata dictionary into the JS block
page_router_js = """
    const PAGE_META = {
      'deal-outreach': { stage: 2, tabFunc: () => setDealTab('outreach'), eyebrow: 'Deal Desk · B2B Outreach', h1: '4-Sentence Warm Executive Outreach', p: 'Generate hyper-personalized 4-sentence EN/FR warm-network outreach emails.' },
      'deal-audit': { stage: 2, tabFunc: () => setDealTab('audit'), eyebrow: 'Deal Desk · Audit Offer', h1: '48-Hour Executive IT Architecture Audit', p: 'Package flat-fee 48-hour IT & Vendor Risk Audits (Rs 35,000 flat fee).' },
      'deal-license': { stage: 2, tabFunc: () => setDealTab('license'), eyebrow: 'Deal Desk · Software Licensing', h1: '14-Day White-Label Turnkey Deployment', p: 'Pitch battle-tested software assets (TravelTech, WhatsApp, Med360) in 14 days.' },

      'adv-audit': { stage: 3, tabFunc: () => setAdvTab('audit'), eyebrow: 'Advisory · Vendor Risk', h1: 'Vendor & PR Risk Auditor', p: 'Blunt executive RAG scorecard checking vendor lock-in, over-engineering, and DPA 2017 compliance.' },
      'adv-sow': { stage: 3, tabFunc: () => setAdvTab('sow'), eyebrow: 'Advisory · Retainers', h1: 'Fractional CTO Statement of Work (SOW)', p: 'Bilingual (EN/FR) monthly retainer agreements excluding routine hands-on coding.' },

      'st-dealroom': { stage: 4, tabFunc: () => setStudioTab('dealroom'), eyebrow: 'IP Studio · Commercial Pitch', h1: 'EN/FR Commercial Deal Room', p: '1-page commercial pitch, SaaS license & IP buyout pricing (MUR / USD / EUR), and 10-min demo script.' },
      'st-repo': { stage: 4, tabFunc: () => setStudioTab('repo'), eyebrow: 'IP Studio · Codebase Extraction', h1: 'Repo Architecture & White-Label Sanitizer', p: 'Scan local folders to generate ARCHITECTURE.md with Mermaid diagrams or white-label tenant config templates.' },
      'st-factory': { stage: 4, tabFunc: () => setStudioTab('factory'), eyebrow: 'IP Studio · SaaS Factory', h1: '1-Day Micro-SaaS & Executive Playbooks', p: 'Turn operational bottlenecks into coding-agent MVP specs or 1-page executive playbooks.' },
      'st-ios': { stage: 4, tabFunc: () => setStudioTab('ios'), eyebrow: 'IP Studio · Mobile Builds', h1: 'Cloud iOS (EAS) Plan & Technical ROI Translator', p: 'Mac-free Expo EAS cloud iOS build checklist and EN/FR technical-to-ROI sales converter.' },

      'q-risk': { stage: 5, tabFunc: () => setQuantTab('risk'), eyebrow: 'Quant Lab · Capital Preservation', h1: '1–2% Strict Position Risk Calculator', p: 'Calculate exact share quantity and stop-loss sizing with strict 2.0% risk clamping.' },
      'q-screen': { stage: 5, tabFunc: () => setQuantTab('screen'), eyebrow: 'Quant Lab · Market Screener', h1: 'Local Technical Indicator Screener', p: 'Screen stocks locally for SMA20/50 crossovers, RSI14 momentum, and ATR14 volatility.' },
      'q-backtest': { stage: 5, tabFunc: () => setQuantTab('backtest'), eyebrow: 'Quant Lab · Backtester', h1: 'SMA Crossover Strategy Backtester', p: 'Run historical simulation on SPY or custom tickers reporting Sharpe, Max Drawdown, and Slippage.' },
      'q-audit': { stage: 5, tabFunc: () => setQuantTab('audit'), eyebrow: 'Quant Lab · Executive Leverage', h1: 'Weekly Leverage & Energy Audit', p: 'Classify tasks into High-Leverage Ownership vs. Low-Leverage Execution to delegate or drop.' },

      'ct-post': { stage: 6, tabFunc: () => setContentTab('post'), eyebrow: 'Content Studio · Social Publishing', h1: 'Executive Post Writer & 0–100 Grader', p: 'Write and grade executive EN/FR social posts on scroll-stop hook, numbers, and zero-fluff authority.' },
      'ct-video': { stage: 6, tabFunc: () => setContentTab('video'), eyebrow: 'Content Studio · Video Production', h1: '9:16 Vertical Video Storyboarder', p: 'Create 45s scene-by-scene script breakdowns with live phone preview and local voiceover.' },
      'ct-repurpose': { stage: 6, tabFunc: () => setContentTab('repurpose'), eyebrow: 'Content Studio · Growth Hooks', h1: 'Viral Hooks & 5-Day Repurposer', p: 'Generate 6 proven executive hooks (EN/FR) and repurpose a core thesis into a 5-day week plan.' },
      'ct-brief': { stage: 6, tabFunc: () => setContentTab('brief'), eyebrow: 'Content Studio · Brand System', h1: 'Shared Brand Brief Settings', p: 'Configure persistent brand positioning, target audience, core offers, and default CTAs.' },
      'ct-monetize': { stage: 6, tabFunc: () => setContentTab('monetize'), eyebrow: 'Content Studio · Revenue Assets', h1: 'Enterprise Sales Asset Monetizer', p: 'Generate B2B Video Sales Letters, Board Briefing PDFs, Whitepapers, and LinkedIn Sales Sequences.' }
    };

    function openPage(pageKey, btn) {
      const meta = PAGE_META[pageKey];
      if (!meta) return;
      showStage(meta.stage, btn);

      const stageEl = document.getElementById('stage-' + meta.stage);
      if (stageEl) {
        const eyebrow = stageEl.querySelector('.eyebrow');
        const h1 = stageEl.querySelector('h1');
        const p = stageEl.querySelector('.hero-sub');
        if (eyebrow) eyebrow.textContent = meta.eyebrow;
        if (h1) h1.textContent = meta.h1;
        if (p) p.textContent = meta.p;
      }

      if (typeof meta.tabFunc === 'function') {
        meta.tabFunc();
      }
    }
"""

pos_showstage = c.find('function showStage(')
if pos_showstage != -1:
    c = c[:pos_showstage] + page_router_js + "\n\n    " + c[pos_showstage:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Implemented openPage page router successfully!")
