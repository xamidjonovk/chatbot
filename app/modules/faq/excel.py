from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from app.modules.faq.schemas import FaqRow

FAQ_HEADERS = (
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


class FaqFileError(Exception):
    """The FAQ workbook could not be read or contains invalid rows."""


def read_faq(path: Path) -> list[FaqRow]:
    try:
        with path.open("rb") as file:
            workbook = load_workbook(file, read_only=True, data_only=True, keep_links=False)
            try:
                return _read_rows(workbook["FAQ"])
            finally:
                workbook.close()
    except (OSError, BadZipFile, InvalidFileException, ParseError, KeyError, ValueError) as exc:
        raise FaqFileError("FAQ Excel fayli yoki FAQ varag‘i o‘qilmadi.") from exc


def _read_rows(sheet) -> list[FaqRow]:
    rows = sheet.iter_rows(min_row=5, max_row=500, min_col=2, max_col=10, values_only=True)
    if next(rows, None) != FAQ_HEADERS:
        raise FaqFileError("FAQ!B5:J5 sarlavhalari namuna bilan bir xil bo‘lishi kerak.")

    faq: list[FaqRow] = []
    used_ids: set[str] = set()
    for row_number, cells in enumerate(rows, start=6):
        if all(cell is None or cell == "" for cell in cells):
            continue

        entry_id, category, model, _, question, answer, url, section, reviewed_on = cells
        fields = (entry_id, category, model, question, answer, url, section)
        has_review_date = isinstance(reviewed_on, date) or (
            isinstance(reviewed_on, str) and bool(reviewed_on.strip())
        )
        if (
            not all(isinstance(cell, str) and cell.strip() for cell in fields)
            or not has_review_date
        ):
            raise FaqFileError(f"FAQ jadvalidagi {row_number}-satr to‘liq emas.")
        entry_id, category, model, question, answer, url, section = (
            cell.strip() for cell in fields
        )
        if entry_id in used_ids:
            raise FaqFileError(f"FAQ jadvalidagi {row_number}-satrning IDsi takrorlangan.")
        _validate_source_url(url, row_number)
        used_ids.add(entry_id)
        faq.append(
            FaqRow(
                id=entry_id,
                category=category,
                model=model,
                question=question,
                answer=answer,
                url=url,
                section=section,
                cells=f"FAQ!G{row_number}:H{row_number}",
            )
        )

    if not faq:
        raise FaqFileError("FAQ jadvalida javob satrlari yo‘q.")
    return faq


def _validate_source_url(url: str, row_number: int) -> None:
    try:
        address = urlsplit(url)
    except ValueError as exc:
        raise FaqFileError(f"FAQ jadvalidagi {row_number}-satrning manba URLi xato.") from exc
    if address.scheme != "https" or not address.hostname or address.username is not None:
        raise FaqFileError(f"FAQ jadvalidagi {row_number}-satrning manba URLi xato.")
