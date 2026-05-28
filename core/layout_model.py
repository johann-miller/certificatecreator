"""Central layout model. Passed explicitly — no global state."""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from .field import TextField
from .image_element import ImageElement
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


def _rotate_image_box(
    x: float, y: float, w: float, h: float, rot: float,
    page_w: float, page_h: float, cw: bool,
) -> tuple[float, float, float, float, float]:
    """Rotate an image-style box (un-rotated bounds + rotation_deg) 90° around
    the page center. Absolute dimensions are preserved; the box re-normalizes
    against the new (swapped) page dims, which can push w/h past 1.0 — the
    rotation brings the visual bounds back onto the page. Returns the new
    (x, y, w, h, rot)."""
    img_w_abs = w * page_w
    img_h_abs = h * page_h
    cx_abs = x * page_w + img_w_abs / 2
    cy_abs = y * page_h + img_h_abs / 2

    if cw:
        new_cx_abs = page_h - cy_abs
        new_cy_abs = cx_abs
    else:
        new_cx_abs = cy_abs
        new_cy_abs = page_w - cx_abs

    new_page_w = page_h
    new_page_h = page_w
    return (
        (new_cx_abs - img_w_abs / 2) / new_page_w,
        (new_cy_abs - img_h_abs / 2) / new_page_h,
        img_w_abs / new_page_w,
        img_h_abs / new_page_h,
        rot + (90.0 if cw else -90.0),
    )


def _rotate_image_transform(
    t: "ReferenceTransform",
    page_w: float,
    page_h: float,
    cw: bool,
) -> "ReferenceTransform":
    nx, ny, nw, nh, nrot = _rotate_image_box(
        t.x_pct, t.y_pct, t.width_pct, t.height_pct, t.rotation_deg,
        page_w, page_h, cw,
    )
    return ReferenceTransform(
        x_pct=nx, y_pct=ny, width_pct=nw, height_pct=nh,
        rotation_deg=nrot, lock_aspect=t.lock_aspect,
    )


class LayoutModel(QObject):
    pageSizeChanged = pyqtSignal()
    referenceImageChanged = pyqtSignal()
    referenceTransformChanged = pyqtSignal()
    fieldsChanged = pyqtSignal()
    fieldUpdated = pyqtSignal(int)
    linesChanged = pyqtSignal()
    lineUpdated = pyqtSignal(int)
    imagesChanged = pyqtSignal()
    imageUpdated = pyqtSignal(int)
    csvPathChanged = pyqtSignal()
    orientationChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._page_size: PageSize = PageSize.us_letter()
        self._reference_image_path: Optional[Path] = None
        self._reference_transform: ReferenceTransform = ReferenceTransform()
        self._fields: list[TextField] = []
        self._lines: list[LineElement] = []
        self._images: list[ImageElement] = []
        self._csv_path: Optional[Path] = None
        self._csv_headers: list[str] = []
        self._csv_rows: list[dict[str, str]] = []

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

    @property
    def images(self) -> list[ImageElement]:
        return list(self._images)

    def add_image(self, image: ImageElement) -> int:
        self._images.append(image)
        self.imagesChanged.emit()
        return len(self._images) - 1

    def remove_image(self, index: int) -> None:
        if 0 <= index < len(self._images):
            self._images.pop(index)
            self.imagesChanged.emit()

    def update_image(self, index: int, image: ImageElement) -> None:
        if 0 <= index < len(self._images):
            self._images[index] = image
            self.imageUpdated.emit(index)

    def replace_images(self, images: list[ImageElement]) -> None:
        self._images = list(images)
        self.imagesChanged.emit()

    @property
    def csv_path(self) -> Optional[Path]:
        return self._csv_path

    @property
    def csv_headers(self) -> list[str]:
        return list(self._csv_headers)

    @property
    def csv_rows(self) -> list[dict[str, str]]:
        return [dict(r) for r in self._csv_rows]

    def set_csv(
        self,
        headers: list[str],
        rows: list[dict[str, str]],
        path: Optional[Path] = None,
    ) -> None:
        """Update the cached CSV data. The data lives on the model and is
        serialized into the layout JSON; the path is informational only."""
        self._csv_headers = list(headers)
        self._csv_rows = [dict(r) for r in rows]
        self._csv_path = path
        self.csvPathChanged.emit()

    def clear_csv(self) -> None:
        self._csv_headers = []
        self._csv_rows = []
        self._csv_path = None
        self.csvPathChanged.emit()

    def reset(self) -> None:
        """Restore defaults without replacing the model instance."""
        self._page_size = PageSize.us_letter()
        self._reference_image_path = None
        self._reference_transform = ReferenceTransform()
        self._fields = []
        self._lines = []
        self._images = []
        self._csv_path = None
        self._csv_headers = []
        self._csv_rows = []
        self.pageSizeChanged.emit()
        self.referenceImageChanged.emit()
        self.referenceTransformChanged.emit()
        self.fieldsChanged.emit()
        self.linesChanged.emit()
        self.imagesChanged.emit()
        self.csvPathChanged.emit()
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

        # Image elements — same math as the reference image.
        new_images: list[ImageElement] = []
        for img in self._images:
            nx, ny, nw, nh, nrot = _rotate_image_box(
                img.x_pct, img.y_pct, img.width_pct, img.height_pct,
                img.rotation_deg, page_w, page_h, cw,
            )
            new_images.append(ImageElement(
                path=img.path,
                x_pct=nx, y_pct=ny, width_pct=nw, height_pct=nh,
                rotation_deg=nrot, lock_aspect=img.lock_aspect,
            ))
        self._images = new_images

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
        self.imagesChanged.emit()
        self.orientationChanged.emit()
