"""Image element placed on the layout (e.g. signatures, logos, stamps).

Distinct from the reference photo, which is a design guide and is NOT
exported. Image elements ARE included in the exported PDF.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class ImageElement:
    path: str
    x_pct: float = 0.4
    y_pct: float = 0.4
    width_pct: float = 0.2
    height_pct: float = 0.1
    rotation_deg: float = 0.0
    lock_aspect: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ImageElement":
        return cls(**data)
