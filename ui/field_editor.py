"""Side-panel editor for the selected text field."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)

from core.field import TextField
from . import strings


class FieldEditor(QWidget):
    fieldChanged = pyqtSignal(TextField)

    def __init__(self) -> None:
        super().__init__()
        self._field: Optional[TextField] = None

        self._name = QLineEdit()
        self._font_family = QComboBox()
        self._font_family.setEditable(True)
        self._font_family.addItems(["Helvetica", "Arial", "Times New Roman", "Courier"])
        self._font_size = QDoubleSpinBox()
        self._font_size.setRange(4.0, 400.0)
        self._font_size.setDecimals(1)
        self._weight = QComboBox()
        self._weight.addItems(["normal", "bold", "100", "300", "400", "500", "700", "900"])
        self._style = QComboBox()
        self._style.addItems(["normal", "italic"])
        self._alignment = QComboBox()
        self._alignment.addItems(["left", "center", "right"])
        self._color_btn = QPushButton("#000000")
        self._color_btn.clicked.connect(self._pick_color)

        layout = QFormLayout(self)
        layout.addRow(strings.LABEL_FIELD_NAME, self._name)
        layout.addRow(strings.LABEL_FONT_FAMILY, self._font_family)
        layout.addRow(strings.LABEL_FONT_SIZE, self._font_size)
        layout.addRow(strings.LABEL_FONT_WEIGHT, self._weight)
        layout.addRow(strings.LABEL_FONT_STYLE, self._style)
        layout.addRow(strings.LABEL_ALIGNMENT, self._alignment)
        layout.addRow(strings.LABEL_COLOR, self._color_btn)

        for w in (self._name,):
            w.editingFinished.connect(self._emit)
        for w in (self._font_family, self._weight, self._style, self._alignment):
            w.currentTextChanged.connect(lambda _v: self._emit())
        self._font_size.valueChanged.connect(lambda _v: self._emit())

        self.set_field(None)

    def set_field(self, field: Optional[TextField]) -> None:
        self._field = field
        enabled = field is not None
        for w in (
            self._name, self._font_family, self._font_size, self._weight,
            self._style, self._alignment, self._color_btn,
        ):
            w.setEnabled(enabled)
        if field is None:
            return
        self._name.setText(field.name)
        self._font_family.setCurrentText(field.font_family)
        self._font_size.setValue(field.font_size_pt)
        self._weight.setCurrentText(field.font_weight)
        self._style.setCurrentText(field.font_style)
        self._alignment.setCurrentText(field.alignment)
        self._color_btn.setText(field.color)

    def _pick_color(self) -> None:
        if self._field is None:
            return
        color = QColorDialog.getColor(QColor(self._field.color), self, strings.LABEL_COLOR)
        if color.isValid():
            self._color_btn.setText(color.name())
            self._emit()

    def _emit(self) -> None:
        if self._field is None:
            return
        updated = TextField(
            name=self._name.text() or self._field.name,
            x_pct=self._field.x_pct,
            y_pct=self._field.y_pct,
            width_pct=self._field.width_pct,
            height_pct=self._field.height_pct,
            font_family=self._font_family.currentText(),
            font_size_pt=self._font_size.value(),
            font_weight=self._weight.currentText(),
            font_style=self._style.currentText(),
            color=self._color_btn.text(),
            alignment=self._alignment.currentText(),
        )
        self._field = updated
        self.fieldChanged.emit(updated)
