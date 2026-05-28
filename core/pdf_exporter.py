"""WeasyPrint-backed PDF export. Runs in a QThread to keep UI responsive."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Literal

from PyQt6.QtCore import QThread, pyqtSignal

from pathlib import Path as _Path

from . import font_manager
from .field import FieldKind, TextField
from .image_element import ImageElement
from .layout_model import LayoutModel
from .line import LineElement


ExportMode = Literal["single_pdf", "one_pdf_per_record"]


def _field_html(field: TextField, value: str) -> str:
    common = (
        f"position:absolute;"
        f"top:{field.y_pct * 100:.4f}%;"
        f"font-family:{field.font_family};"
        f"font-size:{field.font_size_pt}pt;"
        f"font-weight:{field.font_weight};"
        f"font-style:{field.font_style};"
        f"color:{field.color};"
    )
    if field.center_on_page_h:
        # Full-page-wide box with text-align:center — more robust than
        # translateX(-50%) on an auto-width absolutely-positioned element,
        # which WeasyPrint can mis-center in some configurations.
        style = common + (
            "left:0;"
            "right:0;"
            "text-align:center;"
            "white-space:nowrap;"
        )
    else:
        # No fixed height / overflow clip: the box grows vertically to fit the
        # text. white-space:nowrap forces single-line — long text extends past
        # the width box instead of wrapping.
        style = common + (
            f"left:{field.x_pct * 100:.4f}%;"
            f"width:{field.width_pct * 100:.4f}%;"
            f"text-align:{field.alignment};"
            f"white-space:nowrap;"
        )
    return f'<div style="{style}">{html.escape(value)}</div>'


def build_html(model: LayoutModel, row: dict[str, str]) -> str:
    """Build an HTML document for a single record.

    The reference image is intentionally NOT included — it's a design guide
    for placement on the canvas only.
    """
    return _build_html(model, [row])


def build_multi_html(model: LayoutModel, rows: list[dict[str, str]]) -> str:
    """Build a single HTML doc with one paginated page per row.

    WeasyPrint sees each ``.page`` div as its own PDF page because of
    ``break-after: page``.
    """
    return _build_html(model, rows)


def _build_html(model: LayoutModel, rows: list[dict[str, str]]) -> str:
    w_mm, h_mm = model.page_size.to_mm()
    pages = []
    for row in rows:
        images_html = "".join(_image_html(img) for img in model.images)
        fields_html = "".join(_field_html(f, _field_value(f, row)) for f in model.fields)
        lines_html = "".join(_line_html(line) for line in model.lines)
        # Order: images underneath, then lines, then text on top.
        pages.append(f'<div class="page">{images_html}{lines_html}{fields_html}</div>')
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  {font_manager.font_face_css()}
  @page {{ size: {w_mm}mm {h_mm}mm; margin: 0; }}
  html, body {{ margin: 0; padding: 0; }}
  .page {{ position: relative; width: {w_mm}mm; height: {h_mm}mm; overflow: hidden; break-after: page; }}
  .page:last-child {{ break-after: auto; }}
</style></head>
<body>{''.join(pages)}</body>
</html>"""


def _field_value(field: TextField, row: dict[str, str]) -> str:
    if field.kind == FieldKind.STATIC:
        return field.static_text
    return row.get(field.name, "")


def _image_html(image: ImageElement) -> str:
    """Render an embedded image (signature/logo/stamp) on the page."""
    try:
        uri = _Path(image.path).resolve().as_uri()
    except (ValueError, OSError):
        return ""  # invalid path — skip silently
    return (
        f'<img src="{uri}" style="'
        f'position:absolute;'
        f'left:{image.x_pct * 100:.4f}%;'
        f'top:{image.y_pct * 100:.4f}%;'
        f'width:{image.width_pct * 100:.4f}%;'
        f'height:{image.height_pct * 100:.4f}%;'
        f'transform-origin:center center;'
        f'transform:rotate({image.rotation_deg:.4f}deg);'
        f'" />'
    )


def _line_html(line: "LineElement") -> str:
    """Render a line as an SVG <line>. When center_on_page_h is set, the
    endpoints are recomputed at render time so the midpoint sits at x=50%
    (length preserved, direction preserved)."""
    x1_pct, x2_pct = line.x1_pct, line.x2_pct
    if line.center_on_page_h:
        signed_len = x2_pct - x1_pct
        x1_pct = 0.5 - signed_len / 2
        x2_pct = 0.5 + signed_len / 2
    x1 = x1_pct * 100
    y1 = line.y1_pct * 100
    x2 = x2_pct * 100
    y2 = line.y2_pct * 100
    return (
        f'<svg style="position:absolute;inset:0;width:100%;height:100%;'
        f'overflow:visible;pointer-events:none;" preserveAspectRatio="none" '
        f'viewBox="0 0 100 100">'
        f'<line x1="{x1:.4f}" y1="{y1:.4f}" x2="{x2:.4f}" y2="{y2:.4f}" '
        f'stroke="{line.color}" stroke-width="{line.thickness_pt}" '
        f'vector-effect="non-scaling-stroke" /></svg>'
    )


def render_pdf(html_str: str, output_path: Path) -> None:
    from weasyprint import HTML

    HTML(string=html_str).write_pdf(str(output_path))


class PDFExportWorker(QThread):
    progress = pyqtSignal(int, int)  # (current, total)
    finished_ok = pyqtSignal(list)   # list[Path] of written files
    failed = pyqtSignal(str)

    def __init__(
        self,
        model: LayoutModel,
        rows: list[dict[str, str]],
        output_dir: Path,
        mode: ExportMode = "single_pdf",
        filename_pattern: str = "record_{index}",
    ) -> None:
        super().__init__()
        self._model = model
        self._rows = rows
        self._output_dir = output_dir
        self._mode = mode
        self._pattern = filename_pattern

    def run(self) -> None:
        try:
            self._output_dir.mkdir(parents=True, exist_ok=True)
            written: list[Path] = []
            total = len(self._rows)
            if self._mode == "one_pdf_per_record":
                for i, row in enumerate(self._rows):
                    out = self._output_dir / f"{self._format_name(i, row)}.pdf"
                    render_pdf(build_html(self._model, row), out)
                    written.append(out)
                    self.progress.emit(i + 1, total)
            else:
                # Single PDF: one HTML doc, WeasyPrint paginates the .page divs.
                out = self._output_dir / f"{self._single_filename()}.pdf"
                render_pdf(build_multi_html(self._model, self._rows), out)
                written.append(out)
                self.progress.emit(total, total)
            self.finished_ok.emit(written)
        except Exception as exc:  # noqa: BLE001 — surface to UI
            self.failed.emit(str(exc))

    def _format_name(self, index: int, row: dict[str, str]) -> str:
        try:
            return self._pattern.format(index=index, **row)
        except (KeyError, IndexError):
            return f"record_{index}"

    def _single_filename(self) -> str:
        """For single-PDF mode: substitute {index} with 'all' so the default
        pattern still produces a reasonable name; otherwise honor the pattern."""
        pattern = self._pattern.replace("{index}", "all")
        try:
            row = self._rows[0] if self._rows else {}
            return pattern.format(**row)
        except (KeyError, IndexError):
            return "all_records"
