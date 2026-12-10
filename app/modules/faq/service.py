import asyncio
import re
import unicodedata
from pathlib import Path

from app.modules.faq.excel import read_faq
from app.modules.faq.openrouter import ModelUnavailable, OpenRouterSelector
from app.modules.faq.schemas import (
    MAX_CANDIDATES,
    AnswerResponse,
    AnswerStatus,
    ChatTurn,
    FaqRow,
    Source,
)

GENERAL_MODEL = "UMUMIY"
MODEL_CODE_PARTS = re.compile(r"[a-z]+|[0-9]+")
UNKNOWN_MODEL_CODE = re.compile(r"\b[a-z]{1,10}-?[0-9][a-z0-9-]*\b")
PUNCTUATION = str.maketrans(
    {
        "'": "",
        "’": "",
        "‘": "",
        "ʻ": "",
        "ʼ": "",
        "`": "",
        "‐": "-",
        "‑": "-",
        "–": "-",
        "—": "-",
    }
)
QUESTION_WORDS = {
    "necha",
    "qancha",
    "qanday",
    "qaysi",
    "kerak",
    "uchun",
    "menda",
    "bormi",
    "deyilgan",
}


class AskFaq:
    def __init__(self, excel_path: Path, selector: OpenRouterSelector | None = None):
        self.excel_path = excel_path
        self.selector = selector

    async def execute(self, question: str, history: list[ChatTurn] | None = None) -> AnswerResponse:
        rows = await asyncio.to_thread(read_faq, self.excel_path)
        if self.selector is not None:
            result, usage = await self.selector.select(question, rows, history or [])
            rows_by_id = {row.id: row for row in rows}
            if len(set(result.ids)) != len(result.ids) or set(result.ids) - rows_by_id.keys():
                raise ModelUnavailable("The model returned unknown or duplicate FAQ IDs.")
            return AnswerResponse(
                status="found" if result.ids else "not_found",
                answer=result.answer,
                usage=usage,
                sources=[
                    Source(
                        id=row.id,
                        model=row.model,
                        cells=row.cells,
                        url=row.url,
                        section=row.section,
                    )
                    for row in (rows_by_id[entry_id] for entry_id in result.ids)
                ],
            )
        status, candidates = find_answers(question, rows)
        if status == "needs_model":
            return AnswerResponse(
                status="needs_model",
                answer="Qurilma yorlig‘idagi model kodini savolingizga qo‘shing.",
                sources=[],
            )

        if not candidates:
            return AnswerResponse(
                status="not_found",
                answer="Bu savolga FAQ jadvalida tasdiqlangan javob topilmadi.",
                sources=[],
            )

        return AnswerResponse(
            status="found",
            answer="\n".join(row.answer for row in candidates),
            sources=[
                Source(
                    id=row.id, model=row.model, cells=row.cells, url=row.url, section=row.section
                )
                for row in candidates
            ],
        )


def find_answers(question: str, rows: list[FaqRow]) -> tuple[AnswerStatus, list[FaqRow]]:
    question = _normalize(question)
    model_codes, question = _take_model_codes(question, rows)
    if UNKNOWN_MODEL_CODE.search(question):
        return "not_found", []

    words = _words(question)
    if model_codes:
        eligible_rows = [row for row in rows if _model_key(row.model) in model_codes]
        eligible_rows.sort(key=lambda row: _model_key(row.model))
    else:
        eligible_rows = [row for row in rows if row.model == GENERAL_MODEL]

    matches = _best_matches(eligible_rows, words)
    if not model_codes and not (matches and "servis" in words) and _asks_about_product(rows, words):
        return "needs_model", []
    return ("found", matches) if matches else ("not_found", [])


def _take_model_codes(question: str, rows: list[FaqRow]) -> tuple[set[str], str]:
    known_models = {row.model for row in rows if row.model != GENERAL_MODEL}
    found: set[str] = set()
    # Search longer model codes first when one starts with another.
    for model in sorted(known_models, key=lambda name: (-len(_model_key(name)), name)):
        parts = MODEL_CODE_PARTS.findall(_normalize(model))
        if not parts:
            continue
        pattern = r"\b" + r"[\s(,./\-]*".join(parts) + r"\b"
        question, count = re.subn(pattern, " ", question)
        if count:
            found.add(_model_key(model))
    return found, question


def _best_matches(rows: list[FaqRow], question_words: set[str]) -> list[FaqRow]:
    scored_rows = [(row, _word_score(_words(row.keywords), question_words)) for row in rows]
    best_score = max((score for _, score in scored_rows), default=0)
    if best_score == 0:
        return []
    return [row for row, score in scored_rows if score == best_score][:MAX_CANDIDATES]


def _asks_about_product(rows: list[FaqRow], question_words: set[str]) -> bool:
    product_words = {"muzlatgich", "sovutgich"}
    for row in rows:
        if row.model != GENERAL_MODEL:
            product_words.update(_words(f"{row.category} {row.keywords}"))
    return _word_score(product_words, question_words) > 0


def _word_score(keywords: set[str], question_words: set[str]) -> int:
    exact = keywords & question_words
    # Prefixes also match common Uzbek suffixes, such as "filtr" and "filtri".
    prefixes = sum(
        len(keyword) >= 4 and any(word.startswith(keyword) for word in question_words)
        for keyword in keywords - exact
    )
    return len(exact) + prefixes


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().translate(PUNCTUATION)


def _model_key(model: str) -> str:
    return "".join(MODEL_CODE_PARTS.findall(_normalize(model)))


def _words(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", _normalize(text))) - QUESTION_WORDS
