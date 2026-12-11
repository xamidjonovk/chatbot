import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.modules.bot.handlers import create_router
from app.modules.bot.history import History
from app.modules.bot.speech import LocalSpeech
from app.modules.faq.openrouter import OpenRouterChat, load_parameters, openrouter_client
from app.modules.faq.service import AskFaq
from app.settings import PROJECT_ROOT, Settings


class BotSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )
    telegram_bot_token: SecretStr = Field(
        min_length=1, validation_alias=AliasChoices("TELEGRAM_BOT_TOKEN", "BOT_TOKEN")
    )
    telegram_history_path: Path = PROJECT_ROOT / "data/telegram-history.sqlite3"
    telegram_mini_app_url: str | None = None

    @field_validator("telegram_mini_app_url")
    @classmethod
    def require_https(cls, value: str | None) -> str | None:
        if value and not value.startswith("https://"):
            raise ValueError("Telegram Mini App uchun HTTPS manzil kerak.")
        return value


async def main() -> None:
    config = Settings()
    bot_config = BotSettings()
    speech = LocalSpeech()
    history = await History.open(PROJECT_ROOT / bot_config.telegram_history_path)
    try:
        await speech.start()
        async with openrouter_client(config.openrouter_token.get_secret_value()) as sdk:
            chat = OpenRouterChat(sdk, config.openrouter_model, load_parameters(PROJECT_ROOT / config.params_path))
            faq = AskFaq(PROJECT_ROOT / config.faq_excel_path, chat)
            dispatcher = Dispatcher()
            dispatcher.include_router(create_router(faq, history, speech, bot_config.telegram_mini_app_url))
            bot = Bot(bot_config.telegram_bot_token.get_secret_value())
            await dispatcher.start_polling(
                bot, allowed_updates=dispatcher.resolve_used_update_types(),
                tasks_concurrency_limit=32, tasks_shutdown_timeout=30,
            )
    finally:
        await speech.close()
        await history.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
