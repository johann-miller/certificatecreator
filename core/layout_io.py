"""Serialize layouts to/from JSON."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .field import TextField
from .image_element import ImageElement
from .layout_model import LayoutModel
from .line import LineElement
from .page_size import PageSize, Unit
from .reference_transform import ReferenceTransform


def to_dict(model: LayoutModel) -> dict[str, Any]:
    return {
        "version": 1,
        "page_size": {
            "width": model.page_size.width,
            "height": model.page_size.height,
            "unit": model.page_size.unit.value,
            "dpi": model.page_size.dpi,
        },
        "reference_image_path": (
            str(model.reference_image_path) if model.reference_image_path else None
        ),
        "reference_transform": model.reference_transform.to_dict(),
        "fields": [f.to_dict() for f in model.fields],
        "lines": [ln.to_dict() for ln in model.lines],
        "images": [img.to_dict() for img in model.images],
        "csv_path": str(model.csv_path) if model.csv_path else None,
        "csv_headers": list(model.csv_headers),
        "csv_rows": model.csv_rows,
    }


def save(model: LayoutModel, path: Path) -> None:
    data = to_dict(model)
    base = path.parent.resolve()
    if data.get("reference_image_path"):
        data["reference_image_path"] = _to_relative(data["reference_image_path"], base)
    if data.get("csv_path"):
        data["csv_path"] = _to_relative(data["csv_path"], base)
    for img in data.get("images", []):
        img["path"] = _to_relative(img["path"], base)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load(path: Path) -> LayoutModel:
    model = LayoutModel()
    load_into(model, path)
    return model


def load_into(model: LayoutModel, path: Path) -> None:
    """Populate an existing LayoutModel from a saved layout file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent.resolve()
    ps = data["page_size"]
    model.set_page_size(
        PageSize(ps["width"], ps["height"], Unit(ps["unit"]), ps.get("dpi", 96))
    )
    ref = data.get("reference_image_path")
    model.set_reference_image_path(Path(_to_absolute(ref, base)) if ref else None)
    if "reference_transform" in data:
        model.set_reference_transform(ReferenceTransform.from_dict(data["reference_transform"]))
    model.replace_fields([TextField.from_dict(f) for f in data.get("fields", [])])
    model.replace_lines([LineElement.from_dict(ln) for ln in data.get("lines", [])])
    images = []
    for raw in data.get("images", []):
        d = dict(raw)
        d["path"] = _to_absolute(d.get("path", ""), base)
        images.append(ImageElement.from_dict(d))
    model.replace_images(images)
    # CSV goes last so auto-add-field reactions can see the existing field set
    # rather than being clobbered by replace_fields above.
    csv_path_raw = data.get("csv_path")
    csv_path = Path(_to_absolute(csv_path_raw, base)) if csv_path_raw else None
    headers = list(data.get("csv_headers", []))
    rows = [dict(r) for r in data.get("csv_rows", [])]
    if headers or rows or csv_path is not None:
        model.set_csv(headers, rows, csv_path)
    else:
        model.clear_csv()


def _to_relative(path_str: str, base: Path) -> str:
    """Convert an absolute path to one relative to `base`. Falls back to the
    absolute path if relpath fails (e.g. different drive on Windows)."""
    if not path_str:
        return path_str
    p = Path(path_str)
    if not p.is_absolute():
        return path_str  # already relative; leave it
    try:
        return os.path.relpath(p, base)
    except ValueError:
        return str(p)


def _to_absolute(path_str: str, base: Path) -> str:
    """Resolve a possibly-relative path against `base`."""
    if not path_str:
        return path_str
    p = Path(path_str)
    if p.is_absolute():
        return str(p)
    return str((base / p).resolve())
