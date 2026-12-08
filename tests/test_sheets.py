import asyncio
import json
from threading import Event

import pytest
from requests import ConnectionError

from app.adapters import sheets
from app.application.ask import CatalogUnavailable
from app.settings import PROJECT_ROOT


@pytest.fixture
def source_data():
    return json.loads((PROJECT_ROOT / "data/faq.json").read_text(encoding="utf-8"))


def test_concurrent_requests_share_one_refresh_even_after_a_waiter_leaves(monkeypatch, source_data):
    started, unblock = Event(), Event()
    calls = []
    now = [0.0]

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"values": source_data}

    class Session:
        def get(self, url, **kwargs):
            calls.append(url)
            assert "%27FAQ%27%21B5%3AJ500" in url
            assert kwargs["timeout"] == (3, 8)
            started.set()
            assert unblock.wait(3)
            return Response()

        def close(self):
            pass

    monkeypatch.setattr(sheets.google.auth, "default", lambda **kwargs: (None, None))
    monkeypatch.setattr(sheets, "AuthorizedSession", lambda *args, **kwargs: Session())
    monkeypatch.setattr(sheets, "monotonic", lambda: now[0])

    async def run():
        reader = sheets.SheetsCatalog("demo")
        try:
            first = asyncio.create_task(reader.get())
            assert await asyncio.to_thread(started.wait, 2)
            others = [asyncio.create_task(reader.get()) for _ in range(20)]
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            unblock.set()
            snapshots = await asyncio.gather(*others)
            assert len(calls) == 1
            assert all(item is snapshots[0] for item in snapshots)
            assert await reader.get() is snapshots[0]
            assert len(calls) == 1

            now[0] += 61
            source_data[1][5] = "Yangilangan FAQ matni."
            latest = await reader.get()
            assert (
                latest.search("HD 316FN sig‘imi").candidates[0].answer == "Yangilangan FAQ matni."
            )
            assert len(calls) == 2
        finally:
            unblock.set()
            await reader.close()

    asyncio.run(run())


def test_failed_refresh_has_a_cooldown_and_can_recover(monkeypatch, source_data):
    attempts = []
    now = [0.0]

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"values": source_data}

    class Session:
        def get(self, *args, **kwargs):
            attempts.append(True)
            if len(attempts) == 1:
                raise ConnectionError("offline")
            return Response()

        def close(self):
            pass

    monkeypatch.setattr(sheets.google.auth, "default", lambda **kwargs: (None, None))
    monkeypatch.setattr(sheets, "AuthorizedSession", lambda *args, **kwargs: Session())
    monkeypatch.setattr(sheets, "monotonic", lambda: now[0])

    async def run():
        reader = sheets.SheetsCatalog("demo")
        try:
            for _ in range(3):
                with pytest.raises(CatalogUnavailable):
                    await reader.get()
            assert len(attempts) == 1
            now[0] += 6
            assert (await reader.get()).search("C2600 HEPA filtr").status == "found"
            assert len(attempts) == 2
        finally:
            await reader.close()

    asyncio.run(run())
