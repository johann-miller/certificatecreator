"""Export options: output dir, mode (single PDF / one per record), filename pattern."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.pdf_exporter import ExportMode
from . import strings


class ExportDialog(QDialog):
    def __init__(self, default_dir: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(strings.ACTION_EXPORT_PDF)

        self._output_dir = QLineEdit(str(default_dir))
        browse = QPushButton("Browse...")
        browse.clicked.connect(self._pick_dir)
        dir_row = QHBoxLayout()
        dir_row.addWidget(self._output_dir)
        dir_row.addWidget(browse)

        self._mode = QComboBox()
        self._mode.addItem(strings.EXPORT_MODE_SINGLE, "single_pdf")
        self._mode.addItem(strings.EXPORT_MODE_PER_RECORD, "one_pdf_per_record")

        self._pattern = QLineEdit("record_{index}")

        form = QFormLayout()
        form.addRow("Output directory", dir_row)
        form.addRow("Mode", self._mode)
        form.addRow("Filename pattern", self._pattern)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _pick_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Output directory", self._output_dir.text())
        if path:
            self._output_dir.setText(path)

    def output_dir(self) -> Path:
        return Path(self._output_dir.text())

    def mode(self) -> ExportMode:
        return self._mode.currentData()

    def filename_pattern(self) -> str:
        return self._pattern.text() or "record_{index}"
