"""WeasyPrint-backed PDF export. Runs in a QThread to keep UI responsive."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Literal

from PyQt6.QtCore import QThread, pyqtSignal

from . import font_manager
from .field import FieldKind, TextField
from .layout_model import LayoutModel
from .line import LineElement


ExportMode = Literal["single_pdf", "one_pdf_per_record"]


def _field_html(field: TextField, value: str) -> str:
    style = (
        f"position:absolute;"
        f"left:{field.x_pct * 100:.4f}%;"
        f"top:{field.y_pct * 100:.4f}%;"
        f"width:{field.width_pct * 100:.4f}%;"
        f"height:{field.height_pct * 100:.4f}%;"
        f"font-family:{field.font_family};"
        f"font-size:{field.font_size_pt}pt;"
        f"font-weight:{field.font_weight};"
        f"font-style:{field.font_style};"
        f"color:{field.color};"
        f"text-align:{field.alignment};"
        f"overflow:hidden;"
    )
    return f'<div style="{style}">{html.escape(value)}</div>'


def build_html(model: LayoutModel, row: dict[str, str]) -> str:
    """Build an HTML document for a single record.

    The reference image is intentionally NOT included — it's a design guide
    for placement on the canvas only.
    """
    w_mm, h_mm = model.page_size.to_mm()
    fields_html = "".join(_field_html(f, _field_value(f, row)) for f in model.fields)
    lines_html = "".join(_line_html(line) for line in model.lines)
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  {font_manager.font_face_css()}
  @page {{ size: {w_mm}mm {h_mm}mm; margin: 0; }}
  html, body {{ margin: 0; padding: 0; }}
  .page {{ position: relative; width: {w_mm}mm; height: {h_mm}mm; }}
</style></head>
<body><div class="page">{lines_html}{fields_html}</div></body>
</html>"""


def _field_value(field: TextField, row: dict[str, str]) -> str:
    if field.kind == FieldKind.STATIC:
        return field.static_text
    return row.get(field.name, "")


def _line_html(line: "LineElement") -> str:
    """Render a line as an absolutely-positioned thin div between two points."""
    import math

    x1 = line.x1_pct * 100
    y1 = line.y1_pct * 100
    x2 = line.x2_pct * 100
    y2 = line.y2_pct * 100
    # Use an SVG line for crisp stroke at any angle.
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
                # Single PDF: concatenate HTML pages.
                pages = [build_html(self._model, row) for row in self._rows]
                # Naive concat — WeasyPrint will treat each <html> as one doc.
                # For multi-page output we render each then merge with pypdf,
                # but for the scaffold we render the first page only.
                # TODO: implement multi-page merge.
                if pages:
                    out = self._output_dir / f"{self._pattern.format(index=0)}.pdf"
                    render_pdf(pages[0], out)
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
