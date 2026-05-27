"""Serialize layouts to/from JSON."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .field import TextField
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
    }


def save(model: LayoutModel, path: Path) -> None:
    path.write_text(json.dumps(to_dict(model), indent=2), encoding="utf-8")


def load(path: Path) -> LayoutModel:
    model = LayoutModel()
    load_into(model, path)
    return model


def load_into(model: LayoutModel, path: Path) -> None:
    """Populate an existing LayoutModel from a saved layout file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    ps = data["page_size"]
    model.set_page_size(
        PageSize(ps["width"], ps["height"], Unit(ps["unit"]), ps.get("dpi", 96))
    )
    ref = data.get("reference_image_path")
    model.set_reference_image_path(Path(ref) if ref else None)
    if "reference_transform" in data:
        model.set_reference_transform(ReferenceTransform.from_dict(data["reference_transform"]))
    model.replace_fields([TextField.from_dict(f) for f in data.get("fields", [])])
    model.replace_lines([LineElement.from_dict(ln) for ln in data.get("lines", [])])
