with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update PAGE_META to move deal-outreach to Stage 6 (Value Pitch & Proposals) and add client-status to Stage 2
c = c.replace(
    "'deal-outreach': { stage: 2, tabFunc: () => setDealTab('outreach'), eyebrow: 'Deal Desk · B2B Outreach', h1: '4-Sentence Warm Executive Outreach', p: 'Generate hyper-personalized 4-sentence EN/FR warm-network outreach emails.' },",
    "'client-status': { stage: 2, eyebrow: 'Stage 2 · Client Intake & Auto-Enrichment', h1: 'Client Status & Multi-Input Intake' },\n      'deal-outreach': { stage: 6, tabFunc: () => setContentTab('monetize'), eyebrow: 'Value Pitch · Warm Executive Outreach', h1: '4-Sentence Warm Executive Outreach' },"
)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Moved Deal Desk B2B Outreach out of Stage 2 successfully!")
