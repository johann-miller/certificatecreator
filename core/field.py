"""Text field definition placed on the layout canvas."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any


class FieldKind(str, Enum):
    CSV = "csv"        # value pulled from CSV row by `name`
    STATIC = "static"  # value comes from `static_text`, same on every page


@dataclass
class TextField:
    name: str
    kind: FieldKind = FieldKind.CSV
    static_text: str = ""
    x_pct: float = 0.1
    y_pct: float = 0.1
    width_pct: float = 0.3
    height_pct: float = 0.05
    font_family: str = "Helvetica"
    font_size_pt: float = 12.0
    font_weight: str = "normal"
    font_style: str = "normal"
    color: str = "#000000"
    alignment: str = "left"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["kind"] = self.kind.value
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TextField":
        data = dict(data)
        if "kind" in data:
            data["kind"] = FieldKind(data["kind"])
        return cls(**data)
