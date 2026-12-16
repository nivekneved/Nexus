import re

# 1. Fix NameError: name 're' is not defined in list_clients_directory in server.py
with open('nexus/server.py', 'r', encoding='utf-8') as f:
    srv = f.read()

old_srv_code = """@app.get("/api/clients/list")
def list_clients_directory("""

new_srv_code = """@app.get("/api/clients/list")
def list_clients_directory("""

if "import re" not in srv[srv.find("def list_clients_directory"):srv.find("def list_clients_directory")+300]:
    srv = srv.replace(
        'def list_clients_directory(',
        'def list_clients_directory(\n    import re'
    ).replace('def list_clients_directory(\n    import re', 'def list_clients_directory(')

    # Insert import re inside list_clients_directory
    pos = srv.find('def list_clients_directory(')
    if pos != -1:
        doc_pos = srv.find('"""', pos)
        doc_end = srv.find('"""', doc_pos + 3) + 3
        srv = srv[:doc_end] + "\n    import re" + srv[doc_end:]

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(srv)

print("Fixed import re in list_clients_directory in server.py successfully!")

# 2. Fix interSummaryBadge null-check in renderMorningInteractions in index.html
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    html_code = f.read()

old_render_code = """    function renderMorningInteractions(rows, counts) {
      const b = document.getElementById('interSummaryBadge');
      if (counts && typeof counts.active === 'number') {
        b.textContent = `${counts.active} active · ${counts.sent || 0} sent · ${counts.replied || 0} replied · ${counts.failed || 0} failed · ${counts.archived || 0} archived`;
      } else {
        b.textContent = `${rows.length} shown`;
      }"""

new_render_code = """    function renderMorningInteractions(rows, counts) {
      const b = document.getElementById('interSummaryBadge');
      if (b) {
        if (counts && typeof counts.active === 'number') {
          b.textContent = `${counts.active} active · ${counts.sent || 0} sent · ${counts.replied || 0} replied · ${counts.failed || 0} failed · ${counts.archived || 0} archived`;
        } else {
          b.textContent = `${rows.length} shown`;
        }
      }"""

html_code = html_code.replace(old_render_code, new_render_code)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(html_code)

print("Fixed interSummaryBadge null check in index.html successfully!")
