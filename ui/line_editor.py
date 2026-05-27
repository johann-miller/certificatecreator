"""Side-panel editor for the selected line element."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QDoubleSpinBox,
    QFormLayout,
    QPushButton,
    QWidget,
)

from core.line import LineElement
from core.page_size import PageSize, Unit

from . import strings


class LineEditor(QWidget):
    lineChanged = pyqtSignal(LineElement)

    def __init__(self) -> None:
        super().__init__()
        self._line: Optional[LineElement] = None
        self._page_size: Optional[PageSize] = None
        self._loading = False

        self._x1 = self._make_spin()
        self._y1 = self._make_spin()
        self._x2 = self._make_spin()
        self._y2 = self._make_spin()
        self._thickness = QDoubleSpinBox()
        self._thickness.setRange(0.1, 100.0)
        self._thickness.setDecimals(2)
        self._thickness.setSingleStep(0.5)
        self._thickness.setSuffix(" pt")
        self._color_btn = QPushButton("#000000")
        self._color_btn.clicked.connect(self._pick_color)
        self._center_h_cb = QCheckBox(strings.ACTION_CENTER_H_ON_PAGE)

        self._form = QFormLayout(self)
        self._form.addRow(strings.LABEL_LINE_X1, self._x1)
        self._form.addRow(strings.LABEL_LINE_Y1, self._y1)
        self._form.addRow(strings.LABEL_LINE_X2, self._x2)
        self._form.addRow(strings.LABEL_LINE_Y2, self._y2)
        self._form.addRow(strings.LABEL_LINE_THICKNESS, self._thickness)
        self._form.addRow(strings.LABEL_LINE_COLOR, self._color_btn)
        self._form.addRow("", self._center_h_cb)

        for spin in (self._x1, self._y1, self._x2, self._y2, self._thickness):
            spin.valueChanged.connect(lambda _v: self._emit())
        self._center_h_cb.toggled.connect(lambda _v: self._emit())

        self.set_line(None, None)

    def _make_spin(self) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(-10000.0, 10000.0)
        s.setDecimals(3)
        s.setSingleStep(1.0)
        return s

    def set_line(self, line: Optional[LineElement], page_size: Optional[PageSize]) -> None:
        self._line = line
        self._page_size = page_size
        enabled = line is not None and page_size is not None
        for w in (self._x1, self._y1, self._x2, self._y2,
                  self._thickness, self._color_btn, self._center_h_cb):
            w.setEnabled(enabled)
        if not enabled:
            return
        assert line is not None and page_size is not None
        pw, ph = self._page_dims()
        self._loading = True
        try:
            self._x1.setValue(line.x1_pct * pw)
            self._y1.setValue(line.y1_pct * ph)
            self._x2.setValue(line.x2_pct * pw)
            self._y2.setValue(line.y2_pct * ph)
            self._thickness.setValue(line.thickness_pt)
            self._color_btn.setText(line.color)
            self._center_h_cb.setChecked(line.center_on_page_h)
        finally:
            self._loading = False
        # When centered, the x spinboxes don't drive position any more.
        for w in (self._x1, self._x2):
            w.setEnabled(not line.center_on_page_h)
        # Refresh unit suffixes on labels.
        unit = page_size.unit.value
        for base, field in (
            (strings.LABEL_LINE_X1, self._x1),
            (strings.LABEL_LINE_Y1, self._y1),
            (strings.LABEL_LINE_X2, self._x2),
            (strings.LABEL_LINE_Y2, self._y2),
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

    def _pick_color(self) -> None:
        if self._line is None:
            return
        color = QColorDialog.getColor(QColor(self._line.color), self, strings.LABEL_LINE_COLOR)
        if color.isValid():
            self._color_btn.setText(color.name())
            self._emit()

    def _emit(self) -> None:
        if self._loading or self._line is None or self._page_size is None:
            return
        pw, ph = self._page_dims()
        if pw <= 0 or ph <= 0:
            return
        updated = LineElement(
            x1_pct=self._x1.value() / pw,
            y1_pct=self._y1.value() / ph,
            x2_pct=self._x2.value() / pw,
            y2_pct=self._y2.value() / ph,
            thickness_pt=self._thickness.value(),
            color=self._color_btn.text(),
            center_on_page_h=self._center_h_cb.isChecked(),
        )
        self._line = updated
        self.lineChanged.emit(updated)
