import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Update PAGE_META to include explicit isolation rules
isolation_js = """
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

      // Explicit Page Isolation Rules to eliminate redundant card clutter
      if (meta.stage === 3) {
        // Advisory isolation
        const auditCard = document.getElementById('advAuditCard');
        const sowCard = document.getElementById('advSowCard');
        if (auditCard && sowCard) {
          if (pageKey === 'adv-audit') {
            auditCard.style.display = 'block'; auditCard.style.gridColumn = 'span 12';
            sowCard.style.display = 'none';
          } else {
            auditCard.style.display = 'none';
            sowCard.style.display = 'block'; sowCard.style.gridColumn = 'span 12';
          }
        }
      }

      if (meta.stage === 5) {
        // Quant & Audit isolation
        const quantCard = document.getElementById('quantLabCard');
        const auditCard = document.getElementById('weeklyAuditCard');
        if (quantCard && auditCard) {
          if (pageKey === 'q-audit') {
            quantCard.style.display = 'none';
            auditCard.style.display = 'block'; auditCard.style.gridColumn = 'span 12';
          } else {
            quantCard.style.display = 'block'; quantCard.style.gridColumn = 'span 12';
            auditCard.style.display = 'none';
          }
        }
      }

      if (meta.stage === 6) {
        // Content Studio isolation
        const studioCard = document.getElementById('contentStudioCard');
        const synergyCard = document.getElementById('synergyEngineCard');
        const logCard = document.getElementById('synergyLogCard');
        if (studioCard && synergyCard) {
          if (pageKey === 'synergy') {
            studioCard.style.display = 'none';
            synergyCard.style.display = 'block'; synergyCard.style.gridColumn = 'span 6';
            if (logCard) { logCard.style.display = 'block'; logCard.style.gridColumn = 'span 6'; }
          } else {
            studioCard.style.display = 'block'; studioCard.style.gridColumn = 'span 12';
            synergyCard.style.display = 'none';
            if (logCard) logCard.style.display = 'none';
          }
        }
      }
    }
"""

# Replace openPage function in index.html
pos = c.find('function openPage(')
if pos != -1:
    end_pos = c.find('function showStage(', pos)
    c = c[:pos] + isolation_js + "\n\n    " + c[end_pos:]

# Add IDs to the cards in Stage 3, 5, 6 to enable CSS grid isolation
c = c.replace('<div class="card span-5">\n          <div class="card-head">\n            <span class="card-title">Anti-Coding Gatekeeper</span>',
              '<div class="card span-5" id="advAuditCard">\n          <div class="card-head">\n            <span class="card-title">Anti-Coding Gatekeeper</span>')

c = c.replace('<div class="card span-7">\n          <div class="card-head">\n            <span class="card-title">Fractional CTO Oversight</span>',
              '<div class="card span-7" id="advSowCard">\n          <div class="card-head">\n            <span class="card-title">Fractional CTO Oversight</span>')

c = c.replace('<div class="card span-7">\n          <div class="card-head">\n            <span class="card-title">Local Quant Lab (Non-Custodial)</span>',
              '<div class="card span-7" id="quantLabCard">\n          <div class="card-head">\n            <span class="card-title">Local Quant Lab (Non-Custodial)</span>')

c = c.replace('<div class="card span-5">\n          <div class="card-head">\n            <span class="card-title">Weekly Leverage &amp; Energy Audit</span>',
              '<div class="card span-5" id="weeklyAuditCard">\n          <div class="card-head">\n            <span class="card-title">Weekly Leverage &amp; Energy Audit</span>')

c = c.replace('<div class="card span-7">\n          <div class="card-head">\n            <span class="card-title">aiDeven Content Studio</span>',
              '<div class="card span-7" id="contentStudioCard">\n          <div class="card-head">\n            <span class="card-title">aiDeven Content Studio</span>')

c = c.replace('<div class="card span-5">\n          <div class="card-head">\n            <span class="card-title">Autonomous Synergy &amp; Self-Heal</span>',
              '<div class="card span-5" id="synergyEngineCard">\n          <div class="card-head">\n            <span class="card-title">Autonomous Synergy &amp; Self-Heal</span>')

c = c.replace('<div class="card span-12" style="margin-top:12px;">\n          <div class="card-head">\n            <span class="card-title">Live Activity &amp; Self-Improvement Log</span>',
              '<div class="card span-12" id="synergyLogCard" style="margin-top:12px;">\n          <div class="card-head">\n            <span class="card-title">Live Activity &amp; Self-Improvement Log</span>')

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Applied page isolation rules successfully!")
