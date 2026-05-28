"""Side-panel editor for the selected embedded image element."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)

from core.image_element import ImageElement
from core.page_size import PageSize, Unit

from . import strings


IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.webp *.svg)"


class ImageEditor(QWidget):
    imageChanged = pyqtSignal(ImageElement)

    def __init__(self) -> None:
        super().__init__()
        self._image: Optional[ImageElement] = None
        self._page_size: Optional[PageSize] = None
        self._loading = False

        self._path = QLineEdit()
        self._path.setReadOnly(True)
        browse = QPushButton(strings.ACTION_BROWSE)
        browse.clicked.connect(self._browse)
        path_row = QHBoxLayout()
        path_row.addWidget(self._path, 1)
        path_row.addWidget(browse)

        self._x = self._spin()
        self._y = self._spin()
        self._w = self._spin(0.01)
        self._h = self._spin(0.01)
        self._rotation = QDoubleSpinBox()
        self._rotation.setRange(-360.0, 360.0)
        self._rotation.setDecimals(2)
        self._rotation.setSuffix(" °")
        self._rotation.setSingleStep(1.0)
        self._lock = QCheckBox(strings.LABEL_IMAGE_LOCK_ASPECT)

        self._form = QFormLayout(self)
        self._form.addRow(strings.LABEL_IMAGE_PATH, path_row)
        self._form.addRow(strings.LABEL_IMAGE_X, self._x)
        self._form.addRow(strings.LABEL_IMAGE_Y, self._y)
        self._form.addRow(strings.LABEL_IMAGE_WIDTH, self._w)
        self._form.addRow(strings.LABEL_IMAGE_HEIGHT, self._h)
        self._form.addRow(strings.LABEL_IMAGE_ROTATION, self._rotation)
        self._form.addRow("", self._lock)

        for spin in (self._x, self._y, self._w, self._h, self._rotation):
            spin.valueChanged.connect(lambda _v: self._emit())
        self._lock.toggled.connect(lambda _v: self._emit())

        self.set_image(None, None)

    def _spin(self, minimum: float = -10000.0) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(minimum, 10000.0)
        s.setDecimals(3)
        s.setSingleStep(1.0)
        return s

    def set_image(self, image: Optional[ImageElement], page_size: Optional[PageSize]) -> None:
        self._image = image
        self._page_size = page_size
        enabled = image is not None and page_size is not None
        for w in (self._path, self._x, self._y, self._w, self._h,
                  self._rotation, self._lock):
            w.setEnabled(enabled)
        if not enabled:
            self._path.clear()
            return
        assert image is not None and page_size is not None
        pw, ph = self._page_dims()
        self._loading = True
        try:
            self._path.setText(image.path)
            self._x.setValue(image.x_pct * pw)
            self._y.setValue(image.y_pct * ph)
            self._w.setValue(image.width_pct * pw)
            self._h.setValue(image.height_pct * ph)
            self._rotation.setValue(image.rotation_deg)
            self._lock.setChecked(image.lock_aspect)
        finally:
            self._loading = False
        unit = page_size.unit.value
        for base, field in (
            (strings.LABEL_IMAGE_X, self._x),
            (strings.LABEL_IMAGE_Y, self._y),
            (strings.LABEL_IMAGE_WIDTH, self._w),
            (strings.LABEL_IMAGE_HEIGHT, self._h),
        ):
            label = self._form.labelForField(field)
            if label is not None:
                label.setText(f"{base} ({unit})")

    def _page_dims(self) -> tuple[float, float]:
        assert self._page_size is not None
        if self._page_size.unit == Unit.MM:
            return self._page_size.to_mm()
        if self._page_size.unit == Unit.IN:
            return self._page_size.to_in()
        return self._page_size.to_px()

    def _browse(self) -> None:
        if self._image is None:
            return
        start = str(Path(self._image.path).parent) if self._image.path else ""
        path, _ = QFileDialog.getOpenFileName(self, strings.ACTION_ADD_IMAGE, start, IMAGE_FILTER)
        if not path:
            return
        self._path.setText(path)
        self._emit()

    def _emit(self) -> None:
        if self._loading or self._image is None or self._page_size is None:
            return
        pw, ph = self._page_dims()
        if pw <= 0 or ph <= 0:
            return
        updated = ImageElement(
            path=self._path.text(),
            x_pct=self._x.value() / pw,
            y_pct=self._y.value() / ph,
            width_pct=max(self._w.value(), 0.001) / pw,
            height_pct=max(self._h.value(), 0.001) / ph,
            rotation_deg=self._rotation.value(),
            lock_aspect=self._lock.isChecked(),
        )
        self._image = updated
        self.imageChanged.emit(updated)
