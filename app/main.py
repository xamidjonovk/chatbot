from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI

from app.adapters.catalog_rows import SnapshotCatalog
from app.adapters.excel import ExcelCatalog
from app.adapters.openrouter import OpenRouterSelector, openrouter_client
from app.adapters.parameters import load_parameters
from app.adapters.sheets import SheetsCatalog
from app.api import router
from app.application.ask import AskFaq, CatalogSource
from app.settings import PROJECT_ROOT, Settings


def create_app(settings: Settings | None = None, *, sdk: AsyncOpenAI | None = None) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with AsyncExitStack() as stack:
            source: CatalogSource
            if config.faq_source == "google":
                reader = SheetsCatalog(config.google_sheets_id, config.google_service_account_file)
                stack.push_async_callback(reader.close)
                await reader.get()
                source = reader
            elif config.faq_source == "excel":
                source = ExcelCatalog(PROJECT_ROOT / config.faq_excel_path)
            else:
                source = SnapshotCatalog(PROJECT_ROOT / "data/faq.json")

            selector = None
            if config.llm_mode == "openrouter":
                assert config.openrouter_token is not None  # Settings validated the live mode.
                client = sdk or openrouter_client(config.openrouter_token.get_secret_value())
                await stack.enter_async_context(client)
                selector = OpenRouterSelector(
                    client, config.openrouter_model, load_parameters(config.params_path)
                )

            app.state.ask_faq = AskFaq(source, selector)
            app.state.health = {
                "status": "ok",
                "faq_source": config.faq_source,
                "llm_mode": config.llm_mode,
            }
            yield

    app = FastAPI(title="Artel FAQ yordamchisi", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)
    return app
