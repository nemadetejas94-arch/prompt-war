# SnapFix — Snap, Drop, Resolved

A single-file HTML/CSS/JavaScript web app for reporting and resolving campus and industrial facility issues.

## Features

- **Ecosystem Slots**: Switch between Campus (`Hostels & Dorms`, `Classrooms & Labs`) and Industry (`Shop Floor & Machinery`, `Sensors & IoT Grid`).
- **Snap & Report**: Drag-and-drop or capture an issue photo (or use a built-in sample illustration), add a location code and one-line note (with optional browser Web Speech API voice input), and dispatch a report.
- **Auto-Tagging**: Matches note/location keywords to suggest a category and priority (`Low`, `Medium`, `High`), with one-tap chip overrides and suggested location pins.
- **Role Views**:
  - **Student / Worker View**: Submit issues and track status (`OPEN`, `IN PROGRESS`, `RESOLVED`).
  - **Department Head View**: Start work on open issues, attach an after-fix photo, record resolution notes, and mark issues resolved.
- **Local Persistence**: Stores reports in browser `localStorage` (`snapfix.v1`) with a **Reset Demo Data** action.

## Usage

Open `index.html` directly in a web browser, or serve the directory with any static HTTP server:

```bash
python -m http.server 8000
```
