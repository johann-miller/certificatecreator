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
ACTION_ADD_FIELD = "Add CSV Field"
ACTION_ADD_STATIC_FIELD = "Add Fixed Text"
ACTION_REMOVE_FIELD = "Remove Selected Field"
ACTION_ADD_LINE = "Add Line"
ACTION_REMOVE_LINE = "Remove Selected Line"
MENU_ORIENTATION = "Orientation"
ACTION_ORIENTATION_PORTRAIT = "Portrait"
ACTION_ORIENTATION_LANDSCAPE = "Landscape"

# Export
ACTION_EXPORT_PDF = "Export PDF..."
EXPORT_MODE_SINGLE = "Single PDF (all records)"
EXPORT_MODE_PER_RECORD = "One PDF per record"

# Field editor
LABEL_FIELD_KIND = "Source"
FIELD_KIND_CSV = "CSV column"
FIELD_KIND_STATIC = "Fixed text"
LABEL_FIELD_NAME = "CSV column"
LABEL_STATIC_NAME = "Label"
LABEL_STATIC_TEXT = "Text"
LABEL_FONT_FAMILY = "Font"
LABEL_FONT_SIZE = "Size (pt)"
LABEL_FONT_WEIGHT = "Weight"
LABEL_FONT_STYLE = "Style"
LABEL_COLOR = "Color"
LABEL_ALIGNMENT = "Alignment"
ACTION_CENTER_H_ON_PAGE = "Center horizontally on page"
ACTION_DELETE = "Delete"
ACTION_ADD_IMAGE = "Add Image..."
ACTION_REMOVE_IMAGE = "Remove Selected Image"
PANEL_IMAGES = "Images"
LABEL_IMAGE_PATH = "File"
LABEL_IMAGE_X = "X"
LABEL_IMAGE_Y = "Y"
LABEL_IMAGE_WIDTH = "Width"
LABEL_IMAGE_HEIGHT = "Height"
LABEL_IMAGE_ROTATION = "Rotation"
LABEL_IMAGE_LOCK_ASPECT = "Lock aspect ratio"
ACTION_BROWSE = "Browse..."

# Line editor
PANEL_LINES = "Lines"
LABEL_LINE_THICKNESS = "Thickness (pt)"
LABEL_LINE_COLOR = "Color"
LABEL_LINE_X1 = "X1"
LABEL_LINE_Y1 = "Y1"
LABEL_LINE_X2 = "X2"
LABEL_LINE_Y2 = "Y2"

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
