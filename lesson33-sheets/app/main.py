from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from google.auth.exceptions import GoogleAuthError
from instructor.core.exceptions import InstructorRetryException
from openai import APIError, APITimeoutError, AsyncOpenAI
from pydantic import BaseModel, ConfigDict, StringConstraints
from requests import RequestException
from starlette.concurrency import run_in_threadpool

from app.knowledge import KnowledgeBase
from app.llm import openrouter_client, select_entries, structured_client
from app.parameters import load_parameters
from app.settings import Settings
from app.sheets import SheetsReader


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Source(BaseModel):
    id: str
    model: str
    cells: str
    url: str
    section: str


class Answer(BaseModel):
    status: Literal["found", "needs_model", "not_found"]
    answer: str
    sources: list[Source]


def create_app(settings: Settings | None = None, *, sdk: AsyncOpenAI | None = None) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.parameters = load_parameters(config.params_path)
        async with AsyncExitStack() as stack:
            if config.faq_source == "google":
                reader = SheetsReader(config.google_sheets_id, config.google_service_account_file)
                stack.callback(reader.close)
                await run_in_threadpool(reader.read)
                app.state.read = reader.read
            else:
                snapshot = KnowledgeBase.from_snapshot(Path("data/faq.json"))
                app.state.read = lambda: snapshot
            if config.llm_mode == "openrouter":
                client = await stack.enter_async_context(sdk or openrouter_client(config))
                app.state.instructor = structured_client(client)
            yield

    app = FastAPI(title="Artel FAQ yordamchisi", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "faq_source": config.faq_source, "llm_mode": config.llm_mode}

    @app.post("/api/ask", response_model=Answer)
    async def ask(data: Question, request: Request) -> Answer:
        try:
            catalog = await run_in_threadpool(request.app.state.read)
        except (GoogleAuthError, RequestException, ValueError) as exc:
            raise HTTPException(503, "Google Sheets manbasini o‘qib bo‘lmadi.") from exc

        result = catalog.search(data.question)
        entries = result.candidates
        if entries and config.llm_mode == "openrouter":
            try:
                entries = await select_entries(
                    request.app.state.instructor,
                    data.question,
                    entries,
                    config.openrouter_model,
                    request.app.state.parameters,
                )
            except (TimeoutError, APITimeoutError) as exc:
                raise HTTPException(504, "Model javobi vaqtida kelmadi.") from exc
            except InstructorRetryException as exc:
                if isinstance(exc.__cause__, APITimeoutError):
                    raise HTTPException(504, "Model javobi vaqtida kelmadi.") from exc
                raise HTTPException(502, "Modeldan tekshirilgan javob olinmadi.") from exc
            except APIError as exc:
                raise HTTPException(502, "Modeldan tekshirilgan javob olinmadi.") from exc

        if result.status == "needs_model":
            return Answer(
                status="needs_model", answer="Qurilma yorlig‘idagi model kodini yozing.", sources=[]
            )
        if not entries:
            return Answer(
                status="not_found",
                answer="Bu savolga FAQ jadvalida tasdiqlangan javob topilmadi.",
                sources=[],
            )
        return Answer(
            status="found",
            answer="\n".join(entry.answer for entry in entries),
            sources=[
                Source(
                    id=entry.id,
                    model=entry.model,
                    cells=f"FAQ!G{entry.row}:H{entry.row}",
                    url=entry.source_url,
                    section=entry.section,
                )
                for entry in entries
            ],
        )

    return app
