from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Reasoning(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effort: Literal["none", "minimal", "low", "medium", "high", "xhigh"] | None = None
    max_tokens: int | None = Field(None, gt=0)
    exclude: bool | None = None
    enabled: bool | None = None

    @model_validator(mode="after")
    def one_budget(self) -> "Reasoning":
        if self.effort is not None and self.max_tokens is not None:
            raise ValueError("Reasoning uchun effort yoki max_tokens tanlang.")
        return self


class Parameters(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    temperature: float | None = Field(None, ge=0, le=2)
    top_p: float | None = Field(None, ge=0, le=1)
    top_k: int | None = Field(None, ge=0)
    min_p: float | None = Field(None, ge=0, le=1)
    top_a: float | None = Field(None, ge=0, le=1)
    presence_penalty: float | None = Field(None, ge=-2, le=2)
    frequency_penalty: float | None = Field(None, ge=-2, le=2)
    repetition_penalty: float | None = Field(None, gt=0, le=2)
    max_completion_tokens: int | None = Field(None, gt=0)
    max_tokens: int | None = Field(None, gt=0)
    seed: int | None = None
    stop: str | list[str] | None = None
    logit_bias: dict[str, float] | None = None
    logprobs: bool | None = None
    top_logprobs: int | None = Field(None, ge=0, le=20)
    reasoning: Reasoning | None = None
    verbosity: Literal["low", "medium", "high"] | None = None
    require_parameters: bool = False

    @model_validator(mode="after")
    def compatible_fields(self) -> "Parameters":
        if self.max_tokens is not None and self.max_completion_tokens is not None:
            raise ValueError("Faqat bitta chiqish token limitini tanlang.")
        if self.top_logprobs is not None and self.logprobs is not True:
            raise ValueError("top_logprobs uchun logprobs=true bo‘lishi kerak.")
        return self

    def request_options(self) -> dict:
        standard = {
            "temperature",
            "top_p",
            "presence_penalty",
            "frequency_penalty",
            "seed",
            "max_completion_tokens",
            "max_tokens",
            "stop",
            "logit_bias",
            "logprobs",
            "top_logprobs",
            "verbosity",
        }
        selected = self.model_dump(exclude_none=True, exclude={"require_parameters"})
        kwargs = {key: value for key, value in selected.items() if key in standard}
        extras = {key: value for key, value in selected.items() if key not in standard}
        if self.require_parameters:
            extras["provider"] = {"require_parameters": True}
        if extras:
            kwargs["extra_body"] = extras
        return kwargs


def load_parameters(path: Path) -> Parameters:
    return Parameters.model_validate_json(path.read_text(encoding="utf-8-sig"))
