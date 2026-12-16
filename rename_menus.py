import re
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Make the menu names shorter and simpler
replacements = {
    'Vendor &amp; PR Risk Auditor': 'Risk Auditor',
    'Fractional CTO SOW (EN/FR)': 'Contract (SOW)',
    'Repo Scanner &amp; Sanitizer': 'Repo Scanner',
    'Micro-SaaS &amp; Playbooks': 'Playbooks',
    'Cloud iOS (EAS) &amp; ROI': 'iOS Cloud Build',
    '1–2% Risk Calculator': 'Risk Calculator',
    'Weekly Leverage Audit': 'Weekly Audit',
    'Post Writer &amp; Grader': 'Post Writer',
    '9:16 Video Storyboard': 'Video Script',
    'Hooks &amp; 5-Day Repurpose': 'Viral Hooks',
    'Shared Brand Brief': 'Brand Brief',
    'Enterprise Asset Monetizer': 'Sales Assets',
    'Executive Job Desk': 'Job Applications'
}

for old, new in replacements.items():
    c = c.replace(old, new)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)
