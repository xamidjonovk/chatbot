import asyncio
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI

from app.modules.faq.api import router
from app.modules.faq.excel import FaqFileError, read_faq
from app.modules.faq.openrouter import OpenRouterSelector, load_parameters, openrouter_client
from app.modules.faq.service import AskFaq
from app.settings import PROJECT_ROOT, Settings


def create_app(settings: Settings | None = None, *, sdk: AsyncOpenAI | None = None) -> FastAPI:
    config = settings or Settings()
    excel_path = PROJECT_ROOT / config.faq_excel_path

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with AsyncExitStack() as resources:
            selector = None
            if config.llm_mode == "openrouter":
                parameters = load_parameters(PROJECT_ROOT / config.params_path)
                sdk_client = sdk or openrouter_client(config.require_openrouter_token())
                client = await resources.enter_async_context(sdk_client)
                selector = OpenRouterSelector(client, config.openrouter_model, parameters)
            app.state.faq = AskFaq(excel_path, selector)
            yield

    app = FastAPI(title="Artel FAQ yordamchisi", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)

    @app.get("/health/live", tags=["Health"])
    async def liveness() -> dict[str, str]:
        return {"status": "ok"}

    @app.get(
        "/health",
        tags=["Health"],
        responses={503: {"description": "FAQ manbasi vaqtincha mavjud emas."}},
    )
    async def readiness(response: Response) -> dict[str, str]:
        response.headers["Cache-Control"] = "no-store"
        readiness_status = "ok"
        try:
            await asyncio.to_thread(read_faq, excel_path)
        except FaqFileError:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            readiness_status = "not_ready"
        return {
            "status": readiness_status,
            "faq_source": "excel",
            "llm_mode": config.llm_mode,
        }

    return app
