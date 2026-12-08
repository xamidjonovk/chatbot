import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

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
HEADER_ROW = 5
GOOGLE_RANGE = "'FAQ'!B5:J500"
MODEL = re.compile(r"\b([a-z]{1,10})[ -]?([0-9][a-z0-9-]*)\b")
MARKS = str.maketrans({"’": "'", "‘": "'", "ʻ": "'", "ʼ": "'", "`": "'", "‑": "-"})
FILLER = {"necha", "qancha", "qanday", "qaysi", "kerak", "uchun", "menda", "bormi", "deyilgan"}


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().translate(MARKS).replace("'", "")


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", normalize(text))) - FILLER


@dataclass(frozen=True)
class Entry:
    id: str
    category: str
    model: str
    keywords: str
    question: str
    answer: str
    source_url: str
    section: str
    reviewed_on: str
    row: int


@dataclass(frozen=True)
class SearchResult:
    status: Literal["found", "needs_model", "not_found"]
    candidates: list[Entry]


class KnowledgeBase:
    def __init__(self, values: list[list[str]]):
        if not values or tuple(values[0]) != HEADER:
            raise ValueError("FAQ!B5:J5 sarlavhalari namuna bilan bir xil bo‘lishi kerak.")
        self.entries = []
        used = set()
        for row, cells in enumerate(values[1:], start=HEADER_ROW + 1):
            if not any(cells):
                continue
            if len(cells) != len(HEADER) or any(not str(cell).strip() for cell in cells):
                raise ValueError(f"FAQ jadvalida {row}-satr to‘liq emas.")
            entry = Entry(*(str(cell).strip() for cell in cells), row=row)
            source = urlsplit(entry.source_url)
            if entry.id in used or source.scheme != "https" or not source.netloc:
                raise ValueError(f"{row}-satrda ID takrorlangan yoki manba URLi xato.")
            used.add(entry.id)
            self.entries.append(entry)

    @classmethod
    def from_snapshot(cls, path: Path) -> "KnowledgeBase":
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def search(self, question: str) -> SearchResult:
        groups = list(MODEL.finditer(normalize(question)))
        models = {re.sub(r"[^a-z0-9]", "", match.group()) for match in groups}
        ask_terms = tokens(MODEL.sub(" ", normalize(question)))
        ranked = []
        for entry in self.entries:
            code = re.sub(r"[^a-z0-9]", "", normalize(entry.model))
            if models and code not in models:
                continue
            keywords = tokens(entry.keywords)
            score = sum(
                1
                for target in keywords
                if any(
                    term == target or (len(target) >= 4 and term.startswith(target))
                    for term in ask_terms
                )
            )
            if score:
                ranked.append((score, entry))
        if not models:
            general = [item for item in ranked if item[1].model == "UMUMIY"]
            if general and "servis" in ask_terms:
                ranked = general
            elif not general and ranked or any(entry.model != "UMUMIY" for _, entry in ranked):
                return SearchResult("needs_model", [])
        if not ranked:
            return SearchResult("not_found", [])
        top_score = max(score for score, _ in ranked)
        candidates = [entry for score, entry in ranked if score == top_score]
        return SearchResult("found", candidates[:4])
