from fastapi import APIRouter, HTTPException, Request

from app.modules.faq.excel import FaqFileError
from app.modules.faq.openrouter import ModelTimedOut, ModelUnavailable
from app.modules.faq.schemas import AnswerResponse, Question
from app.modules.faq.service import AskFaq

router = APIRouter(prefix="/api", tags=["FAQ"])


@router.post("/ask")
async def ask(data: Question, request: Request) -> AnswerResponse:
    faq: AskFaq = request.app.state.faq
    try:
        return await faq.execute(data.question, data.history)
    except FaqFileError as exc:
        raise HTTPException(503, "FAQ manbasini o‘qib bo‘lmadi.") from exc
    except ModelTimedOut as exc:
        raise HTTPException(504, "Model javobi vaqtida kelmadi.") from exc
    except ModelUnavailable as exc:
        raise HTTPException(502, "Modeldan tekshirilgan javob olinmadi.") from exc
