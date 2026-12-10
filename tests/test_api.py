import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from shutil import copyfile

import httpx
import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from app.main import create_app
from app.modules.faq.openrouter import openrouter_client
from app.modules.faq.schemas import Parameters
from app.settings import PROJECT_ROOT, Settings

EXCEL_PATH = PROJECT_ROOT / "data/artel-faq.xlsx"
QUESTION = {"question": "HD-316FN necha litr?"}
TEST_TOKEN = "test-key"

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@asynccontextmanager
async def running_client(settings: Settings, respond) -> AsyncIterator[httpx.AsyncClient]:
    sdk = openrouter_client(
        TEST_TOKEN, http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    app = create_app(settings, sdk=sdk)
    transport = httpx.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        yield client


def catalog_reply(request: httpx.Request) -> httpx.Response:
    payload = json.loads(request.content)
    evidence, _ = json.JSONDecoder().raw_decode(payload["messages"][1]["content"])
    row = next(row for row in evidence["faq_jadvali"] if row["id"] == "REF-01")
    return completion(payload["model"], row["javob"], [row["id"]])


def completion(model: str, answer: str, ids: list[str], *, usage=None) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "id": "mock",
            "object": "chat.completion",
            "created": 0,
            "model": model,
            "usage": usage,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": json.dumps({"answer": answer, "ids": ids}, ensure_ascii=False),
                    },
                }
            ],
        },
    )


@pytest.fixture
def settings():
    return Settings(_env_file=None, openrouter_token=TEST_TOKEN)


@pytest.fixture
async def client(settings):
    async with running_client(settings, catalog_reply) as test_client:
        yield test_client


@pytest.fixture
def excel_copy(tmp_path: Path) -> Path:
    path = tmp_path / "faq.xlsx"
    copyfile(EXCEL_PATH, path)
    return path


@pytest.mark.parametrize(
    "payload", [{"question": "   "}, {"question": "x" * 501}, {}, {**QUESTION, "extra": 1}]
)
async def test_question_validation(client, payload):
    response = await client.post("/api/ask", json=payload)
    assert response.status_code == 422


async def test_health_checks_excel_readiness_and_recovers(tmp_path, settings):
    path = tmp_path / "faq.xlsx"
    settings.faq_excel_path = path

    async with running_client(settings, catalog_reply) as client:
        liveness = await client.get("/health/live")
        assert liveness.status_code == 200
        assert liveness.json() == {"status": "ok"}
        health = await client.get("/health")
        assert health.status_code == 503
        assert health.json() == {"status": "not_ready", "faq_source": "excel"}
        assert health.headers["cache-control"] == "no-store"
        assert (await client.post("/api/ask", json=QUESTION)).status_code == 503

        copyfile(EXCEL_PATH, path)
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "faq_source": "excel"}
        assert (await client.post("/api/ask", json=QUESTION)).status_code == 200


async def test_excel_save_updates_answer_and_reference_without_restart(excel_copy, settings):
    settings.faq_excel_path = excel_copy
    updated = "HD 316FN sig‘imi 243 litr. Mahsulot Eco-Frost tizimiga ega."

    async with running_client(settings, catalog_reply) as client:
        original = (await client.post("/api/ask", json=QUESTION)).json()
        assert original["sources"][0]["cells"] == "FAQ!G6:H6"

        workbook = load_workbook(excel_copy)
        sheet = workbook["FAQ"]
        sheet.insert_rows(6, amount=2)
        sheet["G8"] = updated
        edited = excel_copy.with_name("edited.xlsx")
        workbook.save(edited)
        workbook.close()
        edited.replace(excel_copy)

        response = await client.post("/api/ask", json=QUESTION)
        assert response.status_code == 200, response.text
        assert response.json()["answer"] == updated
        assert response.json()["sources"] == [{**original["sources"][0], "cells": "FAQ!G8:H8"}]

        excel_copy.write_bytes(b"temporarily incomplete save")
        assert (await client.get("/health")).status_code == 503
        assert (await client.post("/api/ask", json=QUESTION)).status_code == 503
        copyfile(EXCEL_PATH, excel_copy)
        assert (await client.post("/api/ask", json=QUESTION)).json() == original


async def test_instructor_retries_invalid_id_and_answer_comes_from_the_catalog(settings):
    requests = []

    def respond(request):
        payload = json.loads(request.content)
        requests.append(payload)
        assert request.url.path == "/api/v1/chat/completions"
        assert request.headers["Authorization"] == f"Bearer {TEST_TOKEN}"
        if len(requests) == 1:
            # Instructor appends formatting instructions after our evidence.
            evidence, _ = json.JSONDecoder().raw_decode(payload["messages"][1]["content"])
            assert any(item["id"] == "REF-01" for item in evidence["faq_jadvali"])
        entry_id = "other-row" if len(requests) == 1 else "REF-01"
        return completion(
            payload["model"],
            "243 litr",
            [entry_id],
            usage={"prompt_tokens": 120, "completion_tokens": 30, "total_tokens": 150},
        )

    async with running_client(settings, respond) as client:
        assert (await client.get("/health")).status_code == 200
        assert not requests

        result = await client.post("/api/ask", json=QUESTION)
        assert result.status_code == 200, result.text
        assert result.json()["sources"][0]["cells"] == "FAQ!G6:H6"
        assert "243 litr" in result.json()["answer"]
        assert result.json()["usage"] == {
            "input_tokens": 240,
            "output_tokens": 60,
            "total_tokens": 300,
        }
        assert len(requests) == 2


@pytest.mark.parametrize(("failure", "status"), [(429, 502), ("timeout", 504)])
async def test_upstream_network_failures_are_not_retried(failure, status, settings):
    attempts = []

    def respond(request):
        attempts.append(request)
        if failure == "timeout":
            raise httpx.ReadTimeout("private provider error", request=request)
        return httpx.Response(429, json={"error": {"message": "private provider error"}})

    async with running_client(settings, respond) as client:
        response = await client.post("/api/ask", json=QUESTION)
        assert response.status_code == status, response.text
        assert "private provider error" not in response.text
        assert len(attempts) == 1


async def test_model_receives_conversation_and_excel_rows(settings):
    requests = []

    def respond(request):
        payload = json.loads(request.content)
        evidence, _ = json.JSONDecoder().raw_decode(payload["messages"][1]["content"])
        requests.append((evidence, payload["messages"]))
        return completion(payload["model"], "Shivaki 6403-E modeli mavjud.", ["RNG-01"])

    history = [{"question": "Shivaki gaz plitasi haqida ma’lumot ber", "answer": "Qaysi model?"}]
    async with running_client(settings, respond) as client:
        response = await client.post(
            "/api/ask", json={"question": "Qanaqa modellar bor?", "history": history}
        )
        assert response.status_code == 200
        assert response.json()["sources"][0]["id"] == "RNG-01"
        assert response.json()["usage"] is None
        evidence, messages = requests[0]
        assert any(row["id"] == "RNG-01" for row in evidence["faq_jadvali"])
        # Instructor may combine adjacent user messages before sending them.
        assert history[0]["question"] in messages[1]["content"]
        assert messages[2] == {"role": "assistant", "content": history[0]["answer"]}
        assert messages[-1]["role"] == "user"
        assert "Qanaqa modellar bor?" in messages[-1]["content"]


def test_profile_passes_provider_extensions_separately():
    profile = Parameters(
        temperature=0.3, top_k=20, reasoning={"effort": "low"}, require_parameters=True
    )
    assert profile.request_options() == {
        "temperature": 0.3,
        "extra_body": {
            "top_k": 20,
            "reasoning": {"effort": "low"},
            "provider": {"require_parameters": True},
        },
    }
    with pytest.raises(ValidationError):
        Parameters(max_tokens=32, max_completion_tokens=64)
