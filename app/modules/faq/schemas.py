from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

MAX_CANDIDATES = 4
AnswerStatus = Literal["found", "needs_model", "not_found"]


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    history: list["ChatTurn"] = Field(default_factory=list, max_length=10)


class ChatTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)]


class Source(BaseModel):
    id: str
    model: str
    cells: str
    url: str
    section: str


class TokenUsage(BaseModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)


class AnswerResponse(BaseModel):
    status: AnswerStatus
    answer: str
    sources: list[Source]
    usage: TokenUsage | None = None


@dataclass(frozen=True)
class FaqRow:
    id: str
    category: str
    model: str
    keywords: str
    question: str
    answer: str
    url: str
    section: str
    cells: str


# Schemas for the optional OpenRouter profiles.
OPENROUTER_FIELDS = ("top_k", "min_p", "top_a", "repetition_penalty", "reasoning")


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

    def request_options(self) -> dict[str, Any]:
        options = self.model_dump(exclude_none=True, exclude={"require_parameters"})
        extra_body = {key: options.pop(key) for key in OPENROUTER_FIELDS if key in options}
        if self.require_parameters:
            extra_body["provider"] = {"require_parameters": True}
        if extra_body:
            options["extra_body"] = extra_body
        return options
