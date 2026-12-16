import re

# 1. Add DELETE batch endpoint in nexus/server.py
with open('nexus/server.py', 'r', encoding='utf-8') as f:
    srv = f.read()

batch_delete_backend = '''
class BatchDeleteReq(BaseModel):
    company_ids: list[int] = Field(default_factory=list)


@app.post("/api/clients/batch-delete")
def batch_delete_clients(req: BatchDeleteReq) -> dict[str, Any]:
    """Bulk delete selected client records from mau.db."""
    import sqlite3
    from contextlib import closing

    mau_db = ROOT_DIR / "local_ai" / "mau.db"
    if not mau_db.exists() or not req.company_ids:
        return {"ok": True, "deleted_count": 0}

    with closing(sqlite3.connect(str(mau_db))) as conn:
        placeholders = ",".join("?" for _ in req.company_ids)
        conn.execute(f"DELETE FROM entities WHERE id IN ({placeholders});", req.company_ids)
        conn.commit()

    return {"ok": True, "deleted_count": len(req.company_ids)}
'''

if "batch_delete_clients" not in srv:
    pos = srv.find('@app.get("/api/clients/list")')
    if pos != -1:
        srv = srv[:pos] + batch_delete_backend.strip() + "\n\n" + srv[pos:]

with open('nexus/server.py', 'w', encoding='utf-8') as f:
    f.write(srv)

print("Added batch-delete backend API successfully!")

# 2. Add Bulk Actions Bar & Selectbox Facilities in nexus/static/index.html
with open('nexus/static/index.html', 'r', encoding='utf-8') as f:
    html_code = f.read()

# Insert Bulk Actions Bar above the table
bulk_bar_html = """          <!-- Multi-Select Bulk Actions Bar -->
          <div id="statusBulkActionsBar" style="display:none; background:rgba(212,175,55,0.12); border:1px solid var(--border-strong); padding:8px 12px; border-radius:8px; margin-bottom:8px; align-items:center; justify-content:space-between;">
            <span style="font-size:0.84rem; font-weight:600; color:var(--accent);" id="bulkSelectCountLabel">0 clients selected</span>
            <div style="display:flex; gap:6px;">
              <button class="chip" style="background:var(--emerald-soft); color:var(--emerald);" onclick="launchSelectedStatusOsint()">⚡ Batch OSINT Scan</button>
              <button class="chip" style="background:var(--accent-soft); color:var(--accent);" onclick="exportSelectedClientsCsv()">📁 Export Selected CSV</button>
              <button class="chip" style="color:var(--rose);" onclick="deleteSelectedClients()">🗑️ Delete Selected</button>
            </div>
          </div>
"""

pos_table_wrap = html_code.find('<!-- Clients DataTable -->')
if pos_table_wrap != -1 and "statusBulkActionsBar" not in html_code:
    html_code = html_code[:pos_table_wrap] + bulk_bar_html + "\n          " + html_code[pos_table_wrap:]

# Add Multi-Select JS handlers
multiselect_js = """
    function updateMultiSelectState() {
      const checkedBoxes = document.querySelectorAll('.status-client-cb:checked');
      const bar = document.getElementById('statusBulkActionsBar');
      const label = document.getElementById('bulkSelectCountLabel');
      if (bar) {
        bar.style.display = checkedBoxes.length > 0 ? 'flex' : 'none';
      }
      if (label) {
        label.textContent = `${checkedBoxes.length} client(s) selected`;
      }
    }

    function toggleSelectAllStatusClients(masterCb) {
      document.querySelectorAll('.status-client-cb').forEach(cb => cb.checked = masterCb.checked);
      updateMultiSelectState();
    }

    function exportSelectedClientsCsv() {
      const selectedIds = [];
      document.querySelectorAll('.status-client-cb:checked').forEach(cb => selectedIds.push(parseInt(cb.value)));
      if (!selectedIds.length) return;

      const selectedClients = loadedClientsList.filter(c => selectedIds.includes(c.id));
      let csvContent = "data:text/csv;charset=utf-8,ID,Company Name,District,Primary Email,Phone,Domains,Enriched Date\\n";

      for (const c of selectedClients) {
        const row = [
          c.id,
          `"${(c.legal_name || '').replace(/"/g, '""')}"`,
          `"${(c.district || '').replace(/"/g, '""')}"`,
          `"${(c.primary_email || '').replace(/"/g, '""')}"`,
          `"${(c.phones || '').replace(/"/g, '""')}"`,
          `"${(c.domains || '').replace(/"/g, '""')}"`,
          `"${c.enriched_at || ''}"`
        ].join(",");
        csvContent += row + "\\n";
      }

      const encodedUri = encodeURI(csvContent);
      const link = document.createElement("a");
      link.setAttribute("href", encodedUri);
      link.setAttribute("download", `selected_clients_export_${Date.now()}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }

    async function deleteSelectedClients() {
      const selectedIds = [];
      document.querySelectorAll('.status-client-cb:checked').forEach(cb => selectedIds.push(parseInt(cb.value)));
      if (!selectedIds.length) return;

      if (!confirm(`Are you sure you want to delete ${selectedIds.length} selected client record(s)?`)) return;

      try {
        const r = await fetch('/api/clients/batch-delete', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ company_ids: selectedIds })
        });
        const d = await r.json();
        if (d.ok) {
          alert(`Successfully deleted ${d.deleted_count} client record(s).`);
          loadClientStatusLedger(statusLedgerCurrentPage);
        } else {
          alert('Delete failed.');
        }
      } catch (err) {
        alert('Error deleting clients.');
      }
    }
"""

pos_load_brief_fn = html_code.find('async function loadMorningBrief()')
if pos_load_brief_fn != -1 and "function updateMultiSelectState()" not in html_code:
    html_code = html_code[:pos_load_brief_fn] + multiselect_js + "\n\n    " + html_code[pos_load_brief_fn:]

# Ensure row checkboxes trigger updateMultiSelectState on click
html_code = html_code.replace(
    '<td style="padding:8px 10px;"><input type="checkbox" class="status-client-cb" value="${c.id}" /></td>',
    '<td style="padding:8px 10px;"><input type="checkbox" class="status-client-cb" value="${c.id}" onchange="updateMultiSelectState()" /></td>'
)

with open('nexus/static/index.html', 'w', encoding='utf-8') as f:
    f.write(html_code)

print("Added Selectbox and Multi-Select Bulk Actions Bar facilities successfully!")
