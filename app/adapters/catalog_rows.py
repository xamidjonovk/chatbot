import json
from pathlib import Path
from urllib.parse import urlsplit

from app.domain.catalog import Catalog, Entry

HEADER = (
    "ID",
    "Tur",
    "Model",
    "Kalit so‘zlar",
    "Savol",
    "Operator javobi",
    "Rasmiy manba",
    "Bo‘lim",
    "Tekshirilgan sana",
)
FAQ_TAB = "FAQ"
HEADER_ROW = 5
FAQ_LAST_ROW = 500
GOOGLE_RANGE = f"'{FAQ_TAB}'!B{HEADER_ROW}:J{FAQ_LAST_ROW}"


def parse_catalog(values: object) -> Catalog:
    if not isinstance(values, list) or not values or values[0] != list(HEADER):
        raise ValueError("FAQ!B5:J5 sarlavhalari namuna bilan bir xil bo‘lishi kerak.")
    entries = []
    used_ids = set()
    for row, cells in enumerate(values[1:], start=HEADER_ROW + 1):
        if not isinstance(cells, list):
            raise TypeError(f"FAQ jadvalida {row}-satr o‘qilmadi.")
        if not any(cells):
            continue
        if len(cells) != len(HEADER) or not all(
            isinstance(cell, str) and cell.strip() for cell in cells
        ):
            raise ValueError(f"FAQ jadvalida {row}-satr to‘liq emas.")
        entry = Entry(*(cell.strip() for cell in cells), row=row)
        url = urlsplit(entry.source_url)
        if entry.id in used_ids or url.scheme != "https" or not url.hostname or url.username:
            raise ValueError(f"{row}-satrda ID takrorlangan yoki manba URLi xato.")
        used_ids.add(entry.id)
        entries.append(entry)
    return Catalog(entries)


class SnapshotCatalog:
    def __init__(self, path: Path):
        self.catalog = parse_catalog(json.loads(path.read_text(encoding="utf-8")))

    async def get(self) -> Catalog:
        return self.catalog
