# Landing Gear Overhaul Progress & Parts Control System

Modern Python/Streamlit replacement for the Excel-based "Landing Gear Overhaul — Progress & Parts Control Workbook".

## What it does (same as the Excel)

- **One unit (serial number) at a time** – header data: Aircraft, Tail, Component, PN, SN, Induction / Target / Completion dates, Location.
- **Summary / Dashboard**
  - Overall Progress % (weighted by standard days)
  - Status (NOT STARTED → STARTED → IN PROGRESS → NEARING COMPLETION → COMPLETED)
  - Current stage (first incomplete major milestone)
  - Days elapsed & standard duration
  - Editable milestone table with Completion %, Actual days, Remark
  - Automatic weight % and progress contribution
- **Parts Master**
  - Up to unlimited parts (Excel was capped at 10 000)
  - Fields: FIG ITEM, Description, PN, SN, TSFN/RID, QTY, Physical Location, Next Shop, Remark, Status
  - Assign any part to one or many shops with a single click (“Assign today”)
- **Shop sheets** (Machine, NDT, Plating, Harness, Paint, Purchasing)
  - Automatically lists every part that has an assignment date for that shop
  - Green-style linked fields (description, PN, SN, location, status…) come from Parts Master
  - Local yellow-style fields: Sent date, Target date, EDD, Task, Notes
  - Progress % derived from Status (Completed-like → 100 %, PROCESS/WFP → 50 %, else 0 %)
  - Meet plan? = Yes / No / Late / On track
- **Constraints & Next Action Items** tables
- Controlled dropdowns for Physical Location and Status (same lists as the Excel)

## Improvements over the Excel template

| Area | Excel limitation | This application |
|------|------------------|------------------|
| Data integrity | Easy to type over formulas / green cells | Forms + validated dropdowns; calculations never overwritten |
| Performance | Heavy INDEX/MATCH on 10 k rows, needs F9 | Instant queries, real-time updates |
| Multi-unit | One .xlsx file per serial | Single database, switch units in sidebar |
| Search / filter | Limited | Full-text search on Parts Master |
| Audit | None | History table for location / status changes |
| Visualisation | None | Progress bar + bar chart by major milestone |
| Collaboration | File sharing / version conflicts | Central SQLite (can later move to PostgreSQL) |
| Capacity | 10 000 parts / 1 500 per shop | Unlimited |
| Export | Manual | Download any table as Excel |
| Mobile / web | Desktop Excel only | Runs in browser (can be deployed) |

## Quick start

```bash
cd lg_overhaul_app
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser.  
Create a unit (sidebar → Create / Manage Units), then add parts and assign them to shops.

## Database

All data is stored in `lg_overhaul.db` (SQLite) next to the app.  
Back it up by copying the file.  
One database can hold many landing-gear units.

## Mapping from Excel colours / concepts

- **Yellow input cells** → editable fields in forms and data editors
- **Green linked cells** → read-only columns pulled from Parts Master
- **Grey/black formulas** → calculated on the fly (Overall %, Status, Current stage, Progress %, Meet plan)
- **Assign date + Ctrl+;** → “Assign selected to shops (today)” button
- **Physical Location** is the single source of truth and appears on every shop view

## Extending further (ideas)

- Import parts list from CSV / Excel
- PDF work-order / status report generation
- User login + role-based access (shop-only views)
- E-mail alerts when a part is Late
- Move SQLite → PostgreSQL for multi-user concurrent access
- REST API for integration with ERP / MRO systems

---

Original Excel concept contact: GEZACHEWH@ethiopianairlines.com  
This software re-implements the same business process with modern tooling.
