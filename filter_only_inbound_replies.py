with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

old_filter_code = """const threads = (d.threads || []).filter(t => t.status !== 'archived');
        document.getElementById('inboundBadge').textContent = `${threads.length} active threads`;

        if (!threads.length) {
          container.innerHTML = '<div style="font-size:0.86rem; color:var(--muted); font-style:italic;">No active inbound communications pending reply.</div>';
          return;
        }"""

new_filter_code = """const threads = (d.threads || []).filter(t => t.status === 'replied');
        const inboundBadge = document.getElementById('inboundBadge');
        if (inboundBadge) inboundBadge.textContent = `${threads.length} client replies`;

        if (!threads.length) {
          container.innerHTML = '<div style="font-size:0.86rem; color:var(--muted); font-style:italic;">No client replies received yet from sent outreach emails.</div>';
          return;
        }"""

c = c.replace(old_filter_code, new_filter_code)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated loadInboundAiReplyList to filter strictly for received email replies successfully!")
