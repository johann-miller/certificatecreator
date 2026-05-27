"""Line element placed on the layout."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class LineElement:
    """Endpoints stored as fractions of page dimensions."""
    x1_pct: float = 0.2
    y1_pct: float = 0.5
    x2_pct: float = 0.8
    y2_pct: float = 0.5
    thickness_pt: float = 1.0
    color: str = "#000000"
    # When True, the line's horizontal midpoint is pinned to the page center
    # at render time (length is preserved); endpoint x's mirror around 0.5.
    center_on_page_h: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LineElement":
        return cls(**data)
