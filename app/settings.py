from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    faq_excel_path: Path = PROJECT_ROOT / "data/artel-faq.xlsx"
    llm_mode: Literal["local", "openrouter"] = "local"
    openrouter_token: SecretStr | None = None
    openrouter_model: str = "deepseek/deepseek-v4.1-flash-1017"
    params_path: Path = PROJECT_ROOT / "profiles/catalog.json"
    frontend_origin: str = "http://localhost:3000"

    @model_validator(mode="after")
    def check_config(self) -> "Settings":
        if self.llm_mode == "openrouter":
            self.require_openrouter_token()
        return self

    def require_openrouter_token(self) -> str:
        token = self.openrouter_token.get_secret_value().strip() if self.openrouter_token else ""
        if not token:
            raise ValueError("OpenRouter rejimi uchun OPENROUTER_TOKEN kerak.")
        return token
