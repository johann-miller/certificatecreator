"""Main application window. Wires canvas, panels, and menu actions to LayoutModel."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStyle,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from core.csv_loader import load_csv
from core.field import FieldKind, TextField
from core.image_element import ImageElement
from core.layout_io import load_into, save as save_layout
from core.layout_model import LayoutModel
from core.line import LineElement
from core.pdf_exporter import PDFExportWorker

from . import strings
from .canvas_widget import CanvasWidget
from .export_dialog import ExportDialog
from .field_editor import FieldEditor
from .image_editor import ImageEditor, IMAGE_FILTER
from .line_editor import LineEditor
from .page_size_dialog import PageSizeDialog
from .reference_image_panel import ReferenceImagePanel


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(strings.APP_TITLE)
        self.resize(1280, 800)

        self._model = LayoutModel()
        self._export_worker: PDFExportWorker | None = None

        self._canvas = CanvasWidget(self._model)
        self.setCentralWidget(self._canvas)

        self._field_list = QListWidget()
        self._field_editor = FieldEditor()
        self._line_list = QListWidget()
        self._line_editor = LineEditor()
        self._image_list = QListWidget()
        self._image_editor = ImageEditor()
        self._reference_panel = ReferenceImagePanel(self._model)
        self._build_side_panels()

        self._build_menus()
        self._build_toolbar()
        self.statusBar().showMessage(strings.STATUS_READY)

        self._model.fieldsChanged.connect(self._refresh_field_list)
        self._field_list.currentRowChanged.connect(self._on_field_selected)
        self._field_editor.fieldChanged.connect(self._on_field_edited)
        self._canvas.fieldMoved.connect(self._on_field_moved)

        self._model.linesChanged.connect(self._refresh_line_list)
        self._model.pageSizeChanged.connect(self._refresh_selected_line_editor)
        self._model.pageSizeChanged.connect(self._refresh_selected_image_editor)
        self._line_list.currentRowChanged.connect(self._on_line_selected)
        self._line_editor.lineChanged.connect(self._on_line_edited)
        self._canvas.lineMoved.connect(self._on_line_moved)

        self._model.imagesChanged.connect(self._refresh_image_list)
        self._image_list.currentRowChanged.connect(self._on_image_selected)
        self._image_editor.imageChanged.connect(self._on_image_edited)
        self._canvas.imageMoved.connect(self._on_image_moved)

        self._model.csvPathChanged.connect(self._on_csv_changed)

    def _build_side_panels(self) -> None:
        fields_container = QWidget()
        fields_layout = QVBoxLayout(fields_container)
        fields_layout.addWidget(self._field_list, 1)
        field_btn_row = QHBoxLayout()
        field_delete = QPushButton(strings.ACTION_DELETE)
        field_delete.clicked.connect(self._remove_field)
        field_btn_row.addStretch(1)
        field_btn_row.addWidget(field_delete)
        fields_layout.addLayout(field_btn_row)
        fields_layout.addWidget(self._field_editor, 2)
        fields_dock = QDockWidget("Fields", self)
        fields_dock.setWidget(fields_container)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, fields_dock)

        lines_container = QWidget()
        lines_layout = QVBoxLayout(lines_container)
        lines_layout.addWidget(self._line_list, 1)
        line_btn_row = QHBoxLayout()
        line_delete = QPushButton(strings.ACTION_DELETE)
        line_delete.clicked.connect(self._remove_line)
        line_btn_row.addStretch(1)
        line_btn_row.addWidget(line_delete)
        lines_layout.addLayout(line_btn_row)
        lines_layout.addWidget(self._line_editor, 2)
        lines_dock = QDockWidget(strings.PANEL_LINES, self)
        lines_dock.setWidget(lines_container)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, lines_dock)

        images_container = QWidget()
        images_layout = QVBoxLayout(images_container)
        images_layout.addWidget(self._image_list, 1)
        image_btn_row = QHBoxLayout()
        image_delete = QPushButton(strings.ACTION_DELETE)
        image_delete.clicked.connect(self._remove_image)
        image_btn_row.addStretch(1)
        image_btn_row.addWidget(image_delete)
        images_layout.addLayout(image_btn_row)
        images_layout.addWidget(self._image_editor, 2)
        images_dock = QDockWidget(strings.PANEL_IMAGES, self)
        images_dock.setWidget(images_container)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, images_dock)

        ref_dock = QDockWidget(strings.PANEL_REFERENCE_IMAGE, self)
        ref_dock.setWidget(self._reference_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, ref_dock)

        # Delete-key shortcuts scoped to each list.
        for widget, slot in (
            (self._field_list, self._remove_field),
            (self._line_list, self._remove_line),
            (self._image_list, self._remove_image),
        ):
            sc = QShortcut(QKeySequence(Qt.Key.Key_Delete), widget)
            sc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            sc.activated.connect(slot)

    def _build_menus(self) -> None:
        menubar = self.menuBar()
        file_menu = menubar.addMenu(strings.MENU_FILE)
        layout_menu = menubar.addMenu(strings.MENU_LAYOUT)
        export_menu = menubar.addMenu(strings.MENU_EXPORT)

        self._add_action(file_menu, strings.ACTION_NEW_LAYOUT, self._new_layout)
        self._add_action(file_menu, strings.ACTION_OPEN_LAYOUT, self._open_layout)
        self._add_action(file_menu, strings.ACTION_SAVE_LAYOUT, self._save_layout)
        file_menu.addSeparator()
        self._add_action(file_menu, strings.ACTION_LOAD_REFERENCE, self._load_reference)
        self._add_action(file_menu, strings.ACTION_LOAD_CSV, self._load_csv)
        file_menu.addSeparator()
        self._add_action(file_menu, strings.ACTION_QUIT, self.close)

        self._add_action(layout_menu, strings.ACTION_PAGE_SIZE, self._edit_page_size)
        self._build_orientation_menu(layout_menu)
        layout_menu.addSeparator()
        self._add_action(layout_menu, strings.ACTION_ADD_FIELD, self._add_csv_field)
        self._add_action(layout_menu, strings.ACTION_ADD_STATIC_FIELD, self._add_static_field)
        self._add_action(layout_menu, strings.ACTION_REMOVE_FIELD, self._remove_field)
        layout_menu.addSeparator()
        self._add_action(layout_menu, strings.ACTION_ADD_LINE, self._add_line)
        self._add_action(layout_menu, strings.ACTION_REMOVE_LINE, self._remove_line)
        layout_menu.addSeparator()
        self._add_action(layout_menu, strings.ACTION_ADD_IMAGE, self._add_image)
        self._add_action(layout_menu, strings.ACTION_REMOVE_IMAGE, self._remove_image)

        self._add_action(export_menu, strings.ACTION_EXPORT_PDF, self._export_pdf)

    def _add_action(self, menu, text: str, slot) -> QAction:
        action = QAction(text, self)
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def _build_orientation_menu(self, parent_menu) -> None:
        submenu = parent_menu.addMenu(strings.MENU_ORIENTATION)
        group = QActionGroup(self)
        group.setExclusive(True)
        self._portrait_action = QAction(strings.ACTION_ORIENTATION_PORTRAIT, self, checkable=True)
        self._landscape_action = QAction(strings.ACTION_ORIENTATION_LANDSCAPE, self, checkable=True)
        for act in (self._portrait_action, self._landscape_action):
            group.addAction(act)
            submenu.addAction(act)
        self._portrait_action.triggered.connect(lambda: self._model.set_orientation("portrait"))
        self._landscape_action.triggered.connect(lambda: self._model.set_orientation("landscape"))
        self._model.orientationChanged.connect(self._sync_orientation_actions)
        self._sync_orientation_actions()

    def _sync_orientation_actions(self) -> None:
        is_landscape = self._model.orientation() == "landscape"
        self._landscape_action.setChecked(is_landscape)
        self._portrait_action.setChecked(not is_landscape)

    def _build_toolbar(self) -> None:
        tb = QToolBar("Main", self)
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)

        style = self.style()

        def add(label: str, slot, icon: QStyle.StandardPixmap | None = None, tooltip: str | None = None) -> QAction:
            action = QAction(label, self)
            if icon is not None:
                action.setIcon(style.standardIcon(icon))
            action.setToolTip(tooltip or label)
            action.triggered.connect(slot)
            tb.addAction(action)
            return action

        add("New",   self._new_layout,    QStyle.StandardPixmap.SP_FileIcon,           "New layout")
        add("Open",  self._open_layout,   QStyle.StandardPixmap.SP_DirOpenIcon,        "Open layout (.json)")
        add("Save",  self._save_layout,   QStyle.StandardPixmap.SP_DialogSaveButton,   "Save layout (.json)")
        tb.addSeparator()
        add("Image", self._load_reference, QStyle.StandardPixmap.SP_FileDialogContentsView, "Load reference image")
        add("CSV",   self._load_csv,       QStyle.StandardPixmap.SP_FileDialogDetailedView, "Load CSV")
        tb.addSeparator()
        add("↺ 90°", lambda: self._model.rotate("ccw"), tooltip="Rotate 90° counter-clockwise")
        add("↻ 90°", lambda: self._model.rotate("cw"),  tooltip="Rotate 90° clockwise")
        tb.addSeparator()
        add("−",     self._canvas.zoom_out,   tooltip="Zoom out")
        add("+",     self._canvas.zoom_in,    tooltip="Zoom in")
        add("Fit",   self._canvas.zoom_fit,   tooltip="Fit page to window")
        add("1:1",   self._canvas.zoom_reset, tooltip="Reset zoom to 100%")
        tb.addSeparator()
        add("Export PDF", self._export_pdf, QStyle.StandardPixmap.SP_ArrowDown, "Export PDF…")

    # ---------- File ops ----------

    def _new_layout(self) -> None:
        self._model.reset()

    def _open_layout(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, strings.ACTION_OPEN_LAYOUT, str(DATA_DIR), "Layout JSON (*.json)"
        )
        if not path:
            return
        try:
            load_into(self._model, Path(path))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error", str(exc))

    def _save_layout(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, strings.ACTION_SAVE_LAYOUT, str(DATA_DIR), "Layout JSON (*.json)"
        )
        if not path:
            return
        p = Path(path)
        if p.suffix.lower() != ".json":
            p = p.with_suffix(".json")
        save_layout(self._model, p)

    def _load_reference(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, strings.ACTION_LOAD_REFERENCE, str(DATA_DIR),
            "Images (*.png *.jpg *.jpeg *.webp *.svg *.pdf)",
        )
        if not path:
            return
        self._model.set_reference_image_path(Path(path))
        self._reference_panel.fit_to_page()

    def _load_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, strings.ACTION_LOAD_CSV, str(DATA_DIR), "CSV (*.csv)"
        )
        if not path:
            return
        try:
            headers, rows = load_csv(Path(path))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error", strings.ERROR_CSV_LOAD.format(error=exc))
            return
        # Stored on the model so the data persists with the layout.
        self._model.set_csv(headers, rows, Path(path))

    def _on_csv_changed(self) -> None:
        """Auto-add CSV-kind fields for headers the layout doesn't have yet."""
        existing_csv = {f.name for f in self._model.fields if f.kind == FieldKind.CSV}
        for header in self._model.csv_headers:
            if header not in existing_csv:
                self._model.add_field(TextField(name=header, kind=FieldKind.CSV))

    # ---------- Layout ops ----------

    def _edit_page_size(self) -> None:
        dlg = PageSizeDialog(self._model.page_size, self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            self._model.set_page_size(dlg.page_size())

    def _add_csv_field(self) -> None:
        self._model.add_field(TextField(
            name=f"field_{len(self._model.fields) + 1}",
            kind=FieldKind.CSV,
        ))

    def _add_static_field(self) -> None:
        idx = self._model.add_field(TextField(
            name=f"text_{len(self._model.fields) + 1}",
            kind=FieldKind.STATIC,
            static_text="Sample text",
        ))
        self._field_list.setCurrentRow(idx)

    def _remove_field(self) -> None:
        idx = self._field_list.currentRow()
        if idx >= 0:
            self._model.remove_field(idx)

    def _add_line(self) -> None:
        idx = self._model.add_line(LineElement())
        self._line_list.setCurrentRow(idx)

    def _remove_line(self) -> None:
        idx = self._line_list.currentRow()
        if idx >= 0:
            self._model.remove_line(idx)

    def _add_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, strings.ACTION_ADD_IMAGE, str(DATA_DIR), IMAGE_FILTER,
        )
        if not path:
            return
        # Default size = 30% wide, height matched to image's native aspect.
        width_pct = 0.3
        aspect = _native_aspect_ratio(Path(path))
        page_w, page_h = self._model.page_size.to_mm()
        page_aspect = (page_w / page_h) if page_h else 1.0
        # height_pct chosen so image keeps native aspect on the page.
        height_pct = width_pct * (page_aspect / aspect) if aspect else width_pct
        idx = self._model.add_image(ImageElement(
            path=path,
            x_pct=(1.0 - width_pct) / 2,
            y_pct=(1.0 - height_pct) / 2,
            width_pct=width_pct,
            height_pct=height_pct,
        ))
        self._image_list.setCurrentRow(idx)

    def _remove_image(self) -> None:
        idx = self._image_list.currentRow()
        if idx >= 0:
            self._model.remove_image(idx)

    # ---------- Export ----------

    def _export_pdf(self) -> None:
        rows = self._model.csv_rows
        if not rows:
            QMessageBox.information(self, strings.ACTION_EXPORT_PDF, "Load a CSV first.")
            return
        dlg = ExportDialog(OUTPUT_DIR, self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            return
        worker = PDFExportWorker(
            self._model,
            rows,
            dlg.output_dir(),
            mode=dlg.mode(),
            filename_pattern=dlg.filename_pattern(),
        )
        worker.progress.connect(
            lambda c, t: self.statusBar().showMessage(
                strings.STATUS_EXPORTING.format(current=c, total=t)
            )
        )
        worker.finished_ok.connect(
            lambda files: self.statusBar().showMessage(
                strings.STATUS_EXPORT_DONE.format(count=len(files))
            )
        )
        worker.failed.connect(
            lambda err: QMessageBox.critical(
                self, "Export failed", strings.ERROR_EXPORT.format(error=err)
            )
        )
        self._export_worker = worker
        worker.start()

    # ---------- Field list / editor ----------

    def _refresh_field_list(self) -> None:
        current = self._field_list.currentRow()
        self._field_list.clear()
        for f in self._model.fields:
            prefix = "★ " if f.kind == FieldKind.STATIC else ""
            self._field_list.addItem(f"{prefix}{f.name}")
        if 0 <= current < self._field_list.count():
            self._field_list.setCurrentRow(current)

    def _on_field_selected(self, row: int) -> None:
        fields = self._model.fields
        if 0 <= row < len(fields):
            self._field_editor.set_field(fields[row])
        else:
            self._field_editor.set_field(None)

    def _on_field_edited(self, field: TextField) -> None:
        idx = self._field_list.currentRow()
        if idx < 0:
            return
        self._model.update_field(idx, field)

    def _on_field_moved(self, index: int, x_pct: float, y_pct: float) -> None:
        fields = self._model.fields
        if not (0 <= index < len(fields)):
            return
        f = fields[index]
        updated = TextField(
            name=f.name, kind=f.kind, static_text=f.static_text,
            x_pct=x_pct, y_pct=y_pct,
            width_pct=f.width_pct, height_pct=f.height_pct,
            font_family=f.font_family, font_size_pt=f.font_size_pt,
            font_weight=f.font_weight, font_style=f.font_style,
            color=f.color, alignment=f.alignment,
            center_on_page_h=f.center_on_page_h,
        )
        self._model.update_field(index, updated)

    # ---------- Line list / editor ----------

    def _refresh_line_list(self) -> None:
        current = self._line_list.currentRow()
        self._line_list.clear()
        for i, _ln in enumerate(self._model.lines):
            self._line_list.addItem(f"Line {i + 1}")
        if 0 <= current < self._line_list.count():
            self._line_list.setCurrentRow(current)

    def _on_line_selected(self, row: int) -> None:
        lines = self._model.lines
        if 0 <= row < len(lines):
            self._line_editor.set_line(lines[row], self._model.page_size)
        else:
            self._line_editor.set_line(None, None)

    def _refresh_selected_line_editor(self) -> None:
        row = self._line_list.currentRow()
        if row >= 0:
            self._on_line_selected(row)

    def _on_line_edited(self, line: LineElement) -> None:
        idx = self._line_list.currentRow()
        if idx < 0:
            return
        self._model.update_line(idx, line)

    def _on_line_moved(
        self, index: int, x1_pct: float, y1_pct: float, x2_pct: float, y2_pct: float
    ) -> None:
        lines = self._model.lines
        if not (0 <= index < len(lines)):
            return
        ln = lines[index]
        self._model.update_line(index, LineElement(
            x1_pct=x1_pct, y1_pct=y1_pct, x2_pct=x2_pct, y2_pct=y2_pct,
            thickness_pt=ln.thickness_pt, color=ln.color,
            center_on_page_h=ln.center_on_page_h,
        ))

    # ---------- Image list / editor ----------

    def _refresh_image_list(self) -> None:
        current = self._image_list.currentRow()
        self._image_list.clear()
        for img in self._model.images:
            self._image_list.addItem(Path(img.path).name or img.path or "(empty)")
        if 0 <= current < self._image_list.count():
            self._image_list.setCurrentRow(current)

    def _on_image_selected(self, row: int) -> None:
        images = self._model.images
        if 0 <= row < len(images):
            self._image_editor.set_image(images[row], self._model.page_size)
        else:
            self._image_editor.set_image(None, None)

    def _refresh_selected_image_editor(self) -> None:
        row = self._image_list.currentRow()
        if row >= 0:
            self._on_image_selected(row)

    def _on_image_edited(self, image: ImageElement) -> None:
        idx = self._image_list.currentRow()
        if idx < 0:
            return
        self._model.update_image(idx, image)

    def _on_image_moved(
        self,
        index: int,
        x_pct: float, y_pct: float,
        w_pct: float, h_pct: float,
        rotation_deg: float,
    ) -> None:
        images = self._model.images
        if not (0 <= index < len(images)):
            return
        img = images[index]
        self._model.update_image(index, ImageElement(
            path=img.path,
            x_pct=x_pct, y_pct=y_pct,
            width_pct=w_pct, height_pct=h_pct,
            rotation_deg=rotation_deg,
            lock_aspect=img.lock_aspect,
        ))


def _native_aspect_ratio(path: Path) -> float:
    """Best-effort width/height ratio of an image source."""
    ext = path.suffix.lower()
    try:
        if ext == ".svg":
            from PyQt6.QtSvg import QSvgRenderer
            r = QSvgRenderer(str(path))
            size = r.defaultSize()
            if size.width() and size.height():
                return size.width() / size.height()
        else:
            from PIL import Image
            with Image.open(path) as img:
                if img.width and img.height:
                    return img.width / img.height
    except Exception:
        pass
    return 1.0
