import re

with open('nexus/server.py', 'r', encoding='utf-8') as f:
    srv_code = f.read()

autosync_backend_code = """
def _background_autosync_worker() -> None:
    \"\"\"Universal 24/7 Background Auto-Sync Worker for emails, state, and self-healing.\"\"\"
    import threading
    while True:
        time.sleep(45)
        try:
            conversations_store.sync_imap_replies()
        except Exception as exc:
            log_error("background_autosync.imap", str(exc))
        try:
            self_heal_and_improve()
        except Exception as exc:
            log_error("background_autosync.self_heal", str(exc))

import threading
threading.Thread(target=_background_autosync_worker, name="aiDeven-AutoSync", daemon=True).start()
"""

if "_background_autosync_worker" not in srv_code:
    pos = srv_code.find("outreach_autopilot = OutreachAutopilot(conversations_store)")
    if pos != -1:
        end_line = srv_code.find("\n", pos)
        srv_code = srv_code[:end_line] + "\n" + autosync_backend_code + srv_code[end_line:]

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(srv_code)

print("Backend Auto-Sync worker implemented!")

# Now add frontend Auto-Sync loop in index.html
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    html_code = f.read()

frontend_autosync_js = """
    // Universal 24/7 Frontend Auto-Sync Loop (Refreshes state & inbound emails silently)
    setInterval(() => {
      const stage1 = document.getElementById('stage-1');
      if (stage1 && stage1.style.display !== 'none') {
        loadMorningBrief();
      }
      if (typeof loadInboundAiReplyList === 'function') {
        loadInboundAiReplyList();
      }
    }, 25000);
"""

if "Universal 24/7 Frontend Auto-Sync Loop" not in html_code:
    pos = html_code.find("loadMorningBrief();\n  </script>")
    if pos != -1:
        html_code = html_code[:pos] + frontend_autosync_js + "\n    " + html_code[pos:]
    else:
        pos_end = html_code.find("</script>")
        if pos_end != -1:
            html_code = html_code[:pos_end] + frontend_autosync_js + "\n  " + html_code[pos_end:]

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(html_code)

print("Frontend Auto-Sync polling loop implemented!")
