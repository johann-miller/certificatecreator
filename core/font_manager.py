"""Font discovery and registration.

Fonts in the bundled directory (assets/fonts/) and any user-configured
directory are registered with Qt's QFontDatabase at startup so the canvas
can preview them, and an @font-face CSS block is generated for the PDF
exporter so WeasyPrint can embed them.

Module-level state is intentional: font registration is an
application-wide effect on QFontDatabase, not layout data.
"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QFontDatabase


FONT_EXTENSIONS = {".ttf", ".otf"}

# path -> list of family names that file contributed to QFontDatabase
_REGISTERED: dict[Path, list[str]] = {}


def register_directory(directory: Path) -> list[str]:
    """Register every font file in `directory`. Returns the family names added."""
    added: list[str] = []
    if not directory.exists() or not directory.is_dir():
        return added
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix.lower() in FONT_EXTENSIONS:
            added.extend(_register_file(path))
    return added


def _register_file(path: Path) -> list[str]:
    # Resolve so font_face_css can produce a valid file:// URI for WeasyPrint.
    path = path.resolve()
    if path in _REGISTERED:
        return _REGISTERED[path]
    font_id = QFontDatabase.addApplicationFont(str(path))
    if font_id < 0:
        return []
    families = list(QFontDatabase.applicationFontFamilies(font_id))
    _REGISTERED[path] = families
    return families


def registered_families() -> list[str]:
    """Just the families this module loaded (excludes system fonts)."""
    out: list[str] = []
    for fams in _REGISTERED.values():
        out.extend(fams)
    return out


def all_families() -> list[str]:
    """Every family known to Qt — system + registered, sorted, deduped."""
    return sorted(set(QFontDatabase.families()))


def font_face_css() -> str:
    """@font-face declarations pointing at the registered font files,
    suitable for inlining into a WeasyPrint HTML <style> block."""
    parts: list[str] = []
    for path, families in _REGISTERED.items():
        for family in families:
            parts.append(
                f'@font-face {{ font-family: "{family}"; '
                f'src: url("{path.as_uri()}"); }}'
            )
    return "\n".join(parts)
