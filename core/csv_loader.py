"""CSV parsing. Headers map directly to field names."""
from __future__ import annotations

import csv
from pathlib import Path


def load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Return (headers, rows) from a CSV file. Handles UTF-8 BOM."""
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]
    return headers, rows
