"""Page size picker: A4, US Letter, or custom (mm/in/px)."""
from __future__ import annotations

from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from core.page_size import PageSize, Unit
from . import strings


class PageSizeDialog(QDialog):
    def __init__(self, current: PageSize, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(strings.PAGE_SIZE_TITLE)
        self._result: PageSize = current

        self._rb_a4 = QRadioButton(strings.PAGE_SIZE_A4)
        self._rb_letter = QRadioButton(strings.PAGE_SIZE_LETTER)
        self._rb_custom = QRadioButton(strings.PAGE_SIZE_CUSTOM)
        group = QButtonGroup(self)
        group.addButton(self._rb_a4)
        group.addButton(self._rb_letter)
        group.addButton(self._rb_custom)

        self._width = QDoubleSpinBox()
        self._width.setRange(0.1, 10000.0)
        self._width.setDecimals(3)
        self._height = QDoubleSpinBox()
        self._height.setRange(0.1, 10000.0)
        self._height.setDecimals(3)
        self._unit = QComboBox()
        self._unit.addItems([u.value for u in Unit])

        form = QFormLayout()
        form.addRow(strings.LABEL_WIDTH, self._width)
        form.addRow(strings.LABEL_HEIGHT, self._height)
        form.addRow(strings.LABEL_UNIT, self._unit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self._rb_a4)
        layout.addWidget(self._rb_letter)
        layout.addWidget(self._rb_custom)
        layout.addLayout(form)
        layout.addWidget(buttons)

        for rb in (self._rb_a4, self._rb_letter, self._rb_custom):
            rb.toggled.connect(self._on_preset_toggled)

        self._initialize_from(current)

    def _initialize_from(self, size: PageSize) -> None:
        if _matches_preset(size, PageSize.a4()):
            self._rb_a4.setChecked(True)
        elif _matches_preset(size, PageSize.us_letter()):
            self._rb_letter.setChecked(True)
        else:
            self._rb_custom.setChecked(True)
        self._width.setValue(size.width)
        self._height.setValue(size.height)
        self._unit.setCurrentText(size.unit.value)
        self._on_preset_toggled()

    def _on_preset_toggled(self) -> None:
        custom = self._rb_custom.isChecked()
        for w in (self._width, self._height, self._unit):
            w.setEnabled(custom)
        if self._rb_a4.isChecked():
            a4 = PageSize.a4()
            self._width.setValue(a4.width)
            self._height.setValue(a4.height)
            self._unit.setCurrentText(a4.unit.value)
        elif self._rb_letter.isChecked():
            letter = PageSize.us_letter()
            self._width.setValue(letter.width)
            self._height.setValue(letter.height)
            self._unit.setCurrentText(letter.unit.value)

    def _accept(self) -> None:
        self._result = PageSize(
            self._width.value(),
            self._height.value(),
            Unit(self._unit.currentText()),
        )
        self.accept()

    def page_size(self) -> PageSize:
        return self._result


def _matches_preset(size: PageSize, preset: PageSize) -> bool:
    """True if size matches the preset in either orientation."""
    if size.unit != preset.unit:
        return False
    return (
        (size.width, size.height) == (preset.width, preset.height)
        or (size.width, size.height) == (preset.height, preset.width)
    )
