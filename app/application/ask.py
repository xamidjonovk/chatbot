from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.domain.catalog import Catalog, Entry, Status


class CatalogUnavailable(Exception):
    """The FAQ source could not provide a catalog."""


class ModelUnavailable(Exception):
    """The selector could not produce usable source IDs."""


class ModelTimedOut(ModelUnavailable):
    """The selector exceeded its time budget."""


class CatalogSource(Protocol):
    async def get(self) -> Catalog: ...


class EntrySelector(Protocol):
    async def select(self, question: str, candidates: Sequence[Entry]) -> Sequence[str]: ...


@dataclass(frozen=True, slots=True)
class Answer:
    status: Status
    text: str
    entries: tuple[Entry, ...] = ()


class AskFaq:
    def __init__(self, source: CatalogSource, selector: EntrySelector | None = None):
        self._source = source
        self._selector = selector

    async def execute(self, question: str) -> Answer:
        catalog = await self._source.get()
        result = catalog.search(question)
        if result.status == "needs_model":
            return Answer("needs_model", "Qurilma yorlig‘idagi model kodini yozing.")

        entries = result.candidates
        if entries and self._selector is not None:
            entries_by_id = {entry.id: entry for entry in entries}
            selected_ids = await self._selector.select(question, entries)
            if len(set(selected_ids)) != len(selected_ids) or any(
                entry_id not in entries_by_id for entry_id in selected_ids
            ):
                raise ModelUnavailable("The selector returned an invalid FAQ ID.")
            entries = tuple(entries_by_id[entry_id] for entry_id in selected_ids)
        if not entries:
            return Answer("not_found", "Bu savolga FAQ jadvalida tasdiqlangan javob topilmadi.")

        text = "\n".join(entry.answer for entry in entries)
        return Answer("found", text, entries)
