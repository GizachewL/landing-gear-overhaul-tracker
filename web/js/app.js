/**
 * Landing Gear Overhaul Tracker – UI & views
 */

let currentUnitId = null;
let currentView = 'dashboard';
let chartInstance = null;

// ---------- Init ----------
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('menuBtn').addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('-translate-x-full');
  });

  document.getElementById('unitSelect').addEventListener('change', (e) => {
    currentUnitId = e.target.value ? Number(e.target.value) : null;
    localStorage.setItem('lg_current_unit', currentUnitId || '');
    refreshUnitCaption();
    render();
  });

  const saved = localStorage.getItem('lg_current_unit');
  if (saved) currentUnitId = Number(saved);

  refreshUnitSelect();
  showView('dashboard');
});

function refreshUnitSelect() {
  const sel = document.getElementById('unitSelect');
  const units = getUnits();
  sel.innerHTML = '<option value="">— Select or create unit —</option>';
  units.forEach(u => {
    const opt = document.createElement('option');
    opt.value = u.id;
    opt.textContent = `${u.serial_number || 'No SN'} — ${u.aircraft || ''} (${u.tail_number || ''})`;
    if (u.id === currentUnitId) opt.selected = true;
    sel.appendChild(opt);
  });
  if (units.length && !currentUnitId) {
    currentUnitId = units[0].id;
    sel.value = currentUnitId;
  }
  refreshUnitCaption();
}

function refreshUnitCaption() {
  const u = getUnit(currentUnitId);
  const el = document.getElementById('unitCaption');
  if (u) {
    el.textContent = `${u.aircraft || ''} | Tail: ${u.tail_number || ''} | ${u.component_description || ''} | SN: ${u.serial_number || ''}`;
  } else {
    el.textContent = 'No unit selected';
  }
}

function showView(view) {
  currentView = view;
  document.querySelectorAll('.nav-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.view === view);
  });
  const titles = {
    dashboard: 'Dashboard / Summary',
    parts: 'Parts Master',
    constraints: 'Constraints & Actions',
    units: 'Manage Units',
    help: 'Help & Guide'
  };
  if (view.startsWith('shop-')) {
    document.getElementById('pageTitle').textContent = view.replace('shop-', '') + ' Shop';
  } else {
    document.getElementById('pageTitle').textContent = titles[view] || view;
  }
  render();
  document.getElementById('sidebar').classList.add('-translate-x-full');
}

function toast(msg, type = 'success') {
  const el = document.getElementById('toast');
  const colors = { success: 'bg-emerald-600', error: 'bg-red-600', info: 'bg-blue-600' };
  el.className = `fixed bottom-6 right-6 z-50 text-white px-5 py-3 rounded-lg shadow-lg ${colors[type] || colors.info} show`;
  el.textContent = msg;
  setTimeout(() => el.classList.add('hidden'), 3000);
}

function openModal(html) {
  document.getElementById('modalContent').innerHTML = html;
  document.getElementById('modal').classList.remove('hidden');
}

function closeModal() {
  document.getElementById('modal').classList.add('hidden');
}

function render() {
  const content = document.getElementById('content');
  if (currentView === 'units') return renderUnits(content);
  if (currentView === 'help') return renderHelp(content);
  if (!currentUnitId) {
    content.innerHTML = `
      <div class="card text-center py-16">
        <p class="text-lg text-slate-500 mb-4">Please create or select a landing gear unit first.</p>
        <button onclick="showView('units')" class="btn-primary">Go to Manage Units</button>
      </div>`;
    return;
  }
  if (currentView === 'dashboard') return renderDashboard(content);
  if (currentView === 'parts') return renderParts(content);
  if (currentView === 'constraints') return renderConstraints(content);
  if (currentView.startsWith('shop-')) {
    const shop = currentView.replace('shop-', '');
    return renderShop(content, shop);
  }
}

function renderDashboard(container) {
  const unit = getUnit(currentUnitId);
  const prog = calcProgress(unit);
  const majors = {};
  unit.milestones.forEach(m => {
    if (!majors[m.major]) majors[m.major] = { weight: 0, weighted: 0 };
    const totalStd = unit.milestones.reduce((s, x) => s + (x.stdDays || 0), 0) || 1;
    const w = (m.stdDays || 0) / totalStd;
    majors[m.major].weight += w;
    majors[m.major].weighted += w * (m.completionPct || 0);
  });

  container.innerHTML = `
    <div class="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
      <div class="kpi"><div class="kpi-value text-blue-600">${(prog.overall * 100).toFixed(1)}%</div><div class="kpi-label">Overall Progress</div></div>
      <div class="kpi"><div class="kpi-value text-sm mt-1">${prog.status}</div><div class="kpi-label">Status</div></div>
      <div class="kpi"><div class="kpi-value text-sm mt-1">${prog.currentStage}</div><div class="kpi-label">Current Stage</div></div>
      <div class="kpi"><div class="kpi-value">${prog.daysElapsed ?? '—'}</div><div class="kpi-label">Days Elapsed</div></div>
      <div class="kpi"><div class="kpi-value">${prog.stdDuration}</div><div class="kpi-label">Std Duration (days)</div></div>
    </div>
    <div class="card mb-6">
      <div class="progress-bar h-3 mb-2"><div class="progress-fill" style="width:${Math.min(100, prog.overall * 100)}%"></div></div>
      <canvas id="progressChart" height="120"></canvas>
    </div>
    <div class="card">
      <div class="flex items-center justify-between mb-4">
        <h3 class="font-semibold">Milestones — enter Completion %</h3>
        <button onclick="saveMilestones()" class="btn-primary text-sm">💾 Save Changes</button>
      </div>
      <div class="overflow-x-auto max-h-[500px] overflow-y-auto">
        <table class="data-table">
          <thead><tr><th>Major Milestone</th><th>Activity</th><th>Std Days</th><th>Actual Days</th><th>Weight %</th><th>Completion %</th><th>Progress %</th><th>Remark</th></tr></thead>
          <tbody id="milestoneBody">
            ${unit.milestones.map(m => {
              const totalStd = unit.milestones.reduce((s, x) => s + (x.stdDays || 0), 0) || 1;
              const weight = ((m.stdDays || 0) / totalStd * 100).toFixed(1);
              const progress = (weight * (m.completionPct || 0)).toFixed(1);
              return `<tr data-id="${m.id}">
                <td class="font-medium">${m.major}</td><td>${m.activity}</td><td>${m.stdDays}</td>
                <td><input type="number" class="w-20" data-field="actualDays" value="${m.actualDays ?? ''}" min="0" step="0.5"></td>
                <td>${weight}%</td>
                <td><input type="number" class="w-20" data-field="completionPct" value="${((m.completionPct || 0) * 100).toFixed(0)}" min="0" max="100" step="5"></td>
                <td>${progress}%</td>
                <td><input type="text" class="w-40" data-field="remark" value="${m.remark || ''}"></td>
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    </div>`;

  const labels = Object.keys(majors);
  const data = labels.map(k => {
    const m = majors[k];
    return m.weight ? (m.weighted / m.weight * 100) : 0;
  });
  if (chartInstance) chartInstance.destroy();
  const ctx = document.getElementById('progressChart').getContext('2d');
  chartInstance = new Chart(ctx, {
    type: 'bar',
    data: { labels, datasets: [{ label: 'Completion %', data, backgroundColor: '#2563eb' }] },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, max: 100 }, x: { ticks: { maxRotation: 45, minRotation: 30 } } }
    }
  });
}

function saveMilestones() {
  document.querySelectorAll('#milestoneBody tr').forEach(row => {
    const id = Number(row.dataset.id);
    const fields = {};
    row.querySelectorAll('input').forEach(inp => {
      const f = inp.dataset.field;
      if (f === 'completionPct') fields.completionPct = (Number(inp.value) || 0) / 100;
      else if (f === 'actualDays') fields.actualDays = inp.value === '' ? null : Number(inp.value);
      else fields[f] = inp.value;
    });
    updateMilestone(currentUnitId, id, fields);
  });
  toast('Milestones saved');
  render();
}

function renderParts(container) {
  const parts = getParts(currentUnitId);
  container.innerHTML = `
    <div class="flex flex-wrap items-center gap-4 mb-4">
      <input type="text" id="partSearch" placeholder="🔍 Search description, PN, SN, FIG, remark..." class="flex-1 min-w-[200px]" oninput="filterParts()">
      <span class="text-sm text-slate-500">${parts.length} parts</span>
      <button onclick="openAddPartModal()" class="btn-primary">➕ Add Part</button>
    </div>
    <div class="card overflow-x-auto">
      <table class="data-table" id="partsTable">
        <thead><tr>
          <th><input type="checkbox" id="selectAll" onchange="toggleSelectAll(this)"></th>
          <th>FIG</th><th>Description</th><th>PN</th><th>SN</th><th>Location</th><th>Status</th><th>Remark</th><th>Assigned Shops</th><th></th>
        </tr></thead>
        <tbody id="partsBody">${parts.map(p => renderPartRow(p)).join('')}</tbody>
      </table>
      ${parts.length === 0 ? '<p class="text-center text-slate-400 py-8">No parts yet. Click “Add Part” to start.</p>' : ''}
    </div>
    <div class="mt-4 flex flex-wrap gap-3 items-center">
      <select id="assignShopSelect" class="w-40">${SHOPS.map(s => `<option value="${s}">${s}</option>`).join('')}</select>
      <button onclick="assignSelected()" class="btn-success text-sm">📌 Assign selected to shop (today)</button>
      <button onclick="savePartEdits()" class="btn-primary text-sm">💾 Save Location / Status / Remark</button>
    </div>`;
}

function renderPartRow(p) {
  const shops = p.assignments ? Object.keys(p.assignments).join(', ') : '';
  return `<tr data-id="${p.id}">
    <td><input type="checkbox" class="part-check" value="${p.id}"></td>
    <td>${p.fig_item || ''}</td>
    <td class="font-medium max-w-xs truncate">${p.description || ''}</td>
    <td>${p.pn || ''}</td><td>${p.sn || ''}</td>
    <td><select data-field="physical_location" class="w-36"><option value="">—</option>${PHYSICAL_LOCATIONS.map(l => `<option value="${l}" ${p.physical_location === l ? 'selected' : ''}>${l}</option>`).join('')}</select></td>
    <td><select data-field="status" class="w-40">${STATUSES.map(s => `<option value="${s}" ${p.status === s ? 'selected' : ''}>${s}</option>`).join('')}</select></td>
    <td><input type="text" data-field="remark" class="w-32" value="${p.remark || ''}"></td>
    <td class="text-xs text-slate-500">${shops}</td>
    <td><button onclick="deletePartConfirm(${p.id})" class="text-red-600 hover:underline text-xs">Delete</button></td>
  </tr>`;
}

function filterParts() {
  const q = document.getElementById('partSearch').value;
  document.getElementById('partsBody').innerHTML = getParts(currentUnitId, q).map(p => renderPartRow(p)).join('');
}

function toggleSelectAll(el) {
  document.querySelectorAll('.part-check').forEach(c => c.checked = el.checked);
}

function assignSelected() {
  const shop = document.getElementById('assignShopSelect').value;
  const ids = [...document.querySelectorAll('.part-check:checked')].map(c => Number(c.value));
  if (!ids.length) return toast('Select at least one part', 'error');
  ids.forEach(id => assignToShop(currentUnitId, id, shop));
  toast(`Assigned ${ids.length} part(s) to ${shop}`);
  render();
}

function savePartEdits() {
  document.querySelectorAll('#partsBody tr').forEach(row => {
    const id = Number(row.dataset.id);
    const data = {};
    row.querySelectorAll('[data-field]').forEach(el => { data[el.dataset.field] = el.value; });
    updatePart(currentUnitId, id, data);
  });
  toast('Changes saved');
  render();
}

function deletePartConfirm(id) {
  if (confirm('Delete this part?')) { deletePart(currentUnitId, id); toast('Part deleted'); render(); }
}

function openAddPartModal() {
  openModal(`
    <h3 class="text-lg font-semibold mb-4">Add New Part</h3>
    <div class="space-y-3">
      <div class="grid grid-cols-2 gap-3">
        <div><label class="text-xs text-slate-500">FIG ITEM</label><input id="m_fig" class="w-full"></div>
        <div><label class="text-xs text-slate-500">PN</label><input id="m_pn" class="w-full"></div>
        <div class="col-span-2"><label class="text-xs text-slate-500">Description *</label><input id="m_desc" class="w-full"></div>
        <div><label class="text-xs text-slate-500">SN</label><input id="m_sn" class="w-full"></div>
        <div><label class="text-xs text-slate-500">TSFN/RID</label><input id="m_tsfn" class="w-full"></div>
        <div><label class="text-xs text-slate-500">QTY</label><input id="m_qty" type="number" value="1" min="0" class="w-full"></div>
        <div><label class="text-xs text-slate-500">Physical Location</label>
          <select id="m_loc" class="w-full"><option value="">—</option>${PHYSICAL_LOCATIONS.map(l => `<option>${l}</option>`).join('')}</select></div>
        <div><label class="text-xs text-slate-500">Next Shop</label>
          <select id="m_next" class="w-full"><option value="">—</option>${SHOPS.map(s => `<option>${s}</option>`).join('')}</select></div>
        <div><label class="text-xs text-slate-500">Status</label>
          <select id="m_status" class="w-full">${STATUSES.map(s => `<option>${s}</option>`).join('')}</select></div>
        <div class="col-span-2"><label class="text-xs text-slate-500">Remark</label><input id="m_remark" class="w-full"></div>
      </div>
      <div class="flex justify-end gap-2 mt-4">
        <button onclick="closeModal()" class="btn-secondary">Cancel</button>
        <button onclick="submitAddPart()" class="btn-primary">Add Part</button>
      </div>
    </div>`);
}

function submitAddPart() {
  const desc = document.getElementById('m_desc').value.trim();
  if (!desc) return toast('Description is required', 'error');
  addPart(currentUnitId, {
    fig_item: document.getElementById('m_fig').value,
    description: desc,
    pn: document.getElementById('m_pn').value,
    sn: document.getElementById('m_sn').value,
    tsfn_rid: document.getElementById('m_tsfn').value,
    qty: Number(document.getElementById('m_qty').value) || 1,
    physical_location: document.getElementById('m_loc').value,
    next_shop: document.getElementById('m_next').value,
    status: document.getElementById('m_status').value,
    remark: document.getElementById('m_remark').value
  });
  closeModal();
  toast('Part added');
  render();
}

function renderShop(container, shop) {
  const parts = getShopParts(currentUnitId, shop);
  container.innerHTML = `
    <div class="flex items-center justify-between mb-4">
      <p class="text-sm text-slate-500">Parts with an Assign date for this shop appear here. Local fields (Sent, Target, EDD, Task, Notes) are editable.</p>
      <span class="badge badge-blue">${parts.length} parts</span>
    </div>
    <div class="card overflow-x-auto">
      <table class="data-table">
        <thead><tr>
          <th>Description</th><th>PN</th><th>SN</th><th>Assign Date</th><th>Location</th><th>Status</th>
          <th>Sent</th><th>Target</th><th>EDD</th><th>Task</th><th>Notes</th><th>Progress</th><th>Meet plan?</th><th></th>
        </tr></thead>
        <tbody>
          ${parts.map(p => {
            const a = p.assignments[shop];
            const prog = computeProgress(p.status);
            const meet = meetPlan(prog, a.target_date, a.edd);
            const meetBadge = meet === 'Yes' ? 'badge-green' : meet === 'Late' ? 'badge-red' : meet === 'On track' ? 'badge-blue' : 'badge-gray';
            return `<tr data-pid="${p.id}">
              <td class="font-medium max-w-[180px] truncate">${p.description || ''}</td>
              <td>${p.pn || ''}</td><td>${p.sn || ''}</td><td>${a.assign_date || ''}</td>
              <td>${p.physical_location || ''}</td><td class="text-xs">${p.status || ''}</td>
              <td><input type="date" data-field="sent_date" class="w-32" value="${a.sent_date || ''}"></td>
              <td><input type="date" data-field="target_date" class="w-32" value="${a.target_date || ''}"></td>
              <td><input type="date" data-field="edd" class="w-32" value="${a.edd || ''}"></td>
              <td><input type="text" data-field="task" class="w-28" value="${a.task || ''}"></td>
              <td><input type="text" data-field="notes" class="w-28" value="${a.notes || ''}"></td>
              <td>${(prog * 100).toFixed(0)}%</td>
              <td><span class="badge ${meetBadge}">${meet || '—'}</span></td>
              <td><button onclick="unassignShop(${p.id}, '${shop}')" class="text-red-600 text-xs hover:underline">Unassign</button></td>
            </tr>`;
          }).join('')}
        </tbody>
      </table>
      ${parts.length === 0 ? '<p class="text-center text-slate-400 py-8">No parts assigned to this shop yet. Go to Parts Master and assign some.</p>' : ''}
    </div>
    ${parts.length ? `<div class="mt-4"><button onclick="saveShopFields('${shop}')" class="btn-primary">💾 Save local fields</button></div>` : ''}`;
}

function saveShopFields(shop) {
  document.querySelectorAll('tr[data-pid]').forEach(row => {
    const pid = Number(row.dataset.pid);
    const fields = {};
    row.querySelectorAll('[data-field]').forEach(el => { fields[el.dataset.field] = el.value || null; });
    updateAssignment(currentUnitId, pid, shop, fields);
  });
  toast('Shop fields saved');
  render();
}

function unassignShop(partId, shop) {
  if (confirm('Unassign this part from the shop?')) {
    unassignFromShop(currentUnitId, partId, shop);
    toast('Unassigned');
    render();
  }
}

function renderConstraints(container) {
  const unit = getUnit(currentUnitId);
  container.innerHTML = `
    <div class="grid md:grid-cols-2 gap-6">
      <div class="card">
        <h3 class="font-semibold mb-3">Constraining Issues</h3>
        <div class="space-y-2 mb-4">
          <input id="c_issue" placeholder="Issue / Constraint" class="w-full">
          <input id="c_impact" placeholder="Impact" class="w-full">
          <div class="grid grid-cols-2 gap-2">
            <input id="c_assigned" placeholder="Assigned to" class="w-full">
            <input id="c_target" type="date" class="w-full">
          </div>
          <button onclick="submitConstraint()" class="btn-primary text-sm">Add Constraint</button>
        </div>
        <div class="space-y-2">
          ${(unit.constraints || []).map(c => `
            <div class="border border-slate-200 rounded-lg p-3 text-sm">
              <div class="font-medium">${c.issue}</div>
              <div class="text-slate-500">${c.impact || ''}</div>
              <div class="text-xs text-slate-400 mt-1">${c.assigned_to || ''} · ${c.target_fix_date || ''} · ${c.status}</div>
            </div>`).join('') || '<p class="text-slate-400 text-sm">No constraints yet.</p>'}
        </div>
      </div>
      <div class="card">
        <h3 class="font-semibold mb-3">Next Action Items</h3>
        <div class="space-y-2 mb-4">
          <input id="a_action" placeholder="Action" class="w-full">
          <div class="grid grid-cols-2 gap-2">
            <input id="a_assigned" placeholder="Assigned to" class="w-full">
            <input id="a_target" type="date" class="w-full">
          </div>
          <select id="a_status" class="w-full"><option>Open</option><option>In Progress</option><option>Done</option><option>Cancelled</option></select>
          <button onclick="submitAction()" class="btn-primary text-sm">Add Action Item</button>
        </div>
        <div class="space-y-2">
          ${(unit.actions || []).map(a => `
            <div class="border border-slate-200 rounded-lg p-3 text-sm">
              <div class="font-medium">${a.action}</div>
              <div class="text-xs text-slate-400 mt-1">${a.assigned_to || ''} · ${a.target_date || ''} · <span class="badge badge-blue">${a.status}</span></div>
            </div>`).join('') || '<p class="text-slate-400 text-sm">No action items yet.</p>'}
        </div>
      </div>
    </div>`;
}

function submitConstraint() {
  const issue = document.getElementById('c_issue').value.trim();
  if (!issue) return toast('Issue is required', 'error');
  addConstraint(currentUnitId, {
    issue,
    impact: document.getElementById('c_impact').value,
    assigned_to: document.getElementById('c_assigned').value,
    target_fix_date: document.getElementById('c_target').value || null
  });
  toast('Constraint added');
  render();
}

function submitAction() {
  const action = document.getElementById('a_action').value.trim();
  if (!action) return toast('Action is required', 'error');
  addAction(currentUnitId, {
    action,
    assigned_to: document.getElementById('a_assigned').value,
    target_date: document.getElementById('a_target').value || null,
    status: document.getElementById('a_status').value
  });
  toast('Action added');
  render();
}

function renderUnits(container) {
  const units = getUnits();
  container.innerHTML = `
    <div class="grid md:grid-cols-2 gap-6">
      <div class="card">
        <h3 class="font-semibold mb-4">Create New Unit</h3>
        <div class="space-y-3">
          <div class="grid grid-cols-2 gap-3">
            <div><label class="text-xs text-slate-500">Aircraft</label><input id="u_aircraft" class="w-full"></div>
            <div><label class="text-xs text-slate-500">Tail number</label><input id="u_tail" class="w-full"></div>
            <div class="col-span-2"><label class="text-xs text-slate-500">Component description</label><input id="u_comp" class="w-full"></div>
            <div><label class="text-xs text-slate-500">Part number</label><input id="u_pn" class="w-full"></div>
            <div><label class="text-xs text-slate-500">Serial number *</label><input id="u_sn" class="w-full"></div>
            <div><label class="text-xs text-slate-500">Induction date</label><input id="u_ind" type="date" class="w-full"></div>
            <div><label class="text-xs text-slate-500">Target completion</label><input id="u_target" type="date" class="w-full"></div>
            <div class="col-span-2"><label class="text-xs text-slate-500">Location (unit)</label><input id="u_loc" class="w-full"></div>
          </div>
          <button onclick="submitCreateUnit()" class="btn-primary">Create Unit</button>
        </div>
      </div>
      <div class="card">
        <h3 class="font-semibold mb-4">Existing Units</h3>
        <div class="space-y-2">
          ${units.map(u => `
            <div class="flex items-center justify-between border border-slate-200 rounded-lg p-3">
              <div>
                <div class="font-medium">${u.serial_number || 'No SN'}</div>
                <div class="text-xs text-slate-500">${u.aircraft || ''} · ${u.tail_number || ''} · ${u.component_description || ''}</div>
              </div>
              <div class="flex gap-2">
                <button onclick="selectUnit(${u.id})" class="btn-secondary text-xs py-1">Select</button>
                <button onclick="deleteUnitConfirm(${u.id})" class="text-red-600 text-xs hover:underline">Delete</button>
              </div>
            </div>`).join('') || '<p class="text-slate-400">No units yet.</p>'}
        </div>
      </div>
    </div>`;
}

function submitCreateUnit() {
  const sn = document.getElementById('u_sn').value.trim();
  if (!sn) return toast('Serial number is required', 'error');
  const id = createUnit({
    aircraft: document.getElementById('u_aircraft').value,
    tail_number: document.getElementById('u_tail').value,
    component_description: document.getElementById('u_comp').value,
    part_number: document.getElementById('u_pn').value,
    serial_number: sn,
    induction_date: document.getElementById('u_ind').value || null,
    target_completion_date: document.getElementById('u_target').value || null,
    location: document.getElementById('u_loc').value
  });
  currentUnitId = id;
  localStorage.setItem('lg_current_unit', id);
  refreshUnitSelect();
  toast('Unit created');
  showView('dashboard');
}

function selectUnit(id) {
  currentUnitId = id;
  localStorage.setItem('lg_current_unit', id);
  refreshUnitSelect();
  showView('dashboard');
}

function deleteUnitConfirm(id) {
  if (confirm('Delete this unit and all its parts? This cannot be undone.')) {
    deleteUnit(id);
    if (currentUnitId === id) currentUnitId = null;
    refreshUnitSelect();
    toast('Unit deleted');
    render();
  }
}

function renderHelp(container) {
  container.innerHTML = `
    <div class="card max-w-3xl">
      <h2 class="text-xl font-bold mb-4">User Guide — Landing Gear Overhaul Tracker</h2>
      <p class="text-slate-600 mb-4">This website replaces the Excel “Landing Gear Overhaul — Progress & Parts Control” workbook with a modern browser-based system.</p>
      <h3 class="font-semibold mt-6 mb-2">Workflow</h3>
      <ol class="list-decimal pl-5 space-y-1 text-sm">
        <li><strong>Create Unit</strong> — Manage Units → enter Serial number, Aircraft, Induction date…</li>
        <li><strong>Parts Master</strong> — Add parts. Set Physical Location and Status.</li>
        <li><strong>Assign to shops</strong> — Select parts → choose shop → “Assign selected to shop (today)”.</li>
        <li><strong>Shop pages</strong> — Update Sent / Target / EDD / Task. Progress & Meet plan calculate automatically.</li>
        <li><strong>Dashboard</strong> — Enter Completion % for each milestone. Overall progress updates live.</li>
        <li><strong>Constraints & Actions</strong> — Track blockers and next steps.</li>
      </ol>
      <h3 class="font-semibold mt-6 mb-2">Status → Progress mapping</h3>
      <ul class="list-disc pl-5 text-sm space-y-1">
        <li>Completed / BUSHING INSTALLED / NDT PASSED / … → <strong>100%</strong></li>
        <li>Contains “PROCESS” or “WFP” → <strong>50%</strong></li>
        <li>Else → <strong>0%</strong></li>
      </ul>
      <h3 class="font-semibold mt-6 mb-2">Data storage</h3>
      <p class="text-sm text-slate-600">All data is stored in your browser’s localStorage. Use <strong>Export JSON</strong> to back up or move data to another computer. Use <strong>Import JSON</strong> to restore.</p>
    </div>`;
}

function exportData() {
  const db = loadDB();
  const blob = new Blob([JSON.stringify(db, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `lg_overhaul_backup_${new Date().toISOString().slice(0, 10)}.json`;
  a.click();
  toast('Exported');
}

function importData() {
  document.getElementById('importFile').click();
}

function handleImport(e) {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const data = JSON.parse(reader.result);
      if (!data.units) throw new Error('Invalid file');
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
      currentUnitId = null;
      refreshUnitSelect();
      toast('Import successful');
      showView('dashboard');
    } catch (err) {
      toast('Import failed: ' + err.message, 'error');
    }
  };
  reader.readAsText(file);
  e.target.value = '';
}
