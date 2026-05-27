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

from core import font_manager
from core.field import FieldKind, TextField
from . import strings


class FieldEditor(QWidget):
    fieldChanged = pyqtSignal(TextField)

    def __init__(self) -> None:
        super().__init__()
        self._field: Optional[TextField] = None

        self._kind = QComboBox()
        self._kind.addItem(strings.FIELD_KIND_CSV, FieldKind.CSV.value)
        self._kind.addItem(strings.FIELD_KIND_STATIC, FieldKind.STATIC.value)
        self._name = QLineEdit()
        self._static_text = QLineEdit()
        self._font_family = QComboBox()
        self._font_family.setEditable(True)
        # Bundled (calligraphic + serif) come first so they're easy to find;
        # the full system list follows.
        bundled = font_manager.registered_families()
        all_fams = font_manager.all_families()
        ordered = bundled + [f for f in all_fams if f not in bundled]
        self._font_family.addItems(ordered)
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
        self._center_h_btn = QPushButton(strings.ACTION_CENTER_H_ON_PAGE)
        self._center_h_btn.clicked.connect(self._center_horizontally)

        self._form = QFormLayout(self)
        self._form.addRow(strings.LABEL_FIELD_KIND, self._kind)
        self._form.addRow(strings.LABEL_FIELD_NAME, self._name)
        self._form.addRow(strings.LABEL_STATIC_TEXT, self._static_text)
        self._form.addRow(strings.LABEL_FONT_FAMILY, self._font_family)
        self._form.addRow(strings.LABEL_FONT_SIZE, self._font_size)
        self._form.addRow(strings.LABEL_FONT_WEIGHT, self._weight)
        self._form.addRow(strings.LABEL_FONT_STYLE, self._style)
        self._form.addRow(strings.LABEL_ALIGNMENT, self._alignment)
        self._form.addRow(strings.LABEL_COLOR, self._color_btn)
        self._form.addRow("", self._center_h_btn)

        self._name.editingFinished.connect(self._emit)
        self._static_text.editingFinished.connect(self._emit)
        self._kind.currentIndexChanged.connect(self._on_kind_changed)
        for w in (self._font_family, self._weight, self._style, self._alignment):
            w.currentTextChanged.connect(lambda _v: self._emit())
        self._font_size.valueChanged.connect(lambda _v: self._emit())

        self.set_field(None)

    def set_field(self, field: Optional[TextField]) -> None:
        self._field = field
        enabled = field is not None
        for w in (
            self._kind, self._name, self._static_text,
            self._font_family, self._font_size, self._weight,
            self._style, self._alignment, self._color_btn,
            self._center_h_btn,
        ):
            w.setEnabled(enabled)
        if field is None:
            return
        self._kind.setCurrentIndex(0 if field.kind == FieldKind.CSV else 1)
        self._name.setText(field.name)
        self._static_text.setText(field.static_text)
        self._font_family.setCurrentText(field.font_family)
        self._font_size.setValue(field.font_size_pt)
        self._weight.setCurrentText(field.font_weight)
        self._style.setCurrentText(field.font_style)
        self._alignment.setCurrentText(field.alignment)
        self._color_btn.setText(field.color)
        self._sync_kind_visibility()

    def _on_kind_changed(self, _index: int) -> None:
        self._sync_kind_visibility()
        self._emit()

    def _sync_kind_visibility(self) -> None:
        is_static = self._kind.currentData() == FieldKind.STATIC.value
        # Hide the static_text row entirely when this is a CSV field.
        self._static_text.setVisible(is_static)
        label = self._form.labelForField(self._static_text)
        if label is not None:
            label.setVisible(is_static)
        name_label = self._form.labelForField(self._name)
        if name_label is not None:
            name_label.setText(
                strings.LABEL_STATIC_NAME if is_static else strings.LABEL_FIELD_NAME
            )

    def _center_horizontally(self) -> None:
        """Span the page width and set text-align to center.

        This is what users normally mean by "center on page" — the field box
        runs the full width and the text aligns to center inside it. (The
        plain Alignment dropdown only positions text within the field's
        existing box.)
        """
        if self._field is None:
            return
        self._field = TextField(
            name=self._field.name,
            kind=self._field.kind,
            static_text=self._field.static_text,
            x_pct=0.0,
            y_pct=self._field.y_pct,
            width_pct=1.0,
            height_pct=self._field.height_pct,
            font_family=self._field.font_family,
            font_size_pt=self._field.font_size_pt,
            font_weight=self._field.font_weight,
            font_style=self._field.font_style,
            color=self._field.color,
            alignment="center",
        )
        self._alignment.setCurrentText("center")
        self.fieldChanged.emit(self._field)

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
        kind = FieldKind(self._kind.currentData())
        updated = TextField(
            name=self._name.text() or self._field.name,
            kind=kind,
            static_text=self._static_text.text(),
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
