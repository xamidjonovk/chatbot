import asyncio
import logging
from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class FileRevision:
    modified_ns: int
    size: int
    inode: int

    @classmethod
    def from_stat(cls, stat: stat_result) -> "FileRevision":
        return cls(stat.st_mtime_ns, stat.st_size, stat.st_ino)


@dataclass(frozen=True, slots=True)
class WorkbookSnapshot:
    revision: FileRevision
    catalog: Catalog


class ExcelCatalog:
    def __init__(self, path: Path):
        self._path = path
        self._lock = asyncio.Lock()
        self._cached: WorkbookSnapshot | None = None

    async def get(self) -> Catalog:
        try:
            revision = FileRevision.from_stat(await asyncio.to_thread(self._path.stat))
            cached = self._cached
            if cached is not None and cached.revision == revision:
                return cached.catalog

            async with self._lock:
                cached = self._cached
                if cached is not None and cached.revision == revision:
                    return cached.catalog

                snapshot = await asyncio.to_thread(self._read)
                self._cached = snapshot
                return snapshot.catalog
        except (OSError, BadZipFile, InvalidFileException, ParseError, KeyError, ValueError) as exc:
            logger.warning("FAQ Excel read failed: %s", type(exc).__name__)
            raise CatalogUnavailable from exc

    def _read(self) -> WorkbookSnapshot:
        with self._path.open("rb") as file:
            revision = FileRevision.from_stat(fstat(file.fileno()))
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
            if FileRevision.from_stat(fstat(file.fileno())) != revision:
                raise OSError("The Excel workbook changed while it was being read.")
        return WorkbookSnapshot(revision, catalog)
