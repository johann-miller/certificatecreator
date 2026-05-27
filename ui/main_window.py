"""Main application window. Wires canvas, panels, and menu actions to LayoutModel."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from core.csv_loader import load_csv
from core.field import TextField
from core.layout_io import load_into, save as save_layout
from core.layout_model import LayoutModel
from core.pdf_exporter import PDFExportWorker

from . import strings
from .canvas_widget import CanvasWidget
from .export_dialog import ExportDialog
from .field_editor import FieldEditor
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
        self._csv_headers: list[str] = []
        self._csv_rows: list[dict[str, str]] = []
        self._export_worker: PDFExportWorker | None = None

        self._canvas = CanvasWidget(self._model)
        self.setCentralWidget(self._canvas)

        self._field_list = QListWidget()
        self._field_editor = FieldEditor()
        self._reference_panel = ReferenceImagePanel(self._model)
        self._build_side_panels()

        self._build_menus()
        self.statusBar().showMessage(strings.STATUS_READY)

        self._model.fieldsChanged.connect(self._refresh_field_list)
        self._field_list.currentRowChanged.connect(self._on_field_selected)
        self._field_editor.fieldChanged.connect(self._on_field_edited)
        self._canvas.fieldMoved.connect(self._on_field_moved)

    def _build_side_panels(self) -> None:
        fields_container = QWidget()
        fields_layout = QVBoxLayout(fields_container)
        fields_layout.addWidget(self._field_list, 1)
        fields_layout.addWidget(self._field_editor, 2)
        fields_dock = QDockWidget("Fields", self)
        fields_dock.setWidget(fields_container)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, fields_dock)

        ref_dock = QDockWidget(strings.PANEL_REFERENCE_IMAGE, self)
        ref_dock.setWidget(self._reference_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, ref_dock)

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
        self._add_action(layout_menu, strings.ACTION_ADD_FIELD, self._add_field)
        self._add_action(layout_menu, strings.ACTION_REMOVE_FIELD, self._remove_field)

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
        save_layout(self._model, Path(path))

    def _load_reference(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, strings.ACTION_LOAD_REFERENCE, str(DATA_DIR),
            "Images (*.png *.jpg *.jpeg *.webp *.svg *.pdf)",
        )
        if not path:
            return
        self._model.set_reference_image_path(Path(path))
        # New image: fit to page preserving native aspect ratio.
        self._reference_panel.fit_to_page()

    def _load_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, strings.ACTION_LOAD_CSV, str(DATA_DIR), "CSV (*.csv)"
        )
        if not path:
            return
        try:
            self._csv_headers, self._csv_rows = load_csv(Path(path))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error", strings.ERROR_CSV_LOAD.format(error=exc))
            return
        existing = {f.name for f in self._model.fields}
        for header in self._csv_headers:
            if header not in existing:
                self._model.add_field(TextField(name=header))

    # ---------- Layout ops ----------

    def _edit_page_size(self) -> None:
        dlg = PageSizeDialog(self._model.page_size, self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            self._model.set_page_size(dlg.page_size())

    def _add_field(self) -> None:
        self._model.add_field(TextField(name=f"field_{len(self._model.fields) + 1}"))

    def _remove_field(self) -> None:
        idx = self._field_list.currentRow()
        if idx >= 0:
            self._model.remove_field(idx)

    # ---------- Export ----------

    def _export_pdf(self) -> None:
        if not self._csv_rows:
            QMessageBox.information(self, strings.ACTION_EXPORT_PDF, "Load a CSV first.")
            return
        dlg = ExportDialog(OUTPUT_DIR, self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            return
        worker = PDFExportWorker(
            self._model,
            self._csv_rows,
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
            self._field_list.addItem(f.name)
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
            name=f.name, x_pct=x_pct, y_pct=y_pct,
            width_pct=f.width_pct, height_pct=f.height_pct,
            font_family=f.font_family, font_size_pt=f.font_size_pt,
            font_weight=f.font_weight, font_style=f.font_style,
            color=f.color, alignment=f.alignment,
        )
        self._model.update_field(index, updated)
