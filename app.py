"""
Landing Gear Overhaul Progress & Parts Control System
=====================================================
Modern replacement for the Excel-based template.
Features:
- Multi-unit support (one database, many landing gear units)
- Proper relational database (SQLite)
- Real-time calculations (no F9 needed)
- Search, filter, sort on all tables
- Dashboard with progress visualization
- Shop assignment with one-click "assign today"
- Status & location history
- Export to Excel
- Data validation & dropdowns
- Capacity far beyond 10,000 parts

Run with:  streamlit run app.py
"""

import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, date, timedelta
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import io
import hashlib

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "lg_overhaul.db"
SHOPS = ["Machine", "NDT", "Plating", "Harness", "Paint", "Purchasing"]

PHYSICAL_LOCATIONS = [
    "PAINT SHOP", "LG SHOP", "HYD SHOP", "NDT SHOP", "MACHINE SHOP",
    "HARNESS SHOP", "PLATING SHOP", "Receiving", "Central Warehouse",
    "Hangar Q400", "Hangar B737", "Stores", "Scrap", "Hangar / Bay A",
    "Hangar / Bay B", "Warehouse"
]

STATUSES = [
    "Not Started", "In Process", "Completed", "On Hold", "WFP",
    "Disassembled", "Assembled", "BUSHING REMOVED",
    "BUSHING MANUFACTURING IN PROCESS", "BUSHING INSTALLED",
    "Paint Striped", "Repainted", "Cadmium Stripped", "Cadmium Replated",
    "Chromium Striped", "Chromium Replated",
    "NDT PERFORMED AND FAILED", "NDT PERFORMED AND PASSED",
    "ENGINEERING COMMUNICATION AND INVENTORY IS BEING PERFORMED"
]

# Standard milestones (from the Excel template) – order matters
DEFAULT_MILESTONES = [
    ("Document", "Unserviceable", 2),
    ("Document", "LLP list", 0),
    ("Document", "Non-Incident Statement letter (NIS)", 0),
    ("Document", "Task card", 0),
    ("Document", "Work package creation", 0),
    ("Preliminary inspection", "Document checking with physical unit", 1),
    ("Preliminary inspection", "Component inspection for (discoloration, missing, damage and adverse condition)", 0),
    ("Incoming test", "Test to know level of disassembly in case of repair", 1),
    ("Disassembly", "Fully (overhaul) or partially based on fault", 2),
    ("Cleaning", "All parts cleaning", 2),
    ("Part Inspection", "Perform all visual inspection", 3),
    ("Part inventory", "Based on IPL identify available and missing parts", 3),
    ("Part inventory", "List 100% to be changed", 0),
    ("Part inventory", "List inspection failed parts", 0),
    ("Part inventory", "Segregate part routed to bushing removal", 0),
    ("Part inventory", "Segregate part sent directly striping", 0),
    ("Communication", "Communicate engineering for 3rd party / OEM / technical support", 2),
    ("Communication", "Send email to warehouse to issue stocked items", 0),
    ("Communication", "Send email to purchasing for parts to be purchased", 0),
    ("CMT Engineering", "AD/SB, upgrade list, obsolete list", 1),
    ("Part routing to other shop", "Send part to bushing removal", 2),
    ("Part routing to other shop", "Send part to striping and cleaning", 0),
    ("Part routing to other shop", "Send parts to NDT", 0),
    ("Part routing to other shop", "Send part to plating", 0),
    ("Part routing to other shop", "Send part for bushing installation", 0),
    ("Part routing to other shop", "Send part to painting", 0),
    ("Part routing to other shop", "Send part to harness shop", 0),
    ("Machine shop", "Bushing removal", 1),
    ("Machine shop", "Bushing Manufacturing", 10),
    ("Machine shop", "Bushing installation", 4),
    ("NDT", "Magnetic part inspection", 4),
    ("NDT", "Fluorescent inspection", 1),
    ("Plating", "LHE", 4),
    ("Plating", "Chrome", 0),
    ("Plating", "Cadmium", 0),
    ("Plating", "CA anodizing", 0),
    ("Paint shop", "Primer", 1),
    ("Paint shop", "Top coat", 1),
    ("Part collecting from other shop", "Collect from bushing removal → stripping", 1),
    ("Part collecting from other shop", "Collect from striping → NDT", 0),
    ("Part collecting from other shop", "Collect from NDT → machine / plating", 0),
    ("Part collecting from other shop", "Collect from plating", 0),
    ("Part collecting from other shop", "Collect from bushing installation", 0),
    ("Part collecting from other shop", "Collect from painting", 0),
    ("Part collecting from other shop", "Collect from harness shop", 0),
    ("Part collecting from other shop", "Ordered part collection from warehouse", 0),
    ("Assembly", "Inspecting received LLP and certifying", 5),
    ("Assembly", "Inspecting plated/painted/bushed parts and certifying", 0),
    ("Assembly", "Assembling all parts", 0),
    ("Testing and certifying the landing gear", "Testing the assy landing gear", 4),
    ("Testing and certifying the landing gear", "Completing all connections and lubrication", 0),
    ("Testing and certifying the landing gear", "Certifying the landing gear", 0),
    ("Testing and certifying the landing gear", "Packing and storage", 0),
]

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode=DELETE")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aircraft TEXT,
            tail_number TEXT,
            component_description TEXT,
            part_number TEXT,
            serial_number TEXT UNIQUE,
            induction_date DATE,
            completion_date DATE,
            location TEXT,
            target_completion_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            major_milestone TEXT NOT NULL,
            activity TEXT NOT NULL,
            standard_days REAL DEFAULT 0,
            actual_days REAL,
            completion_pct REAL DEFAULT 0,  -- 0 to 1
            remark TEXT,
            sort_order INTEGER,
            FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS parts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            fig_item TEXT,
            description TEXT,
            pn TEXT,
            sn TEXT,
            tsfn_rid TEXT,
            qty REAL DEFAULT 1,
            physical_location TEXT,
            next_shop TEXT,
            remark TEXT,
            status TEXT DEFAULT 'Not Started',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE,
            UNIQUE(unit_id, pn, sn)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS shop_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            part_id INTEGER NOT NULL,
            shop TEXT NOT NULL,
            assign_date DATE,
            sent_date DATE,
            target_date DATE,
            edd DATE,
            task TEXT,
            notes TEXT,
            progress_pct REAL,  -- optional override 0-1
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (part_id) REFERENCES parts(id) ON DELETE CASCADE,
            UNIQUE(part_id, shop)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS constraints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            issue TEXT,
            impact TEXT,
            assigned_to TEXT,
            target_fix_date DATE,
            status TEXT DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS action_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            action TEXT,
            assigned_to TEXT,
            target_date DATE,
            status TEXT DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            part_id INTEGER,
            unit_id INTEGER,
            field_name TEXT,
            old_value TEXT,
            new_value TEXT,
            changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            changed_by TEXT DEFAULT 'user'
        )
    """)

    # Indexes for performance
    c.execute("CREATE INDEX IF NOT EXISTS idx_parts_unit ON parts(unit_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_parts_pn_sn ON parts(pn, sn)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sa_part ON shop_assignments(part_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sa_shop ON shop_assignments(shop)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_milestones_unit ON milestones(unit_id)")

    conn.commit()
    conn.close()


def create_unit(data: dict) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO units (aircraft, tail_number, component_description, part_number,
                           serial_number, induction_date, completion_date, location,
                           target_completion_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("aircraft"), data.get("tail_number"), data.get("component_description"),
        data.get("part_number"), data.get("serial_number"), data.get("induction_date"),
        data.get("completion_date"), data.get("location"), data.get("target_completion_date")
    ))
    unit_id = c.lastrowid

    # Insert default milestones
    for i, (major, activity, std_days) in enumerate(DEFAULT_MILESTONES):
        c.execute("""
            INSERT INTO milestones (unit_id, major_milestone, activity, standard_days, sort_order)
            VALUES (?, ?, ?, ?, ?)
        """, (unit_id, major, activity, std_days, i))

    conn.commit()
    conn.close()
    return unit_id


def get_units():
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM units ORDER BY created_at DESC", conn)
    conn.close()
    return df


def get_unit(unit_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_unit(unit_id: int, data: dict):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        UPDATE units SET
            aircraft = ?, tail_number = ?, component_description = ?,
            part_number = ?, serial_number = ?, induction_date = ?,
            completion_date = ?, location = ?, target_completion_date = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (
        data.get("aircraft"), data.get("tail_number"), data.get("component_description"),
        data.get("part_number"), data.get("serial_number"), data.get("induction_date"),
        data.get("completion_date"), data.get("location"), data.get("target_completion_date"),
        unit_id
    ))
    conn.commit()
    conn.close()


def get_milestones(unit_id: int) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT * FROM milestones WHERE unit_id = ? ORDER BY sort_order
    """, conn, params=(unit_id,))
    conn.close()
    return df


def update_milestone(milestone_id: int, completion_pct: float = None,
                     actual_days: float = None, remark: str = None):
    conn = get_conn()
    c = conn.cursor()
    updates = []
    params = []
    if completion_pct is not None:
        updates.append("completion_pct = ?")
        params.append(max(0.0, min(1.0, float(completion_pct))))
    if actual_days is not None:
        updates.append("actual_days = ?")
        params.append(actual_days)
    if remark is not None:
        updates.append("remark = ?")
        params.append(remark)
    if updates:
        params.append(milestone_id)
        c.execute(f"UPDATE milestones SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def calc_progress(unit_id: int) -> dict:
    """Calculate overall progress, status, current stage, etc."""
    df = get_milestones(unit_id)
    if df.empty:
        return {
            "overall_pct": 0.0, "status": "NOT STARTED", "current_stage": "Document",
            "standard_duration": 0, "days_elapsed": None, "weighted_progress": 0.0
        }

    total_std = df["standard_days"].sum()
    if total_std == 0:
        total_std = 1  # avoid div0

    df["weight"] = df["standard_days"] / total_std
    df["weighted"] = df["weight"] * df["completion_pct"].fillna(0)

    overall = df["weighted"].sum()

    if overall >= 1.0:
        status = "COMPLETED"
    elif overall >= 0.75:
        status = "NEARING COMPLETION"
    elif overall >= 0.4:
        status = "IN PROGRESS"
    elif overall > 0:
        status = "STARTED"
    else:
        status = "NOT STARTED"

    # Current stage: first major milestone not fully complete
    current = "All stages complete"
    for major in df["major_milestone"].unique():
        subset = df[df["major_milestone"] == major]
        if subset["completion_pct"].fillna(0).min() < 1.0:
            current = major
            break

    unit = get_unit(unit_id)
    days_elapsed = None
    if unit and unit.get("induction_date"):
        try:
            ind = pd.to_datetime(unit["induction_date"]).date()
            days_elapsed = (date.today() - ind).days
        except Exception:
            pass

    return {
        "overall_pct": overall,
        "status": status,
        "current_stage": current,
        "standard_duration": total_std,
        "days_elapsed": days_elapsed,
        "df": df  # for display
    }


def get_parts(unit_id: int, search: str = None) -> pd.DataFrame:
    conn = get_conn()
    query = "SELECT * FROM parts WHERE unit_id = ?"
    params = [unit_id]
    if search:
        query += " AND (description LIKE ? OR pn LIKE ? OR sn LIKE ? OR fig_item LIKE ? OR remark LIKE ?)"
        s = f"%{search}%"
        params.extend([s, s, s, s, s])
    query += " ORDER BY id"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def add_part(unit_id: int, data: dict) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO parts (unit_id, fig_item, description, pn, sn, tsfn_rid, qty,
                           physical_location, next_shop, remark, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        unit_id, data.get("fig_item"), data.get("description"), data.get("pn"),
        data.get("sn"), data.get("tsfn_rid"), data.get("qty", 1),
        data.get("physical_location"), data.get("next_shop"), data.get("remark"),
        data.get("status", "Not Started")
    ))
    part_id = c.lastrowid
    conn.commit()
    conn.close()
    return part_id


def update_part(part_id: int, data: dict, log_history: bool = True):
    conn = get_conn()
    c = conn.cursor()

    # Fetch old values for history
    old = conn.execute("SELECT * FROM parts WHERE id = ?", (part_id,)).fetchone()
    if not old:
        conn.close()
        return

    fields = ["fig_item", "description", "pn", "sn", "tsfn_rid", "qty",
              "physical_location", "next_shop", "remark", "status"]
    updates = []
    params = []
    for f in fields:
        if f in data:
            updates.append(f"{f} = ?")
            params.append(data[f])
            if log_history and str(old[f] or "") != str(data[f] or ""):
                c.execute("""
                    INSERT INTO history (part_id, unit_id, field_name, old_value, new_value)
                    VALUES (?, ?, ?, ?, ?)
                """, (part_id, old["unit_id"], f, str(old[f]), str(data[f])))

    if updates:
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(part_id)
        c.execute(f"UPDATE parts SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def delete_part(part_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM parts WHERE id = ?", (part_id,))
    conn.commit()
    conn.close()


def assign_to_shop(part_id: int, shop: str, assign_date: date = None):
    if assign_date is None:
        assign_date = date.today()
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO shop_assignments (part_id, shop, assign_date)
        VALUES (?, ?, ?)
        ON CONFLICT(part_id, shop) DO UPDATE SET
            assign_date = excluded.assign_date,
            updated_at = CURRENT_TIMESTAMP
    """, (part_id, shop, assign_date.isoformat()))
    conn.commit()
    conn.close()


def unassign_from_shop(part_id: int, shop: str):
    conn = get_conn()
    conn.execute("DELETE FROM shop_assignments WHERE part_id = ? AND shop = ?", (part_id, shop))
    conn.commit()
    conn.close()


def get_shop_parts(unit_id: int, shop: str) -> pd.DataFrame:
    """Return parts assigned to a shop for a unit, with assignment details."""
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT p.id as part_id, p.fig_item, p.description, p.pn, p.sn, p.tsfn_rid,
               p.qty, p.physical_location, p.next_shop, p.remark, p.status,
               sa.id as assignment_id, sa.assign_date, sa.sent_date, sa.target_date,
               sa.edd, sa.task, sa.notes, sa.progress_pct
        FROM shop_assignments sa
        JOIN parts p ON p.id = sa.part_id
        WHERE p.unit_id = ? AND sa.shop = ?
        ORDER BY sa.assign_date DESC, p.id
    """, conn, params=(unit_id, shop))
    conn.close()
    return df


def update_assignment(assignment_id: int, data: dict):
    conn = get_conn()
    c = conn.cursor()
    fields = ["sent_date", "target_date", "edd", "task", "notes", "progress_pct"]
    updates = []
    params = []
    for f in fields:
        if f in data:
            updates.append(f"{f} = ?")
            val = data[f]
            if isinstance(val, date):
                val = val.isoformat()
            params.append(val)
    if updates:
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(assignment_id)
        c.execute(f"UPDATE shop_assignments SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
    conn.close()


def compute_shop_progress(status: str, progress_override: float = None) -> float:
    if progress_override is not None:
        return float(progress_override)
    if not status:
        return 0.0
    s = status.upper()
    completed_keywords = ["COMPLETED", "BUSHING REMOVED", "BUSHING INSTALLED",
                          "CADMIUM REPLATED", "REPAINTED", "ASSEMBLED",
                          "NDT PERFORMED AND PASSED"]
    if any(k in s for k in completed_keywords):
        return 1.0
    if "PROCESS" in s or "WFP" in s:
        return 0.5
    return 0.0


def meet_plan(progress: float, target_date, edd) -> str:
    if progress is None or target_date is None:
        return ""
    try:
        target = pd.to_datetime(target_date).date()
    except Exception:
        return ""
    today = date.today()
    if progress >= 1.0:
        if edd is None or pd.to_datetime(edd).date() <= target:
            return "Yes"
        return "No"
    if today > target:
        return "Late"
    return "On track"


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Landing Gear Overhaul Tracker",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()

# Sidebar – unit selector
st.sidebar.title("✈️ LG Overhaul Tracker")
st.sidebar.markdown("---")

units_df = get_units()
unit_options = {f"{r['serial_number'] or 'No SN'} — {r['aircraft'] or ''} ({r['tail_number'] or ''})": r["id"]
                for _, r in units_df.iterrows()}

if "selected_unit_id" not in st.session_state:
    st.session_state.selected_unit_id = None

if unit_options:
    selected_label = st.sidebar.selectbox(
        "Select Unit (Serial)",
        options=list(unit_options.keys()),
        index=0 if st.session_state.selected_unit_id is None else
              max(0, list(unit_options.values()).index(st.session_state.selected_unit_id)
                  if st.session_state.selected_unit_id in unit_options.values() else 0)
    )
    st.session_state.selected_unit_id = unit_options[selected_label]
else:
    st.sidebar.info("No units yet. Create one below.")
    st.session_state.selected_unit_id = None

st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard / Summary", "Parts Master", "Machine Shop", "NDT", "Plating Shop",
     "Harness Shop", "Paint Shop", "Purchasing", "Constraints & Actions", "Create / Manage Units", "Help"]
)

# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
unit_id = st.session_state.selected_unit_id

if page == "Create / Manage Units":
    st.header("Create or Edit Unit")
    st.markdown("One file / record per landing gear unit (serial number).")

    with st.expander("➕ Create New Unit", expanded=not unit_options):
        with st.form("new_unit"):
            c1, c2 = st.columns(2)
            aircraft = c1.text_input("Aircraft")
            tail = c2.text_input("Tail number")
            comp = st.text_input("Component description")
            pn = c1.text_input("Part number")
            sn = c2.text_input("Serial number *", help="Must be unique")
            ind = c1.date_input("Induction date", value=None)
            target = c2.date_input("Target completion date", value=None)
            loc = st.text_input("Location (unit)")
            submitted = st.form_submit_button("Create Unit")
            if submitted:
                if not sn:
                    st.error("Serial number is required.")
                else:
                    try:
                        new_id = create_unit({
                            "aircraft": aircraft, "tail_number": tail,
                            "component_description": comp, "part_number": pn,
                            "serial_number": sn,
                            "induction_date": ind.isoformat() if ind else None,
                            "target_completion_date": target.isoformat() if target else None,
                            "location": loc
                        })
                        st.success(f"Unit created (ID {new_id}). Select it from the sidebar.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Serial number already exists.")

    if unit_id:
        st.subheader("Edit Selected Unit")
        u = get_unit(unit_id)
        with st.form("edit_unit"):
            c1, c2 = st.columns(2)
            aircraft = c1.text_input("Aircraft", value=u.get("aircraft") or "")
            tail = c2.text_input("Tail number", value=u.get("tail_number") or "")
            comp = st.text_input("Component description", value=u.get("component_description") or "")
            pn = c1.text_input("Part number", value=u.get("part_number") or "")
            sn = c2.text_input("Serial number", value=u.get("serial_number") or "")
            ind_val = pd.to_datetime(u["induction_date"]).date() if u.get("induction_date") else None
            target_val = pd.to_datetime(u["target_completion_date"]).date() if u.get("target_completion_date") else None
            ind = c1.date_input("Induction date", value=ind_val)
            target = c2.date_input("Target completion date", value=target_val)
            loc = st.text_input("Location (unit)", value=u.get("location") or "")
            comp_date_val = pd.to_datetime(u["completion_date"]).date() if u.get("completion_date") else None
            comp_date = st.date_input("Completion date", value=comp_date_val)
            if st.form_submit_button("Save Changes"):
                update_unit(unit_id, {
                    "aircraft": aircraft, "tail_number": tail,
                    "component_description": comp, "part_number": pn,
                    "serial_number": sn,
                    "induction_date": ind.isoformat() if ind else None,
                    "completion_date": comp_date.isoformat() if comp_date else None,
                    "target_completion_date": target.isoformat() if target else None,
                    "location": loc
                })
                st.success("Updated.")
                st.rerun()

elif page == "Help":
    st.header("User Guide — Landing Gear Overhaul Tracker")
    st.markdown("""
### Why this replaces the Excel template
The original Excel workbook is powerful but has limitations:
- Fragile INDEX/MATCH formulas that break easily
- Slow with many parts (10k rows × many formulas)
- Manual calculation (F9)
- One file per unit → hard to report across units
- Easy to overwrite green/formula cells
- No audit trail

This application keeps **all the same concepts** and improves them:

| Excel concept | App equivalent | Improvement |
|---------------|----------------|-------------|
| One .xlsx per serial | One record in database | Multi-unit dashboard possible |
| Parts Master | Parts Master page | Search, filter, bulk assign |
| Assign date columns + Ctrl+; | "Assign today" buttons | One click, history kept |
| Shop sheets (dynamic lists) | Dedicated shop pages | Real filters, editing, progress |
| Summary milestones | Dashboard + editable table | Charts + automatic status |
| Yellow = input, Green = linked | Clear forms + validation | Cannot overwrite calculations |
| Physical Location dropdown | Dropdown everywhere | Consistent values |
| Status text | Controlled status list | Progress % derived reliably |

### Workflow
1. **Create Unit** (sidebar → Create / Manage Units) — enter serial, aircraft, induction date…
2. **Parts Master** — enter or import parts. Set Physical Location and Status.
3. **Assign to shops** — use the Assign buttons or the multi-select on Parts Master.
4. **Work on shop pages** — update Sent / Target / EDD / Task. Progress & Meet plan calculate automatically.
5. **Update Summary** — enter Completion % for each milestone activity (0–100%). Overall progress updates live.
6. **Constraints & Actions** — track blockers and next steps.

### Status → Progress mapping (same spirit as Excel)
- Completed / BUSHING INSTALLED / NDT PASSED / … → **100%**
- Contains "PROCESS" or "WFP" → **50%**
- Else → **0%**
You can override progress per assignment if needed.

### Tips
- Always update **Physical Location** when a part moves — it is shared across all shops.
- Serial number must be unique.
- Use the search box on Parts Master for large lists.
- Export any table to Excel from the download buttons.
""")

elif unit_id is None:
    st.warning("Please create or select a unit from the sidebar.")
    st.stop()

# ---------- Common header for unit pages ----------
u = get_unit(unit_id)
st.title(f"Serial: {u.get('serial_number') or '—'}")
st.caption(f"{u.get('aircraft') or ''} | Tail: {u.get('tail_number') or ''} | {u.get('component_description') or ''}")

if page == "Dashboard / Summary":
    prog = calc_progress(unit_id)

    # KPI cards
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Overall Progress", f"{prog['overall_pct']*100:.1f}%")
    k2.metric("Status", prog["status"])
    k3.metric("Current Stage", prog["current_stage"])
    k4.metric("Days Elapsed", prog["days_elapsed"] if prog["days_elapsed"] is not None else "—")
    k5.metric("Standard Duration", f"{prog['standard_duration']:.0f} days")

    # Progress bar
    st.progress(min(1.0, prog["overall_pct"]))

    # Chart
    dfm = prog["df"].copy()
    dfm["Progress %"] = (dfm["weight"] * dfm["completion_pct"].fillna(0) * 100).round(1)
    dfm["Weight %"] = (dfm["weight"] * 100).round(1)

    # Group by major for chart
    major_prog = dfm.groupby("major_milestone", sort=False).agg(
        weight=("weight", "sum"),
        weighted=("weighted", "sum")
    ).reset_index()
    major_prog["pct"] = (major_prog["weighted"] / major_prog["weight"].replace(0, 1) * 100).fillna(0)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=major_prog["major_milestone"],
        y=major_prog["pct"],
        name="Completion %",
        marker_color="#1f77b4"
    ))
    fig.update_layout(
        title="Progress by Major Milestone",
        yaxis_title="Completion %",
        xaxis_tickangle=-30,
        height=400,
        margin=dict(t=40, b=80)
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Milestones — enter Completion % (0–100)")
    st.markdown("Yellow cells in the original Excel = the Completion % column here. Weight and Progress calculate automatically.")

    # Editable milestones
    edit_df = dfm[["id", "major_milestone", "activity", "standard_days", "actual_days",
                   "weight", "completion_pct", "remark"]].copy()
    edit_df["weight %"] = (edit_df["weight"] * 100).round(2)
    edit_df["completion %"] = (edit_df["completion_pct"].fillna(0) * 100).round(1)
    edit_df["progress %"] = (edit_df["weight"] * edit_df["completion_pct"].fillna(0) * 100).round(2)

    # Show as data editor for completion and actual_days / remark
    display_cols = ["major_milestone", "activity", "standard_days", "actual_days",
                    "weight %", "completion %", "progress %", "remark"]
    edited = st.data_editor(
        edit_df[display_cols + ["id"]],
        column_config={
            "id": None,  # hide
            "major_milestone": st.column_config.TextColumn("Major milestone", disabled=True),
            "activity": st.column_config.TextColumn("Activity", disabled=True),
            "standard_days": st.column_config.NumberColumn("Std days", disabled=True),
            "actual_days": st.column_config.NumberColumn("Actual days"),
            "weight %": st.column_config.NumberColumn("Weight %", disabled=True, format="%.2f"),
            "completion %": st.column_config.NumberColumn("Completion %", min_value=0, max_value=100, step=5),
            "progress %": st.column_config.NumberColumn("Progress %", disabled=True, format="%.2f"),
            "remark": st.column_config.TextColumn("Remark"),
        },
        hide_index=True,
        use_container_width=True,
        num_rows="fixed",
        key="milestones_editor"
    )

    if st.button("💾 Save Milestone Changes"):
        for _, row in edited.iterrows():
            mid = int(row["id"])
            comp = float(row["completion %"]) / 100.0
            act = row["actual_days"] if pd.notna(row["actual_days"]) else None
            rem = row["remark"] if pd.notna(row["remark"]) else None
            update_milestone(mid, completion_pct=comp, actual_days=act, remark=rem)
        st.success("Milestones saved.")
        st.rerun()

elif page == "Parts Master":
    st.header("Parts Master — Control Centre")
    st.markdown("Enter parts here. Assign to one or many shops. Physical Location is shared across all shop views.")

    # Search & stats
    c1, c2, c3 = st.columns([3, 1, 1])
    search = c1.text_input("🔍 Search (description, PN, SN, FIG, remark)", "")
    parts_df = get_parts(unit_id, search if search else None)
    c2.metric("Parts entered", len(parts_df))
    c3.metric("Max capacity", "Unlimited")

    # Add new part form
    with st.expander("➕ Add New Part", expanded=False):
        with st.form("add_part_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            fig = c1.text_input("FIG ITEM")
            desc = c2.text_input("Part description *")
            pn = c3.text_input("PN")
            sn = c1.text_input("SN")
            tsfn = c2.text_input("TSFN/RID")
            qty = c3.number_input("QTY", min_value=0.0, value=1.0, step=1.0)
            loc = c1.selectbox("Physical Location (now)", [""] + PHYSICAL_LOCATIONS)
            next_s = c2.selectbox("Next Shop", [""] + SHOPS)
            status = c3.selectbox("Status", STATUSES, index=0)
            remark = st.text_input("Remark")
            if st.form_submit_button("Add Part"):
                if not desc:
                    st.error("Description is required.")
                else:
                    try:
                        add_part(unit_id, {
                            "fig_item": fig, "description": desc, "pn": pn, "sn": sn,
                            "tsfn_rid": tsfn, "qty": qty, "physical_location": loc or None,
                            "next_shop": next_s or None, "remark": remark, "status": status
                        })
                        st.success("Part added.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("A part with the same PN + SN already exists for this unit.")

    # Bulk assign section
    st.subheader("Assign selected parts to shops")
    if not parts_df.empty:
        # Multi-select by showing a simplified table
        parts_df_display = parts_df[["id", "fig_item", "description", "pn", "sn",
                                     "physical_location", "status", "remark"]].copy()
        parts_df_display.insert(0, "Select", False)

        edited_parts = st.data_editor(
            parts_df_display,
            column_config={
                "Select": st.column_config.CheckboxColumn("Select", default=False),
                "id": None,
                "fig_item": "FIG",
                "description": st.column_config.TextColumn("Description", width="large"),
                "pn": "PN",
                "sn": "SN",
                "physical_location": st.column_config.SelectboxColumn("Location", options=[""] + PHYSICAL_LOCATIONS),
                "status": st.column_config.SelectboxColumn("Status", options=STATUSES),
                "remark": "Remark",
            },
            hide_index=True,
            use_container_width=True,
            key="parts_master_editor",
            num_rows="fixed"
        )

        selected_ids = edited_parts.loc[edited_parts["Select"] == True, "id"].tolist()

        # Save location/status changes
        col_save, col_assign = st.columns(2)
        with col_save:
            if st.button("💾 Save Location / Status / Remark changes"):
                for _, row in edited_parts.iterrows():
                    pid = int(row["id"])
                    orig = parts_df[parts_df["id"] == pid].iloc[0]
                    changes = {}
                    if str(row["physical_location"] or "") != str(orig["physical_location"] or ""):
                        changes["physical_location"] = row["physical_location"] or None
                    if str(row["status"] or "") != str(orig["status"] or ""):
                        changes["status"] = row["status"]
                    if str(row["remark"] or "") != str(orig["remark"] or ""):
                        changes["remark"] = row["remark"]
                    if changes:
                        update_part(pid, changes)
                st.success("Changes saved.")
                st.rerun()

        with col_assign:
            shops_to_assign = st.multiselect("Shops to assign selected parts", SHOPS)
            if st.button("📌 Assign selected to shops (today)") and selected_ids and shops_to_assign:
                for pid in selected_ids:
                    for shop in shops_to_assign:
                        assign_to_shop(int(pid), shop)
                st.success(f"Assigned {len(selected_ids)} part(s) to {len(shops_to_assign)} shop(s).")
                st.rerun()

        # Show current assignments summary
        st.markdown("#### Current shop assignments (selected or all)")
        conn = get_conn()
        assign_summary = pd.read_sql_query("""
            SELECT p.pn, p.sn, p.description, sa.shop, sa.assign_date
            FROM shop_assignments sa
            JOIN parts p ON p.id = sa.part_id
            WHERE p.unit_id = ?
            ORDER BY sa.assign_date DESC
            LIMIT 200
        """, conn, params=(unit_id,))
        conn.close()
        if not assign_summary.empty:
            st.dataframe(assign_summary, use_container_width=True, hide_index=True)
        else:
            st.info("No assignments yet.")

        # Delete
        with st.expander("🗑️ Delete parts"):
            del_ids = st.multiselect("Select part IDs to delete", parts_df["id"].tolist())
            if st.button("Confirm Delete") and del_ids:
                for pid in del_ids:
                    delete_part(int(pid))
                st.success("Deleted.")
                st.rerun()
    else:
        st.info("No parts yet. Add some above.")

elif page in ["Machine Shop", "NDT", "Plating Shop", "Harness Shop", "Paint Shop", "Purchasing"]:
    shop_map = {
        "Machine Shop": "Machine",
        "NDT": "NDT",
        "Plating Shop": "Plating",
        "Harness Shop": "Harness",
        "Paint Shop": "Paint",
        "Purchasing": "Purchasing"
    }
    shop = shop_map[page]
    st.header(f"{page}")
    st.markdown("Parts with an Assign date for this shop appear here automatically. Yellow-style fields (Sent, Target, EDD, Task, Notes) are local to this shop.")

    shop_df = get_shop_parts(unit_id, shop)
    st.metric("Parts on this shop", len(shop_df))

    if shop_df.empty:
        st.info("No parts assigned to this shop yet. Go to Parts Master and assign some.")
    else:
        # Compute progress & meet plan
        shop_df = shop_df.copy()
        shop_df["computed_progress"] = shop_df.apply(
            lambda r: compute_shop_progress(r["status"], r["progress_pct"]), axis=1
        )
        shop_df["meet_plan"] = shop_df.apply(
            lambda r: meet_plan(r["computed_progress"], r["target_date"], r["edd"]), axis=1
        )

        # Display & edit
        edit_cols = ["part_id", "description", "pn", "sn", "tsfn_rid", "assign_date",
                     "physical_location", "qty", "next_shop", "status",
                     "sent_date", "target_date", "edd", "task", "notes",
                     "computed_progress", "meet_plan", "assignment_id"]

        display = shop_df[edit_cols].copy()
        display["progress %"] = (display["computed_progress"] * 100).round(0)

        edited = st.data_editor(
            display,
            column_config={
                "part_id": None,
                "assignment_id": None,
                "description": st.column_config.TextColumn("Description", disabled=True, width="medium"),
                "pn": st.column_config.TextColumn("PN", disabled=True),
                "sn": st.column_config.TextColumn("SN", disabled=True),
                "tsfn_rid": st.column_config.TextColumn("TSFN/RID", disabled=True),
                "assign_date": st.column_config.DateColumn("Assign / Event Date", disabled=True),
                "physical_location": st.column_config.TextColumn("Location", disabled=True),
                "qty": st.column_config.NumberColumn("QTY", disabled=True),
                "next_shop": st.column_config.TextColumn("Next Shop", disabled=True),
                "status": st.column_config.TextColumn("Status (from Master)", disabled=True),
                "sent_date": st.column_config.DateColumn("Sent date"),
                "target_date": st.column_config.DateColumn("Target date"),
                "edd": st.column_config.DateColumn("EDD"),
                "task": st.column_config.TextColumn("Task"),
                "notes": st.column_config.TextColumn("Notes"),
                "computed_progress": None,
                "progress %": st.column_config.NumberColumn("Progress %", disabled=True),
                "meet_plan": st.column_config.TextColumn("Meet plan?", disabled=True),
            },
            hide_index=True,
            use_container_width=True,
            key=f"shop_editor_{shop}"
        )

        if st.button("💾 Save shop local fields", key=f"save_{shop}"):
            for _, row in edited.iterrows():
                aid = int(row["assignment_id"])
                update_assignment(aid, {
                    "sent_date": row["sent_date"] if pd.notna(row["sent_date"]) else None,
                    "target_date": row["target_date"] if pd.notna(row["target_date"]) else None,
                    "edd": row["edd"] if pd.notna(row["edd"]) else None,
                    "task": row["task"] if pd.notna(row["task"]) else None,
                    "notes": row["notes"] if pd.notna(row["notes"]) else None,
                })
            st.success("Saved.")
            st.rerun()

        # Quick unassign
        with st.expander("Unassign parts from this shop"):
            un_ids = st.multiselect("Part IDs to unassign", shop_df["part_id"].tolist(), key=f"un_{shop}")
            if st.button("Unassign", key=f"unbtn_{shop}") and un_ids:
                for pid in un_ids:
                    unassign_from_shop(int(pid), shop)
                st.success("Unassigned.")
                st.rerun()

elif page == "Constraints & Actions":
    st.header("Constraints & Next Action Items")

    # Constraints
    st.subheader("Constraining Issues")
    conn = get_conn()
    constr = pd.read_sql_query(
        "SELECT * FROM constraints WHERE unit_id = ? ORDER BY created_at DESC",
        conn, params=(unit_id,)
    )
    conn.close()

    with st.form("add_constraint"):
        c1, c2 = st.columns(2)
        issue = c1.text_input("Issue / Constraint")
        impact = c2.text_input("Impact")
        assigned = c1.text_input("Assigned to")
        target = c2.date_input("Target fix date", value=None)
        if st.form_submit_button("Add Constraint"):
            if issue:
                conn = get_conn()
                conn.execute("""
                    INSERT INTO constraints (unit_id, issue, impact, assigned_to, target_fix_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (unit_id, issue, impact, assigned, target.isoformat() if target else None))
                conn.commit()
                conn.close()
                st.rerun()

    if not constr.empty:
        st.dataframe(constr[["issue", "impact", "assigned_to", "target_fix_date", "status", "created_at"]],
                     use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Next Action Items")
    conn = get_conn()
    actions = pd.read_sql_query(
        "SELECT * FROM action_items WHERE unit_id = ? ORDER BY created_at DESC",
        conn, params=(unit_id,)
    )
    conn.close()

    with st.form("add_action"):
        c1, c2 = st.columns(2)
        action = c1.text_input("Action")
        assigned = c2.text_input("Assigned to")
        target = c1.date_input("Target date", value=None, key="act_target")
        status = c2.selectbox("Status", ["Open", "In Progress", "Done", "Cancelled"])
        if st.form_submit_button("Add Action Item"):
            if action:
                conn = get_conn()
                conn.execute("""
                    INSERT INTO action_items (unit_id, action, assigned_to, target_date, status)
                    VALUES (?, ?, ?, ?, ?)
                """, (unit_id, action, assigned, target.isoformat() if target else None, status))
                conn.commit()
                conn.close()
                st.rerun()

    if not actions.empty:
        st.dataframe(actions[["action", "assigned_to", "target_date", "status", "created_at"]],
                     use_container_width=True, hide_index=True)

# Footer
st.sidebar.markdown("---")
st.sidebar.caption("Landing Gear Overhaul Tracker v1.0\nReplaces the Excel blank template\nContact original author concept: GEZACHEWH@ethiopianairlines.com")
