"""Reference image loading. Supports PNG, JPG, WebP, SVG, PDF (first page)."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QByteArray
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QPainter


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".pdf"}


def load_reference_pixmap(path: Path, target_width_px: int = 1200) -> QPixmap:
    """Load an image of any supported type into a QPixmap for canvas display."""
    ext = path.suffix.lower()
    if ext == ".svg":
        return _load_svg(path, target_width_px)
    if ext == ".pdf":
        return _load_pdf_first_page(path, target_width_px)
    image = QImage(str(path))
    if image.isNull():
        raise ValueError(f"Could not load image: {path}")
    return QPixmap.fromImage(image)


def _load_svg(path: Path, target_width_px: int) -> QPixmap:
    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        raise ValueError(f"Invalid SVG: {path}")
    default = renderer.defaultSize()
    if default.width() == 0 or default.height() == 0:
        size = QSize(target_width_px, target_width_px)
    else:
        ratio = default.height() / default.width()
        size = QSize(target_width_px, int(target_width_px * ratio))
    image = QImage(size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    return QPixmap.fromImage(image)


def _load_pdf_first_page(path: Path, target_width_px: int) -> QPixmap:
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required to load PDF reference images") from exc
    doc = fitz.open(str(path))
    try:
        page = doc.load_page(0)
        rect = page.rect
        zoom = target_width_px / rect.width if rect.width else 1.0
        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        ).copy()
        return QPixmap.fromImage(image)
    finally:
        doc.close()
