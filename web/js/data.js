/**
 * Data layer – localStorage based
 * Structure mirrors the original Excel + Streamlit app
 */

const STORAGE_KEY = 'lg_overhaul_data_v1';

const SHOPS = ['Machine', 'NDT', 'Plating', 'Harness', 'Paint', 'Purchasing'];

const PHYSICAL_LOCATIONS = [
  'PAINT SHOP', 'LG SHOP', 'HYD SHOP', 'NDT SHOP', 'MACHINE SHOP',
  'HARNESS SHOP', 'PLATING SHOP', 'Receiving', 'Central Warehouse',
  'Hangar Q400', 'Hangar B737', 'Stores', 'Scrap', 'Hangar / Bay A',
  'Hangar / Bay B', 'Warehouse'
];

const STATUSES = [
  'Not Started', 'In Process', 'Completed', 'On Hold', 'WFP',
  'Disassembled', 'Assembled', 'BUSHING REMOVED',
  'BUSHING MANUFACTURING IN PROCESS', 'BUSHING INSTALLED',
  'Paint Striped', 'Repainted', 'Cadmium Stripped', 'Cadmium Replated',
  'Chromium Striped', 'Chromium Replated',
  'NDT PERFORMED AND FAILED', 'NDT PERFORMED AND PASSED',
  'ENGINEERING COMMUNICATION AND INVENTORY IS BEING PERFORMED'
];

const DEFAULT_MILESTONES = [
  { major: 'Document', activity: 'Unserviceable', stdDays: 2 },
  { major: 'Document', activity: 'LLP list', stdDays: 0 },
  { major: 'Document', activity: 'Non-Incident Statement letter (NIS)', stdDays: 0 },
  { major: 'Document', activity: 'Task card', stdDays: 0 },
  { major: 'Document', activity: 'Work package creation', stdDays: 0 },
  { major: 'Preliminary inspection', activity: 'Document checking with physical unit', stdDays: 1 },
  { major: 'Preliminary inspection', activity: 'Component inspection for (discoloration, missing, damage and adverse condition)', stdDays: 0 },
  { major: 'Incoming test', activity: 'Test to know level of disassembly in case of repair', stdDays: 1 },
  { major: 'Disassembly', activity: 'Fully (overhaul) or partially based on fault', stdDays: 2 },
  { major: 'Cleaning', activity: 'All parts cleaning', stdDays: 2 },
  { major: 'Part Inspection', activity: 'Perform all visual inspection', stdDays: 3 },
  { major: 'Part inventory', activity: 'Based on IPL identify available and missing parts', stdDays: 3 },
  { major: 'Part inventory', activity: 'List 100% to be changed', stdDays: 0 },
  { major: 'Part inventory', activity: 'List inspection failed parts', stdDays: 0 },
  { major: 'Part inventory', activity: 'Segregate part routed to bushing removal', stdDays: 0 },
  { major: 'Part inventory', activity: 'Segregate part sent directly striping', stdDays: 0 },
  { major: 'Communication', activity: 'Communicate engineering for 3rd party / OEM / technical support', stdDays: 2 },
  { major: 'Communication', activity: 'Send email to warehouse to issue stocked items', stdDays: 0 },
  { major: 'Communication', activity: 'Send email to purchasing for parts to be purchased', stdDays: 0 },
  { major: 'CMT Engineering', activity: 'AD/SB, upgrade list, obsolete list', stdDays: 1 },
  { major: 'Part routing to other shop', activity: 'Send part to bushing removal', stdDays: 2 },
  { major: 'Part routing to other shop', activity: 'Send part to striping and cleaning', stdDays: 0 },
  { major: 'Part routing to other shop', activity: 'Send parts to NDT', stdDays: 0 },
  { major: 'Part routing to other shop', activity: 'Send part to plating', stdDays: 0 },
  { major: 'Part routing to other shop', activity: 'Send part for bushing installation', stdDays: 0 },
  { major: 'Part routing to other shop', activity: 'Send part to painting', stdDays: 0 },
  { major: 'Part routing to other shop', activity: 'Send part to harness shop', stdDays: 0 },
  { major: 'Machine shop', activity: 'Bushing removal', stdDays: 1 },
  { major: 'Machine shop', activity: 'Bushing Manufacturing', stdDays: 10 },
  { major: 'Machine shop', activity: 'Bushing installation', stdDays: 4 },
  { major: 'NDT', activity: 'Magnetic part inspection', stdDays: 4 },
  { major: 'NDT', activity: 'Fluorescent inspection', stdDays: 1 },
  { major: 'Plating', activity: 'LHE', stdDays: 4 },
  { major: 'Plating', activity: 'Chrome', stdDays: 0 },
  { major: 'Plating', activity: 'Cadmium', stdDays: 0 },
  { major: 'Plating', activity: 'CA anodizing', stdDays: 0 },
  { major: 'Paint shop', activity: 'Primer', stdDays: 1 },
  { major: 'Paint shop', activity: 'Top coat', stdDays: 1 },
  { major: 'Part collecting from other shop', activity: 'Collect from bushing removal → stripping', stdDays: 1 },
  { major: 'Part collecting from other shop', activity: 'Collect from striping → NDT', stdDays: 0 },
  { major: 'Part collecting from other shop', activity: 'Collect from NDT → machine / plating', stdDays: 0 },
  { major: 'Part collecting from other shop', activity: 'Collect from plating', stdDays: 0 },
  { major: 'Part collecting from other shop', activity: 'Collect from bushing installation', stdDays: 0 },
  { major: 'Part collecting from other shop', activity: 'Collect from painting', stdDays: 0 },
  { major: 'Part collecting from other shop', activity: 'Collect from harness shop', stdDays: 0 },
  { major: 'Part collecting from other shop', activity: 'Ordered part collection from warehouse', stdDays: 0 },
  { major: 'Assembly', activity: 'Inspecting received LLP and certifying', stdDays: 5 },
  { major: 'Assembly', activity: 'Inspecting plated/painted/bushed parts and certifying', stdDays: 0 },
  { major: 'Assembly', activity: 'Assembling all parts', stdDays: 0 },
  { major: 'Testing and certifying the landing gear', activity: 'Testing the assy landing gear', stdDays: 4 },
  { major: 'Testing and certifying the landing gear', activity: 'Completing all connections and lubrication', stdDays: 0 },
  { major: 'Testing and certifying the landing gear', activity: 'Certifying the landing gear', stdDays: 0 },
  { major: 'Testing and certifying the landing gear', activity: 'Packing and storage', stdDays: 0 },
];

// ---------- Storage helpers ----------
function loadDB() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { units: [], nextIds: { unit: 1, part: 1, assignment: 1, constraint: 1, action: 1 } };
    return JSON.parse(raw);
  } catch (e) {
    console.error(e);
    return { units: [], nextIds: { unit: 1, part: 1, assignment: 1, constraint: 1, action: 1 } };
  }
}

function saveDB(db) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(db));
}

function uid(db, type) {
  const id = db.nextIds[type] || 1;
  db.nextIds[type] = id + 1;
  return id;
}

// ---------- Units ----------
function getUnits() {
  return loadDB().units;
}

function getUnit(id) {
  return loadDB().units.find(u => u.id === id) || null;
}

function createUnit(data) {
  const db = loadDB();
  const unit = {
    id: uid(db, 'unit'),
    aircraft: data.aircraft || '',
    tail_number: data.tail_number || '',
    component_description: data.component_description || '',
    part_number: data.part_number || '',
    serial_number: data.serial_number || '',
    induction_date: data.induction_date || null,
    completion_date: data.completion_date || null,
    location: data.location || '',
    target_completion_date: data.target_completion_date || null,
    milestones: DEFAULT_MILESTONES.map((m, i) => ({
      id: i + 1,
      major: m.major,
      activity: m.activity,
      stdDays: m.stdDays,
      actualDays: null,
      completionPct: 0,
      remark: ''
    })),
    parts: [],
    constraints: [],
    actions: [],
    created_at: new Date().toISOString()
  };
  db.units.push(unit);
  saveDB(db);
  return unit.id;
}

function updateUnit(id, data) {
  const db = loadDB();
  const u = db.units.find(x => x.id === id);
  if (!u) return;
  Object.assign(u, data);
  saveDB(db);
}

function deleteUnit(id) {
  const db = loadDB();
  db.units = db.units.filter(u => u.id !== id);
  saveDB(db);
}

// ---------- Milestones ----------
function updateMilestone(unitId, milestoneId, fields) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  const m = u.milestones.find(x => x.id === milestoneId);
  if (!m) return;
  Object.assign(m, fields);
  saveDB(db);
}

function calcProgress(unit) {
  if (!unit || !unit.milestones) {
    return { overall: 0, status: 'NOT STARTED', currentStage: 'Document', stdDuration: 0, daysElapsed: null };
  }
  const totalStd = unit.milestones.reduce((s, m) => s + (m.stdDays || 0), 0) || 1;
  let overall = 0;
  unit.milestones.forEach(m => {
    const w = (m.stdDays || 0) / totalStd;
    overall += w * (m.completionPct || 0);
  });

  let status = 'NOT STARTED';
  if (overall >= 1) status = 'COMPLETED';
  else if (overall >= 0.75) status = 'NEARING COMPLETION';
  else if (overall >= 0.4) status = 'IN PROGRESS';
  else if (overall > 0) status = 'STARTED';

  let currentStage = 'All stages complete';
  const majors = [...new Set(unit.milestones.map(m => m.major))];
  for (const major of majors) {
    const subset = unit.milestones.filter(m => m.major === major);
    if (subset.some(m => (m.completionPct || 0) < 1)) {
      currentStage = major;
      break;
    }
  }

  let daysElapsed = null;
  if (unit.induction_date) {
    const ind = new Date(unit.induction_date);
    daysElapsed = Math.floor((Date.now() - ind.getTime()) / 86400000);
  }

  return { overall, status, currentStage, stdDuration: totalStd, daysElapsed };
}

// ---------- Parts ----------
function getParts(unitId, search = '') {
  const u = getUnit(unitId);
  if (!u) return [];
  let parts = u.parts || [];
  if (search) {
    const s = search.toLowerCase();
    parts = parts.filter(p =>
      (p.description || '').toLowerCase().includes(s) ||
      (p.pn || '').toLowerCase().includes(s) ||
      (p.sn || '').toLowerCase().includes(s) ||
      (p.fig_item || '').toLowerCase().includes(s) ||
      (p.remark || '').toLowerCase().includes(s)
    );
  }
  return parts;
}

function addPart(unitId, data) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return null;
  const part = {
    id: uid(db, 'part'),
    fig_item: data.fig_item || '',
    description: data.description || '',
    pn: data.pn || '',
    sn: data.sn || '',
    tsfn_rid: data.tsfn_rid || '',
    qty: data.qty ?? 1,
    physical_location: data.physical_location || '',
    next_shop: data.next_shop || '',
    remark: data.remark || '',
    status: data.status || 'Not Started',
    assignments: {},
    created_at: new Date().toISOString()
  };
  u.parts.push(part);
  saveDB(db);
  return part.id;
}

function updatePart(unitId, partId, data) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  const p = u.parts.find(x => x.id === partId);
  if (!p) return;
  Object.assign(p, data);
  saveDB(db);
}

function deletePart(unitId, partId) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  u.parts = u.parts.filter(p => p.id !== partId);
  saveDB(db);
}

function assignToShop(unitId, partId, shop, date = null) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  const p = u.parts.find(x => x.id === partId);
  if (!p) return;
  if (!p.assignments) p.assignments = {};
  p.assignments[shop] = {
    assign_date: date || new Date().toISOString().slice(0, 10),
    sent_date: p.assignments[shop]?.sent_date || null,
    target_date: p.assignments[shop]?.target_date || null,
    edd: p.assignments[shop]?.edd || null,
    task: p.assignments[shop]?.task || '',
    notes: p.assignments[shop]?.notes || ''
  };
  saveDB(db);
}

function unassignFromShop(unitId, partId, shop) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  const p = u.parts.find(x => x.id === partId);
  if (!p || !p.assignments) return;
  delete p.assignments[shop];
  saveDB(db);
}

function updateAssignment(unitId, partId, shop, fields) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  const p = u.parts.find(x => x.id === partId);
  if (!p || !p.assignments || !p.assignments[shop]) return;
  Object.assign(p.assignments[shop], fields);
  saveDB(db);
}

function getShopParts(unitId, shop) {
  const parts = getParts(unitId);
  return parts.filter(p => p.assignments && p.assignments[shop]);
}

// Progress helpers
function computeProgress(status) {
  if (!status) return 0;
  const s = status.toUpperCase();
  const done = ['COMPLETED', 'BUSHING REMOVED', 'BUSHING INSTALLED', 'CADMIUM REPLATED',
                'REPAINTED', 'ASSEMBLED', 'NDT PERFORMED AND PASSED'];
  if (done.some(k => s.includes(k))) return 1;
  if (s.includes('PROCESS') || s.includes('WFP')) return 0.5;
  return 0;
}

function meetPlan(progress, targetDate, edd) {
  if (progress == null || !targetDate) return '';
  const today = new Date().toISOString().slice(0, 10);
  if (progress >= 1) {
    if (!edd || edd <= targetDate) return 'Yes';
    return 'No';
  }
  if (today > targetDate) return 'Late';
  return 'On track';
}

// Constraints & Actions
function addConstraint(unitId, data) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  u.constraints.push({
    id: uid(db, 'constraint'),
    issue: data.issue || '',
    impact: data.impact || '',
    assigned_to: data.assigned_to || '',
    target_fix_date: data.target_fix_date || null,
    status: 'Open',
    created_at: new Date().toISOString()
  });
  saveDB(db);
}

function addAction(unitId, data) {
  const db = loadDB();
  const u = db.units.find(x => x.id === unitId);
  if (!u) return;
  u.actions.push({
    id: uid(db, 'action'),
    action: data.action || '',
    assigned_to: data.assigned_to || '',
    target_date: data.target_date || null,
    status: data.status || 'Open',
    created_at: new Date().toISOString()
  });
  saveDB(db);
}
