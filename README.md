# Landing Gear Overhaul Progress & Parts Control System

Modern replacement for the Excel-based "Landing Gear Overhaul — Progress & Parts Control Workbook".

Two versions are included:

1. **HTML Website** (`web/`) – pure browser app, works offline, ready for GitHub Pages  
2. **Python / Streamlit app** (`app.py`) – richer desktop-style interface with SQLite

---

## 🌐 HTML Website (recommended for quick use)

A complete website version lives in the [`web/`](web/) folder.

### Try it now
1. Open the folder: [web/index.html](web/index.html)
2. Or enable **GitHub Pages**:
   - Go to repository **Settings → Pages**
   - Source: Deploy from branch `main`
   - Folder: `/web` (or `/docs` if you move it)
   - After a minute the site will be live at:
     `https://gizachewl.github.io/landing-gear-overhaul-tracker/`

### Run locally
```bash
cd web
# just open index.html in a browser
# or serve it:
python -m http.server 8080
# then visit http://localhost:8080
```

### Features of the website
- Dashboard with live progress % and chart
- Parts Master (search, add, bulk assign to shops)
- All 6 shop views (Machine, NDT, Plating, Harness, Paint, Purchasing)
- Constraints & Action items
- Data stored in browser localStorage
- **Export / Import JSON** for backup and transfer
- Works completely offline – no server required

---

## 🐍 Python / Streamlit version

```bash
pip install -r requirements.txt
streamlit run app.py
```

Uses SQLite (`lg_overhaul.db`). Good for heavier multi-unit use and future multi-user deployment.

---

## What both versions do (same as the original Excel)

- **One unit (serial number) at a time** – Aircraft, Tail, Component, PN, SN, dates, Location
- **Summary / Dashboard**
  - Weighted Overall Progress %
  - Status (NOT STARTED → STARTED → IN PROGRESS → NEARING COMPLETION → COMPLETED)
  - Current stage + Days elapsed
  - Editable milestones with Completion %
- **Parts Master** – unlimited parts, assign to any/all shops with one click
- **Shop sheets** – automatic list of assigned parts + local Sent/Target/EDD/Task fields
- Progress % and Meet plan? calculated from Status and dates
- Constraints & Next Action Items

## Improvements over Excel

| Area | Excel | This system |
|------|-------|-------------|
| Integrity | Easy to overwrite formulas | Validated forms, calculations never overwritten |
| Performance | Heavy INDEX/MATCH + F9 | Instant |
| Multi-unit | One file per serial | Switch units easily |
| Search | Limited | Full search |
| Visuals | None | Progress chart |
| Access | Desktop Excel only | Browser (any device) |
| Backup | Manual file copy | Export JSON |

---

Original Excel concept contact: GEZACHEWH@ethiopianairlines.com  
This software re-implements the same business process with modern tooling.
