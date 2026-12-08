import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

CANDIDATE_LIMIT = 4
GENERAL_MODEL = "UMUMIY"
MODEL_PATTERN = re.compile(r"\b([a-z]{1,10})[ -]?([0-9][a-z0-9-]*)\b")
TOKEN_PATTERN = re.compile(r"[^\W_]+")
MODEL_SEPARATORS = re.compile(r"[^a-z0-9]")
MARKS = str.maketrans({"’": "'", "‘": "'", "ʻ": "'", "ʼ": "'", "`": "'", "‑": "-"})
FILLER = {"necha", "qancha", "qanday", "qaysi", "kerak", "uchun", "menda", "bormi", "deyilgan"}

Status = Literal["found", "needs_model", "not_found"]


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().translate(MARKS).replace("'", "")


def model_key(text: str) -> str:
    return MODEL_SEPARATORS.sub("", normalize(text))


def tokens(normalized_text: str) -> frozenset[str]:
    return frozenset(TOKEN_PATTERN.findall(normalized_text)) - FILLER


@dataclass(frozen=True, slots=True)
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


@dataclass(frozen=True, slots=True)
class SearchResult:
    status: Status
    candidates: tuple[Entry, ...] = ()


def matching_words(keywords: frozenset[str], question_words: frozenset[str]) -> int:
    exact = keywords & question_words
    return len(exact) + sum(
        len(keyword) >= 4 and any(word.startswith(keyword) for word in question_words)
        for keyword in keywords - exact
    )


class Catalog:
    def __init__(self, entries: Iterable[Entry]):
        by_model = defaultdict(list)
        general = []
        product_keywords: set[str] = set()
        for entry in entries:
            keywords = tokens(normalize(entry.keywords))
            candidate = (entry, keywords)
            if entry.model == GENERAL_MODEL:
                general.append(candidate)
            else:
                by_model[model_key(entry.model)].append(candidate)
                product_keywords.update(keywords)
                product_keywords.update(tokens(normalize(entry.category)))
        self._by_model = {model: tuple(rows) for model, rows in by_model.items()}
        self._general = tuple(general)
        self._product_keywords = frozenset(product_keywords | {"muzlatgich", "sovutgich"})

    def search(self, question: str) -> SearchResult:
        normalized = normalize(question)
        codes = {model_key(match.group()) for match in MODEL_PATTERN.finditer(normalized)}
        question_words = tokens(MODEL_PATTERN.sub(" ", normalized))
        if codes:
            if codes - self._by_model.keys():
                return SearchResult("not_found")
            rows = (item for code in sorted(codes) for item in self._by_model[code])
        else:
            rows = iter(self._general)

        best_score = 0
        best: list[Entry] = []
        for entry, keywords in rows:
            score = matching_words(keywords, question_words)
            if score > best_score:
                best_score = score
                best = [entry]
            elif score == best_score and score > 0 and len(best) < CANDIDATE_LIMIT:
                best.append(entry)

        if (
            not codes
            and not (best and "servis" in question_words)
            and matching_words(self._product_keywords, question_words)
        ):
            return SearchResult("needs_model")

        return SearchResult("found", tuple(best)) if best else SearchResult("not_found")
