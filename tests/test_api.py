import asyncio
import json
from contextlib import asynccontextmanager

import httpx
import pytest
from pydantic import ValidationError

from app.adapters.openrouter import openrouter_client
from app.adapters.parameters import Parameters
from app.main import create_app
from app.settings import Settings


@asynccontextmanager
async def asgi_client(app):
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        yield client


@pytest.mark.parametrize(
    ("question", "status", "entry", "text"),
    [
        ("HD-316FN necha litr?", "found", "REF-01", "243 litr"),
        ("HD276FN necha litr?", "found", "REF-02", "212 litr"),
        ("TC100P siqish taymeri qancha?", "found", "WAS-01", "5 daqiqa"),
        ("C2600 HEPA filtr bormi?", "found", "VAC-02", "HEPA"),
        ("Artel servis telefon raqami", "found", "SVC-01", "148-88-88"),
        ("Muzlatgich necha litr?", "needs_model", None, "model kodini"),
        ("XYZ-999 necha litr?", "not_found", None, "topilmadi"),
        ("HD-316FN E22 xato kodi", "not_found", None, "topilmadi"),
    ],
)
def test_local_answers(question, status, entry, text):
    async def run():
        async with asgi_client(create_app(Settings(_env_file=None))) as client:
            response = await client.post("/api/ask", json={"question": question})
            assert response.status_code == 200, response.text
            data = response.json()
            assert data["status"] == status
            assert text in data["answer"]
            assert [item["id"] for item in data["sources"]] == ([entry] if entry else [])
            if entry:
                assert data["sources"][0]["url"].startswith("https://")
            invalid = await client.post("/api/ask", json={"question": "   "})
            assert invalid.status_code == 422

    asyncio.run(run())


def test_instructor_retries_invalid_id_and_answer_comes_from_the_catalog():
    requests = []

    def respond(request):
        payload = json.loads(request.content)
        requests.append(payload)
        assert request.url.path == "/api/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        if len(requests) == 1:
            assert "REF-01" in payload["messages"][-1]["content"]
            assert "REF-02" not in payload["messages"][-1]["content"]
        content = '{"ids":["other-row"]}' if len(requests) == 1 else '{"ids":["REF-01"]}'
        return httpx.Response(
            200,
            json={
                "id": "mock",
                "object": "chat.completion",
                "created": 0,
                "model": payload["model"],
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": content},
                    }
                ],
            },
        )

    async def run():
        config = Settings(_env_file=None, llm_mode="openrouter", openrouter_token="test-key")
        sdk = openrouter_client(
            "test-key", http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
        )
        async with asgi_client(create_app(config, sdk=sdk)) as client:
            result = await client.post("/api/ask", json={"question": "HD 316FN hajmi qancha?"})
            assert result.status_code == 200, result.text
            assert result.json()["sources"][0]["cells"] == "FAQ!G6:H6"
            assert "243 litr" in result.json()["answer"]
            missing = await client.post("/api/ask", json={"question": "XYZ-999 hajmi qancha?"})
            assert missing.json()["status"] == "not_found"
            assert len(requests) == 2

    asyncio.run(run())


@pytest.mark.parametrize(("failure", "status"), [(429, 502), ("timeout", 504)])
def test_upstream_network_failures_are_not_retried(failure, status):
    attempts = []

    def respond(request):
        attempts.append(request)
        if failure == "timeout":
            raise httpx.ReadTimeout("private provider error", request=request)
        return httpx.Response(429, json={"error": {"message": "private provider error"}})

    async def run():
        config = Settings(_env_file=None, llm_mode="openrouter", openrouter_token="test-key")
        sdk = openrouter_client(
            "test-key", http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
        )
        async with asgi_client(create_app(config, sdk=sdk)) as client:
            result = await client.post("/api/ask", json={"question": "HD 316FN hajmi qancha?"})
            assert result.status_code == status, result.text
            assert "private provider error" not in result.text
            assert len(attempts) == 1

    asyncio.run(run())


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


def test_excel_save_updates_answer_without_restart(tmp_path):
    from shutil import copyfile

    from openpyxl import load_workbook

    from app.settings import PROJECT_ROOT

    path = tmp_path / "faq.xlsx"
    original = PROJECT_ROOT / "data/artel-faq.xlsx"
    copyfile(original, path)
    question = {"question": "HD-316FN necha litr?"}
    updated = "HD 316FN sig‘imi 243 litr. Mahsulot Eco-Frost tizimiga ega."

    async def run():
        settings = Settings(_env_file=None, faq_source="excel", faq_excel_path=path)
        async with asgi_client(create_app(settings)) as client:
            before = (await client.post("/api/ask", json=question)).json()
            book = load_workbook(path)
            book["FAQ"]["G6"] = updated
            edited = tmp_path / "edited.xlsx"
            book.save(edited)
            book.close()
            edited.replace(path)
            after = (await client.post("/api/ask", json=question)).json()
            assert after["answer"] == updated
            assert after["sources"] == before["sources"]
            assert after["sources"][0]["cells"] == "FAQ!G6:H6"

            path.write_bytes(b"temporarily incomplete save")
            unavailable = await client.post("/api/ask", json=question)
            assert unavailable.status_code == 503
            copyfile(original, path)
            assert (await client.post("/api/ask", json=question)).json() == before

    asyncio.run(run())
