import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

pytest.importorskip("aiogram")
pytest.importorskip("aiosqlite")

from app.modules.bot.handlers import create_router
from app.modules.bot.history import History
from app.modules.bot.pronunciation import spoken_answer
from app.modules.faq.schemas import AnswerResponse, Source

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_history_survives_restart_and_is_isolated(tmp_path):
    path = tmp_path / "history.sqlite3"
    history = await History.open(path)
    for number in range(12):
        await history.add(1, f"savol {number}", f"javob {number}")
    await history.add(2, "boshqa savol", "boshqa javob")
    await history.close()
    history = await History.open(path)
    try:
        assert [turn.question for turn in await history.get(1)] == [
            f"savol {number}" for number in range(2, 12)
        ]
        await history.clear(1)
        assert await history.get(1) == []
        assert (await history.get(2))[0].question == "boshqa savol"
    finally:
        await history.close()


async def test_voice_reply_uses_faq_history_and_returns_ogg(tmp_path):
    history = await History.open(tmp_path / "history.sqlite3")
    source = Source(id="1", model="TC100P", cells="FAQ!G6:H6", url="https://example.com", section="Kir")
    faq = SimpleNamespace(execute=AsyncMock(return_value=AnswerResponse(
        status="found", answer="TC100P 10 kg.", sources=[source],
    )))
    speech = SimpleNamespace(transcribe=AsyncMock(return_value="Qancha sig‘adi?"), synthesize=AsyncMock(return_value=b"OggS"))
    router = create_router(faq, history, speech)
    ask = next(handler.callback for handler in router.message.handlers if handler.callback.__name__ == "ask")
    message = SimpleNamespace(
        chat=SimpleNamespace(id=1), voice=SimpleNamespace(duration=3, file_size=5, file_id="voice"),
        answer=AsyncMock(), answer_voice=AsyncMock(), text=None,
    )

    async def download(_path, destination):
        destination.write(b"audio")

    bot = SimpleNamespace(
        send_chat_action=AsyncMock(),
        get_file=AsyncMock(return_value=SimpleNamespace(file_size=5, file_path="test")),
        download_file=download,
    )
    try:
        await ask(message, bot)
        faq.execute.assert_awaited_once_with("Qancha sig‘adi?", [])
        speech.synthesize.assert_awaited_once_with("te se bir nol nol pe 10 kg.")
        message.answer.assert_awaited_once_with("TC100P 10 kg.")
        message.answer_voice.assert_awaited_once()
        assert (await history.get(1))[0].question == "Qancha sig‘adi?"
        assert spoken_answer("Narx 10 so‘m", ["TC100P"]) == "Narx 10 so‘m"
    finally:
        await history.close()


async def test_concurrent_histories_are_not_mixed(tmp_path):
    history = await History.open(tmp_path / "history.sqlite3")
    try:
        await asyncio.gather(*(history.add(chat, f"q{chat}", f"a{chat}") for chat in range(20)))
        for chat in range(20):
            assert (await history.get(chat))[0].answer == f"a{chat}"
    finally:
        await history.close()


async def test_aiogram_routes_text_and_reset(tmp_path):
    from aiogram import Bot, Dispatcher
    from aiogram.client.session.base import BaseSession
    from aiogram.types import Update

    class Session(BaseSession):
        def __init__(self):
            super().__init__()
            self.sent = []

        async def make_request(self, bot, method, timeout=None):
            self.sent.append(method)
            return True

        async def close(self):
            pass

        async def stream_content(self, *args, **kwargs):
            yield b""

    history = await History.open(tmp_path / "history.sqlite3")
    faq = SimpleNamespace(execute=AsyncMock(return_value=AnswerResponse(
        status="found", answer="243 litr.", sources=[],
    )))
    session = Session()
    bot = Bot("123456:TEST_TOKEN", session=session)
    dispatcher = Dispatcher()
    dispatcher.include_router(create_router(faq, history, SimpleNamespace()))

    async def send_update(update_id, text):
        update = Update.model_validate({
            "update_id": update_id,
            "message": {
                "message_id": update_id, "date": 1,
                "chat": {"id": 42, "type": "private"},
                "from": {"id": 42, "is_bot": False, "first_name": "Tester"},
                "text": text,
            },
        })
        await dispatcher.feed_update(bot, update)

    try:
        await send_update(1, "Necha litr?")
        faq.execute.assert_awaited_once_with("Necha litr?", [])
        assert (await history.get(42))[0].answer == "243 litr."
        assert any(getattr(method, "text", None) == "243 litr." for method in session.sent)
        await send_update(2, "/reset")
        assert await history.get(42) == []
    finally:
        await history.close()
        await session.close()
