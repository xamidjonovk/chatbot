import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.llm import openrouter_client
from app.main import create_app
from app.parameters import Parameters
from app.settings import Settings
from app.sheets import SheetsReader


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
    with TestClient(create_app(Settings(_env_file=None))) as client:
        result = client.post("/api/ask", json={"question": question})
        assert result.status_code == 200, result.text
        data = result.json()
        assert data["status"] == status
        assert text in data["answer"]
        if entry:
            assert [item["id"] for item in data["sources"]] == [entry]
            assert data["sources"][0]["url"].startswith("https://")
        else:
            assert not data["sources"]
        assert client.post("/api/ask", json={"question": "   "}).status_code == 422


def test_instructor_retries_unknown_reference_and_preserves_source_text():
    calls = []

    def responder(request):
        payload = json.loads(request.content)
        calls.append(payload)
        assert request.url.path == "/api/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        if len(calls) == 1:
            assert "REF-01" in payload["messages"][-1]["content"]
            assert "REF-02" not in payload["messages"][-1]["content"]
        output = '{"ids":["other-row"]}' if len(calls) == 1 else '{"ids":["REF-01"]}'
        return httpx.Response(
            200,
            json={
                "id": "mock-test",
                "object": "chat.completion",
                "created": 0,
                "model": payload["model"],
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": output},
                    }
                ],
            },
        )

    config = Settings(_env_file=None, llm_mode="openrouter", openrouter_token="test-key")
    sdk = openrouter_client(
        config, http_client=httpx.AsyncClient(transport=httpx.MockTransport(responder))
    )
    with TestClient(create_app(config, sdk=sdk)) as client:
        result = client.post("/api/ask", json={"question": "HD 316FN hajmi qancha?"})
        assert result.status_code == 200, result.text
        assert result.json()["sources"][0]["cells"] == "FAQ!G6:H6"
        assert "243 litr" in result.json()["answer"]
        assert len(calls) == 2
        assert (
            client.post("/api/ask", json={"question": "XYZ-999 hajmi qancha?"}).json()["status"]
            == "not_found"
        )
        assert len(calls) == 2


def test_profile_routes_sdk_kwargs_and_openrouter_extras():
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


def test_sheets_adapter_reuses_cache_then_takes_changed_values(monkeypatch):
    values = json.loads(Path("data/faq.json").read_text(encoding="utf-8"))
    requests = []

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"values": values}

    class Session:
        def get(self, url, **kwargs):
            requests.append(url)
            assert "%27FAQ%27%21B5%3AJ500" in url
            assert kwargs["timeout"] == 8
            return Response()

        def close(self):
            pass

    monkeypatch.setattr("app.sheets.google.auth.default", lambda **kwargs: (None, None))
    monkeypatch.setattr("app.sheets.AuthorizedSession", lambda _: Session())
    monkeypatch.setattr("app.sheets.monotonic", lambda: 0)
    reader = SheetsReader("demo")
    try:
        first = reader.read()
        assert reader.read() is first
        assert len(requests) == 1
        values[1][5] = "Yangilangan FAQ matni."
        monkeypatch.setattr("app.sheets.monotonic", lambda: 61)
        refreshed = reader.read().search("HD 316FN sig‘imi").candidates[0]
        assert refreshed.answer == "Yangilangan FAQ matni."
        assert len(requests) == 2
    finally:
        reader.close()
