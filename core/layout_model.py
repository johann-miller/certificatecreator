"""Central layout model. Passed explicitly — no global state."""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from .field import TextField
from .line import LineElement
from .page_size import PageSize
from .reference_transform import ReferenceTransform


Orientation = Literal["portrait", "landscape"]


def _rotate_box_cw(x: float, y: float, w: float, h: float) -> tuple[float, float, float, float]:
    """Rotate a unit-square box 90° clockwise. Returns (x, y, w, h).

    For boxes that rotate physically with the paper (e.g., text fields with no
    rotation_deg): the new axis-aligned dimensions are the swapped old ones.
    """
    return (1.0 - y - h, x, h, w)


def _rotate_box_ccw(x: float, y: float, w: float, h: float) -> tuple[float, float, float, float]:
    """Rotate a unit-square box 90° counter-clockwise."""
    return (y, 1.0 - x - w, h, w)


def _rotate_image_transform(
    t: "ReferenceTransform",
    page_w: float,
    page_h: float,
    cw: bool,
) -> "ReferenceTransform":
    """Rotate the reference image 90° around page center.

    Unlike fields, the image's box represents its UN-rotated bounds and the
    visual rotation lives in rotation_deg. So when the page rotates with the
    image attached, the image's absolute pre-rotation dimensions are
    preserved and rotation_deg picks up the extra ±90°. width_pct/height_pct
    re-normalize against the new (swapped) page dims, which can push them
    past 1.0 — the rotation brings the visual bounds back onto the page.
    """
    img_w_abs = t.width_pct * page_w
    img_h_abs = t.height_pct * page_h
    cx_abs = t.x_pct * page_w + img_w_abs / 2
    cy_abs = t.y_pct * page_h + img_h_abs / 2

    if cw:
        new_cx_abs = page_h - cy_abs
        new_cy_abs = cx_abs
    else:
        new_cx_abs = cy_abs
        new_cy_abs = page_w - cx_abs

    new_page_w = page_h
    new_page_h = page_w
    return ReferenceTransform(
        x_pct=(new_cx_abs - img_w_abs / 2) / new_page_w,
        y_pct=(new_cy_abs - img_h_abs / 2) / new_page_h,
        width_pct=img_w_abs / new_page_w,
        height_pct=img_h_abs / new_page_h,
        rotation_deg=t.rotation_deg + (90.0 if cw else -90.0),
        lock_aspect=t.lock_aspect,
    )


class LayoutModel(QObject):
    pageSizeChanged = pyqtSignal()
    referenceImageChanged = pyqtSignal()
    referenceTransformChanged = pyqtSignal()
    fieldsChanged = pyqtSignal()
    fieldUpdated = pyqtSignal(int)
    linesChanged = pyqtSignal()
    lineUpdated = pyqtSignal(int)
    orientationChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._page_size: PageSize = PageSize.us_letter()
        self._reference_image_path: Optional[Path] = None
        self._reference_transform: ReferenceTransform = ReferenceTransform()
        self._fields: list[TextField] = []
        self._lines: list[LineElement] = []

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

    @property
    def lines(self) -> list[LineElement]:
        return list(self._lines)

    def add_line(self, line: LineElement) -> int:
        self._lines.append(line)
        self.linesChanged.emit()
        return len(self._lines) - 1

    def remove_line(self, index: int) -> None:
        if 0 <= index < len(self._lines):
            self._lines.pop(index)
            self.linesChanged.emit()

    def update_line(self, index: int, line: LineElement) -> None:
        if 0 <= index < len(self._lines):
            self._lines[index] = line
            self.lineUpdated.emit(index)

    def replace_lines(self, lines: list[LineElement]) -> None:
        self._lines = list(lines)
        self.linesChanged.emit()

    def reset(self) -> None:
        """Restore defaults without replacing the model instance."""
        self._page_size = PageSize.us_letter()
        self._reference_image_path = None
        self._reference_transform = ReferenceTransform()
        self._fields = []
        self._lines = []
        self.pageSizeChanged.emit()
        self.referenceImageChanged.emit()
        self.referenceTransformChanged.emit()
        self.fieldsChanged.emit()
        self.linesChanged.emit()
        self.orientationChanged.emit()

    # ---------- orientation ----------

    def orientation(self) -> Orientation:
        return "landscape" if self._page_size.width > self._page_size.height else "portrait"

    def set_orientation(self, target: Orientation) -> None:
        """Convenience: rotate just enough to reach the target orientation.

        portrait → landscape rotates content CW; landscape → portrait CCW.
        For explicit direction control, use ``rotate()`` instead.
        """
        if self.orientation() == target:
            return
        self.rotate("cw" if target == "landscape" else "ccw")

    def rotate(self, direction: str) -> None:
        """Rotate the whole layout 90° in either direction, swapping page
        orientation. Both image and field/line geometry rotate with the page."""
        cw = direction == "cw"
        page_w = self._page_size.width
        page_h = self._page_size.height

        # Reference image — preserves absolute dimensions, picks up ±90° rotation.
        self._reference_transform = _rotate_image_transform(
            self._reference_transform, page_w, page_h, cw
        )

        # Field boxes.
        new_fields: list[TextField] = []
        for f in self._fields:
            fx, fy, fw, fh = (
                _rotate_box_cw(f.x_pct, f.y_pct, f.width_pct, f.height_pct)
                if cw
                else _rotate_box_ccw(f.x_pct, f.y_pct, f.width_pct, f.height_pct)
            )
            new_fields.append(TextField(
                name=f.name, kind=f.kind, static_text=f.static_text,
                x_pct=fx, y_pct=fy, width_pct=fw, height_pct=fh,
                font_family=f.font_family, font_size_pt=f.font_size_pt,
                font_weight=f.font_weight, font_style=f.font_style,
                color=f.color, alignment=f.alignment,
                center_on_page_h=f.center_on_page_h,
            ))
        self._fields = new_fields

        # Line endpoints — same unit-square point rotation (page dims cancel).
        new_lines: list[LineElement] = []
        for ln in self._lines:
            x1, y1 = (
                (1.0 - ln.y1_pct, ln.x1_pct) if cw
                else (ln.y1_pct, 1.0 - ln.x1_pct)
            )
            x2, y2 = (
                (1.0 - ln.y2_pct, ln.x2_pct) if cw
                else (ln.y2_pct, 1.0 - ln.x2_pct)
            )
            new_lines.append(LineElement(
                x1_pct=x1, y1_pct=y1, x2_pct=x2, y2_pct=y2,
                thickness_pt=ln.thickness_pt, color=ln.color,
                center_on_page_h=ln.center_on_page_h,
            ))
        self._lines = new_lines

        # Swap page dimensions.
        self._page_size = PageSize(
            self._page_size.height,
            self._page_size.width,
            self._page_size.unit,
            self._page_size.dpi,
        )

        self.pageSizeChanged.emit()
        self.referenceTransformChanged.emit()
        self.fieldsChanged.emit()
        self.linesChanged.emit()
        self.orientationChanged.emit()
