"""Font discovery from a user-configurable directory."""
from __future__ import annotations

from pathlib import Path


FONT_EXTENSIONS = {".ttf", ".otf", ".woff", ".woff2"}


class FontManager:
    def __init__(self, font_dir: Path | None = None) -> None:
        self._font_dir = font_dir

    @property
    def font_dir(self) -> Path | None:
        return self._font_dir

    def set_font_dir(self, path: Path | None) -> None:
        self._font_dir = path

    def list_fonts(self) -> list[Path]:
        if self._font_dir is None or not self._font_dir.exists():
            return []
        return sorted(
            p for p in self._font_dir.iterdir()
            if p.is_file() and p.suffix.lower() in FONT_EXTENSIONS
        )

    def resolve(self, family: str) -> Path | None:
        """Best-effort match a font family name to a file in font_dir."""
        for path in self.list_fonts():
            if path.stem.lower() == family.lower():
                return path
        return None
