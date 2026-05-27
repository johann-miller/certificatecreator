# Variable Data Print Tool

A local Python desktop application for designing print layouts with a reference photo underlay, then batch-exporting PDFs with variable field data (names, etc.) from a CSV.

## Tech Stack

- Python 3.11+
- PyQt6 (GUI, canvas, drag-and-drop field placement)
- WeasyPrint (PDF generation, HTML/CSS template-based)
- Pillow (image handling)

## Project Structure

```
vdp-tool/
├── main.py               # Entry point
├── ui/                   # PyQt6 windows and widgets
├── core/                 # PDF generation, CSV parsing, layout logic
├── assets/               # Icons, default fonts
├── data/                 # User CSV files (gitignored)
├── output/               # Generated PDFs (gitignored)
└── requirements.txt
```

## Common Commands

- `pip install -r requirements.txt` — install dependencies
- `python main.py` — run the app
- `python -m pytest` — run tests

## Code Style

- Follow PEP 8
- Type hints on all function signatures
- Keep UI code in `ui/`, business logic in `core/` — no mixing
- Prefer composition over inheritance for Qt widgets

## Key Behaviors

- Reference photo renders on a locked background layer (non-exportable)
- Field positions stored as relative percentages of canvas size, not absolute pixels
- CSV column headers map directly to field names in the layout
- PDF export loops one record per page or one file per record (user setting)

## Do Not

- Do not use global state for layout data — pass through a central `LayoutModel`
- Do not hardcode font paths — resolve from a user-configurable font directory
- Do not block the UI thread during PDF export — use `QThread`

## Conventions

- Field config stored as JSON (position, font, size, weight, color)
- All user-facing strings go through a single `strings.py` for easy editing
- Ask before adding new dependencies