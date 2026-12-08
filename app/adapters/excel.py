import asyncio
import logging
from datetime import date
from os import fstat, stat_result
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from app.adapters.catalog_rows import FAQ_LAST_ROW, FAQ_TAB, HEADER_ROW, parse_catalog
from app.application.ask import CatalogUnavailable
from app.domain.catalog import Catalog

logger = logging.getLogger(__name__)
FileVersion = tuple[int, int, int]


def file_version(stat: stat_result) -> FileVersion:
    return stat.st_mtime_ns, stat.st_size, stat.st_ino


class ExcelCatalog:
    def __init__(self, path: Path):
        self._path = path
        self._lock = asyncio.Lock()
        self._cached: tuple[FileVersion, Catalog] | None = None

    async def get(self) -> Catalog:
        try:
            version = file_version(await asyncio.to_thread(self._path.stat))
            cached = self._cached
            if cached is not None and cached[0] == version:
                return cached[1]

            async with self._lock:
                cached = self._cached
                if cached is not None and cached[0] == version:
                    return cached[1]
                self._cached = await asyncio.to_thread(self._read)
                return self._cached[1]
        except (OSError, BadZipFile, InvalidFileException, ParseError, KeyError, ValueError) as exc:
            logger.warning("FAQ Excel read failed: %s", type(exc).__name__)
            raise CatalogUnavailable from exc

    def _read(self) -> tuple[FileVersion, Catalog]:
        with self._path.open("rb") as file:
            version = file_version(fstat(file.fileno()))
            workbook = load_workbook(file, read_only=True, data_only=True, keep_links=False)
            try:
                sheet = workbook[FAQ_TAB]
                rows = []
                for row in sheet.iter_rows(
                    min_row=HEADER_ROW,
                    max_row=FAQ_LAST_ROW,
                    min_col=2,
                    max_col=10,
                    values_only=True,
                ):
                    values = list(row)
                    if isinstance(values[-1], date):
                        values[-1] = values[-1].strftime("%Y-%m-%d")
                    rows.append(values)
                catalog = parse_catalog(rows)
            finally:
                workbook.close()
            if file_version(fstat(file.fileno())) != version:
                raise OSError("The Excel workbook changed while it was being read.")
        return version, catalog
