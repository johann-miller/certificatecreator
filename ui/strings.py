"""All user-facing strings. Edit here for copy changes / localization."""
from __future__ import annotations


APP_TITLE = "VDP Tool"

# Menus
MENU_FILE = "&File"
MENU_LAYOUT = "&Layout"
MENU_EXPORT = "&Export"

# File actions
ACTION_NEW_LAYOUT = "New Layout"
ACTION_OPEN_LAYOUT = "Open Layout..."
ACTION_SAVE_LAYOUT = "Save Layout..."
ACTION_LOAD_REFERENCE = "Load Reference Image..."
ACTION_LOAD_CSV = "Load CSV..."
ACTION_QUIT = "Quit"

# Layout actions
ACTION_PAGE_SIZE = "Page Size..."
ACTION_ADD_FIELD = "Add Field"
ACTION_REMOVE_FIELD = "Remove Selected Field"
MENU_ORIENTATION = "Orientation"
ACTION_ORIENTATION_PORTRAIT = "Portrait"
ACTION_ORIENTATION_LANDSCAPE = "Landscape"

# Export
ACTION_EXPORT_PDF = "Export PDF..."
EXPORT_MODE_SINGLE = "Single PDF (all records)"
EXPORT_MODE_PER_RECORD = "One PDF per record"

# Field editor
LABEL_FIELD_NAME = "Name (CSV column)"
LABEL_FONT_FAMILY = "Font"
LABEL_FONT_SIZE = "Size (pt)"
LABEL_FONT_WEIGHT = "Weight"
LABEL_FONT_STYLE = "Style"
LABEL_COLOR = "Color"
LABEL_ALIGNMENT = "Alignment"

# Reference image panel
PANEL_REFERENCE_IMAGE = "Reference Image"
LABEL_X = "X"
LABEL_Y = "Y"
LABEL_ROTATION = "Rotation"
LABEL_LOCK_ASPECT = "Lock aspect ratio"
ACTION_FIT_PAGE = "Fit to Page"
ACTION_RESET_TRANSFORM = "Reset"

# Page size dialog
PAGE_SIZE_TITLE = "Page Size"
PAGE_SIZE_A4 = "A4 (210 x 297 mm)"
PAGE_SIZE_LETTER = "US Letter (8.5 x 11 in)"
PAGE_SIZE_CUSTOM = "Custom"
LABEL_WIDTH = "Width"
LABEL_HEIGHT = "Height"
LABEL_UNIT = "Unit"

# Status / errors
STATUS_READY = "Ready"
STATUS_EXPORTING = "Exporting {current} / {total}..."
STATUS_EXPORT_DONE = "Export complete: {count} file(s) written"
ERROR_IMAGE_LOAD = "Could not load reference image: {error}"
ERROR_CSV_LOAD = "Could not load CSV: {error}"
ERROR_EXPORT = "Export failed: {error}"
