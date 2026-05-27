"""Side-panel numeric controls for the reference image transform.

Displays X/Y/W/H in the page's current unit (mm/in/px) and rotation in
degrees. Includes lock-aspect toggle, fit-to-page, and reset.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.layout_model import LayoutModel
from core.page_size import PageSize, Unit
from core.reference_transform import ReferenceTransform

from . import strings


class ReferenceImagePanel(QWidget):
    """Edits LayoutModel.reference_transform in the page's current unit."""

    transformEdited = pyqtSignal(ReferenceTransform)

    def __init__(self, model: LayoutModel) -> None:
        super().__init__()
        self._model = model
        self._loading = False  # guard against feedback while populating fields

        self._x = self._make_spin()
        self._y = self._make_spin()
        self._w = self._make_spin(minimum=0.01)
        self._h = self._make_spin(minimum=0.01)
        self._rotation = QDoubleSpinBox()
        self._rotation.setRange(-360.0, 360.0)
        self._rotation.setDecimals(2)
        self._rotation.setSuffix(" °")
        self._rotation.setSingleStep(1.0)

        self._lock = QCheckBox(strings.LABEL_LOCK_ASPECT)
        self._fit_btn = QPushButton(strings.ACTION_FIT_PAGE)
        self._reset_btn = QPushButton(strings.ACTION_RESET_TRANSFORM)

        form = QFormLayout()
        form.addRow(self._unit_label(strings.LABEL_X), self._x)
        form.addRow(self._unit_label(strings.LABEL_Y), self._y)
        form.addRow(self._unit_label(strings.LABEL_WIDTH), self._w)
        form.addRow(self._unit_label(strings.LABEL_HEIGHT), self._h)
        form.addRow(strings.LABEL_ROTATION, self._rotation)

        buttons = QHBoxLayout()
        buttons.addWidget(self._fit_btn)
        buttons.addWidget(self._reset_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self._lock)
        layout.addLayout(buttons)
        layout.addStretch(1)

        for spin in (self._x, self._y, self._w, self._h, self._rotation):
            spin.valueChanged.connect(self._on_value_changed)
        self._lock.toggled.connect(self._on_lock_toggled)
        self._fit_btn.clicked.connect(self._on_fit)
        self._reset_btn.clicked.connect(self._on_reset)

        self._model.referenceImageChanged.connect(self.refresh)
        self._model.referenceTransformChanged.connect(self.refresh)
        self._model.pageSizeChanged.connect(self.refresh)

        self.refresh()

    # ---------- helpers ----------

    def _make_spin(self, minimum: float = -10000.0) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(minimum, 10000.0)
        s.setDecimals(3)
        s.setSingleStep(1.0)
        return s

    def _unit_label(self, base: str) -> str:
        return f"{base} ({self._model.page_size.unit.value})"

    def _unit_factor(self) -> tuple[float, float]:
        """Return (page_width_in_unit, page_height_in_unit) for the model's current unit."""
        ps: PageSize = self._model.page_size
        if ps.unit == Unit.MM:
            return ps.to_mm()
        if ps.unit == Unit.IN:
            return ps.to_in()
        return ps.to_px()

    # ---------- refresh from model ----------

    def refresh(self) -> None:
        enabled = self._model.reference_image_path is not None
        for w in (self._x, self._y, self._w, self._h, self._rotation,
                  self._lock, self._fit_btn, self._reset_btn):
            w.setEnabled(enabled)
        page_w, page_h = self._unit_factor()
        t = self._model.reference_transform

        self._loading = True
        try:
            self._x.setValue(t.x_pct * page_w)
            self._y.setValue(t.y_pct * page_h)
            self._w.setValue(t.width_pct * page_w)
            self._h.setValue(t.height_pct * page_h)
            self._rotation.setValue(t.rotation_deg)
            self._lock.setChecked(t.lock_aspect)
        finally:
            self._loading = False

        # Update labels if unit changed.
        form: QFormLayout = self.layout().itemAt(0).layout()  # type: ignore[assignment]
        labels = [strings.LABEL_X, strings.LABEL_Y, strings.LABEL_WIDTH, strings.LABEL_HEIGHT]
        for i, base in enumerate(labels):
            label_item = form.itemAt(i, QFormLayout.ItemRole.LabelRole)
            if label_item is not None:
                w = label_item.widget()
                if w is not None:
                    w.setText(self._unit_label(base))

    # ---------- slots ----------

    def _on_value_changed(self, _value: float) -> None:
        if self._loading or self._model.reference_image_path is None:
            return
        page_w, page_h = self._unit_factor()
        if page_w <= 0 or page_h <= 0:
            return
        new = ReferenceTransform(
            x_pct=self._x.value() / page_w,
            y_pct=self._y.value() / page_h,
            width_pct=max(self._w.value(), 0.001) / page_w,
            height_pct=max(self._h.value(), 0.001) / page_h,
            rotation_deg=self._rotation.value(),
            lock_aspect=self._lock.isChecked(),
        )
        self._emit(new)

    def _on_lock_toggled(self, checked: bool) -> None:
        if self._loading:
            return
        current = self._model.reference_transform
        self._emit(ReferenceTransform(
            x_pct=current.x_pct,
            y_pct=current.y_pct,
            width_pct=current.width_pct,
            height_pct=current.height_pct,
            rotation_deg=current.rotation_deg,
            lock_aspect=checked,
        ))

    def fit_to_page(self) -> None:
        """Public: fit image to page while preserving native aspect ratio."""
        self._on_fit()

    def _on_fit(self) -> None:
        path = self._model.reference_image_path
        if path is None:
            return
        ratio = _native_aspect_ratio(path)
        page_w, page_h = self._model.page_size.to_mm()
        page_aspect = page_w / page_h if page_h else 1.0
        if ratio >= page_aspect:
            width_pct = 1.0
            height_pct = (page_w / ratio) / page_h
        else:
            height_pct = 1.0
            width_pct = (page_h * ratio) / page_w
        x_pct = (1.0 - width_pct) / 2.0
        y_pct = (1.0 - height_pct) / 2.0
        self._emit(ReferenceTransform(
            x_pct=x_pct, y_pct=y_pct,
            width_pct=width_pct, height_pct=height_pct,
            rotation_deg=0.0,
            lock_aspect=self._lock.isChecked(),
        ))

    def _on_reset(self) -> None:
        self._emit(ReferenceTransform(lock_aspect=self._lock.isChecked()))

    def _emit(self, transform: ReferenceTransform) -> None:
        self._model.set_reference_transform(transform)
        self.transformEdited.emit(transform)


def _native_aspect_ratio(path) -> float:
    """Best-effort width/height ratio of the source image."""
    from pathlib import Path

    p = Path(path)
    ext = p.suffix.lower()
    try:
        if ext == ".svg":
            from PyQt6.QtSvg import QSvgRenderer
            r = QSvgRenderer(str(p))
            size = r.defaultSize()
            if size.width() and size.height():
                return size.width() / size.height()
        elif ext == ".pdf":
            import fitz
            doc = fitz.open(str(p))
            try:
                rect = doc.load_page(0).rect
                if rect.width and rect.height:
                    return rect.width / rect.height
            finally:
                doc.close()
        else:
            from PIL import Image
            with Image.open(p) as img:
                if img.width and img.height:
                    return img.width / img.height
    except Exception:
        pass
    return 1.0
