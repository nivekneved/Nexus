import re

with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace the broken hero area in Stage 1 with clean HTML
broken_hero = """      <div class="hero">
        <div>
          <div class="eyebrow" id="dateLabel">Loading Mauritius Executive Brief...</div>
          <h1 id="greeting">Good morning, Deven</h1>
          <p class="hero-sub"><strong>aiDeven</strong> — 24/7 Autonomous Sovereign AI &amp; Enterprise Revenue Engine (EN · FR · Kreol Morisien), created by <strong>Karuna Deven Pawaray</strong>. Operates 24/7 continuously while you sleep.</p>
        </div>


        </div>
      </div>"""

clean_hero = """      <div class="hero">
        <div>
          <div class="eyebrow" id="dateLabel">Loading Mauritius Executive Brief...</div>
          <h1 id="greeting">Good morning, Deven</h1>
        </div>
      </div>"""

c = c.replace(broken_hero, clean_hero)

# Also ensure main layout CSS has full width for all sections
full_width_css = """
    main { max-width: 1380px; margin: 0 auto; padding: 24px 32px 60px; width: 100%; box-sizing: border-box; }
    section { width: 100%; box-sizing: border-box; }
"""

pos_css = c.find('</style>')
if pos_css != -1:
    c = c[:pos_css] + full_width_css + c[pos_css:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Fixed Stage 1 early closing div and added full width section CSS successfully!")
