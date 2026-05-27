"""Text field definition placed on the layout canvas."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class TextField:
    name: str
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
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TextField":
        return cls(**data)
