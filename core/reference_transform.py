"""Transform applied to the reference image: position, size, rotation."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class ReferenceTransform:
    """All position/size values are fractions of page dimensions (0.0-1.0+).

    Position (x_pct, y_pct) is the top-left of the unrotated image rect.
    Rotation is in degrees, applied around the image center.
    """
    x_pct: float = 0.0
    y_pct: float = 0.0
    width_pct: float = 1.0
    height_pct: float = 1.0
    rotation_deg: float = 0.0
    lock_aspect: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReferenceTransform":
        return cls(**data)
