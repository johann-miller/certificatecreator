"""Page size representation and unit conversion."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


MM_PER_IN = 25.4
PT_PER_IN = 72.0


class Unit(str, Enum):
    MM = "mm"
    IN = "in"
    PX = "px"


@dataclass(frozen=True)
class PageSize:
    width: float
    height: float
    unit: Unit
    dpi: int = 96

    @classmethod
    def a4(cls) -> "PageSize":
        return cls(210.0, 297.0, Unit.MM)

    @classmethod
    def us_letter(cls) -> "PageSize":
        return cls(8.5, 11.0, Unit.IN)

    def to_mm(self) -> tuple[float, float]:
        return self._convert(Unit.MM)

    def to_in(self) -> tuple[float, float]:
        return self._convert(Unit.IN)

    def to_pt(self) -> tuple[float, float]:
        w_in, h_in = self.to_in()
        return w_in * PT_PER_IN, h_in * PT_PER_IN

    def to_px(self) -> tuple[float, float]:
        w_in, h_in = self.to_in()
        return w_in * self.dpi, h_in * self.dpi

    def _convert(self, target: Unit) -> tuple[float, float]:
        if self.unit == target:
            return self.width, self.height
        w_in = self._to_inches(self.width, self.unit)
        h_in = self._to_inches(self.height, self.unit)
        if target == Unit.IN:
            return w_in, h_in
        if target == Unit.MM:
            return w_in * MM_PER_IN, h_in * MM_PER_IN
        return w_in * self.dpi, h_in * self.dpi

    def _to_inches(self, value: float, unit: Unit) -> float:
        if unit == Unit.IN:
            return value
        if unit == Unit.MM:
            return value / MM_PER_IN
        return value / self.dpi
