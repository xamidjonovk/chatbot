from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True)

    faq_source: Literal["snapshot", "google"] = "snapshot"
    google_sheets_id: str = ""
    google_service_account_file: Path | None = None
    llm_mode: Literal["local", "openrouter"] = "local"
    openrouter_token: SecretStr | None = None
    openrouter_model: str = "deepseek/deepseek-v4.1-flash-1017"
    params_path: Path = Path("profiles/catalog.json")
    frontend_origin: str = "http://localhost:3000"

    @model_validator(mode="after")
    def check_config(self) -> "Settings":
        if self.llm_mode == "openrouter" and (
            self.openrouter_token is None or not self.openrouter_token.get_secret_value().strip()
        ):
            raise ValueError("OpenRouter rejimi uchun OPENROUTER_TOKEN kerak.")
        if self.faq_source == "google" and not self.google_sheets_id.strip():
            raise ValueError("Google Sheets rejimi uchun GOOGLE_SHEETS_ID kerak.")
        return self
