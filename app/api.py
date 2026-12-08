from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, StringConstraints

from app.application.ask import AskFaq, CatalogUnavailable, ModelTimedOut, ModelUnavailable
from app.domain.catalog import Status

router = APIRouter()


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Source(BaseModel):
    id: str
    model: str
    cells: str
    url: str
    section: str


class AnswerResponse(BaseModel):
    status: Status
    answer: str
    sources: list[Source]


@router.get("/health")
async def health(request: Request) -> dict[str, str]:
    return request.app.state.health


@router.post("/api/ask", response_model=AnswerResponse)
async def ask(data: Question, request: Request) -> AnswerResponse:
    service: AskFaq = request.app.state.ask_faq
    try:
        result = await service.execute(data.question)
    except CatalogUnavailable as exc:
        raise HTTPException(503, "Google Sheets manbasini o‘qib bo‘lmadi.") from exc
    except ModelTimedOut as exc:
        raise HTTPException(504, "Model javobi vaqtida kelmadi.") from exc
    except ModelUnavailable as exc:
        raise HTTPException(502, "Modeldan tekshirilgan javob olinmadi.") from exc

    return AnswerResponse(
        status=result.status,
        answer=result.text,
        sources=[
            Source(
                id=entry.id,
                model=entry.model,
                cells=f"FAQ!G{entry.row}:H{entry.row}",
                url=entry.source_url,
                section=entry.section,
            )
            for entry in result.entries
        ],
    )
