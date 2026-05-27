"""Central layout model. Passed explicitly — no global state."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal

from .field import TextField
from .page_size import PageSize
from .reference_transform import ReferenceTransform


class LayoutModel(QObject):
    pageSizeChanged = pyqtSignal()
    referenceImageChanged = pyqtSignal()
    referenceTransformChanged = pyqtSignal()
    fieldsChanged = pyqtSignal()
    fieldUpdated = pyqtSignal(int)

    def __init__(self) -> None:
        super().__init__()
        self._page_size: PageSize = PageSize.us_letter()
        self._reference_image_path: Optional[Path] = None
        self._reference_transform: ReferenceTransform = ReferenceTransform()
        self._fields: list[TextField] = []

    @property
    def page_size(self) -> PageSize:
        return self._page_size

    def set_page_size(self, size: PageSize) -> None:
        self._page_size = size
        self.pageSizeChanged.emit()

    @property
    def reference_image_path(self) -> Optional[Path]:
        return self._reference_image_path

    def set_reference_image_path(self, path: Optional[Path]) -> None:
        self._reference_image_path = path
        self.referenceImageChanged.emit()

    @property
    def reference_transform(self) -> ReferenceTransform:
        return self._reference_transform

    def set_reference_transform(self, transform: ReferenceTransform) -> None:
        self._reference_transform = transform
        self.referenceTransformChanged.emit()

    @property
    def fields(self) -> list[TextField]:
        return list(self._fields)

    def add_field(self, field: TextField) -> int:
        self._fields.append(field)
        self.fieldsChanged.emit()
        return len(self._fields) - 1

    def remove_field(self, index: int) -> None:
        if 0 <= index < len(self._fields):
            self._fields.pop(index)
            self.fieldsChanged.emit()

    def update_field(self, index: int, field: TextField) -> None:
        if 0 <= index < len(self._fields):
            self._fields[index] = field
            self.fieldUpdated.emit(index)

    def replace_fields(self, fields: list[TextField]) -> None:
        self._fields = list(fields)
        self.fieldsChanged.emit()

    def reset(self) -> None:
        """Restore defaults without replacing the model instance."""
        self._page_size = PageSize.us_letter()
        self._reference_image_path = None
        self._reference_transform = ReferenceTransform()
        self._fields = []
        self.pageSizeChanged.emit()
        self.referenceImageChanged.emit()
        self.referenceTransformChanged.emit()
        self.fieldsChanged.emit()
