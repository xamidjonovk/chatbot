import asyncio
import logging
from io import BytesIO

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction, ChatType
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BufferedInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from app.modules.bot.history import History
from app.modules.bot.pronunciation import spoken_answer
from app.modules.bot.speech import MAX_SECONDS, LocalSpeech
from app.modules.faq.service import AskFaq

logger = logging.getLogger(__name__)
MAX_VOICE_BYTES = 2 * 1024 * 1024


class LimitedBuffer(BytesIO):
    def write(self, data: bytes) -> int:
        if self.tell() + len(data) > MAX_VOICE_BYTES:
            raise ValueError("Voice message is too large")
        return super().write(data)


def create_router(
    faq: AskFaq, history: History, speech: LocalSpeech, mini_app_url: str | None = None
) -> Router:
    router = Router(name="faq_bot")
    router.message.filter(F.chat.type == ChatType.PRIVATE)
    locks = [asyncio.Lock() for _ in range(128)]

    @router.message(CommandStart())
    async def start(message: Message) -> None:
        keyboard = None
        if mini_app_url:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="Ovozli qo‘ng‘iroq", web_app=WebAppInfo(url=mini_app_url))
            ]])
        await message.answer(
            "Assalomu alaykum! Mahsulot yoki servis haqida savolingizni yozing "
            "yoki ovozli xabar yuboring. Yangi suhbat uchun /reset buyrug‘ini bosing.",
            reply_markup=keyboard,
        )

    @router.message(Command("reset"))
    async def reset(message: Message) -> None:
        async with locks[message.chat.id % len(locks)]:
            await history.clear(message.chat.id)
            await message.answer("Suhbat tarixi tozalandi. Savolingizni berishingiz mumkin.")

    @router.message(F.text | F.voice)
    async def ask(message: Message, bot: Bot) -> None:
        async with locks[message.chat.id % len(locks)]:
            try:
                if message.voice:
                    if message.voice.duration > MAX_SECONDS or (
                        message.voice.file_size and message.voice.file_size > MAX_VOICE_BYTES
                    ):
                        await message.answer("Ovozli xabar 60 soniyadan va 2 MB dan oshmasin.")
                        return
                    await bot.send_chat_action(message.chat.id, ChatAction.TYPING)
                    file = await bot.get_file(message.voice.file_id)
                    if file.file_size and file.file_size > MAX_VOICE_BYTES:
                        await message.answer("Ovozli xabar hajmi 2 MB dan oshmasin.")
                        return
                    buffer = LimitedBuffer()
                    await bot.download_file(file.file_path, destination=buffer)
                    if buffer.tell() > MAX_VOICE_BYTES:
                        await message.answer("Ovozli xabar hajmi 2 MB dan oshmasin.")
                        return
                    question = (await speech.transcribe(buffer.getvalue())).strip()
                else:
                    question = (message.text or "").strip()

                if not question or len(question) > 500:
                    await message.answer("Savol aniqlanmadi yoki 500 belgidan oshdi. Qayta urinib ko‘ring.")
                    return
                await bot.send_chat_action(message.chat.id, ChatAction.TYPING)
                result = await faq.execute(question, await history.get(message.chat.id))
                await message.answer(result.answer)
                await history.add(message.chat.id, question, result.answer)
                if message.voice:
                    await bot.send_chat_action(message.chat.id, ChatAction.RECORD_VOICE)
                    try:
                        audio = await speech.synthesize(
                            spoken_answer(result.answer, [source.model for source in result.sources])
                        )
                        await message.answer_voice(BufferedInputFile(audio, filename="javob.ogg"))
                    except Exception:
                        logger.exception("Voice synthesis or delivery failed")
                        await message.answer("Ovozli javob yaratilmadi. Javob matni yuqorida.")
            except Exception:
                logger.exception("Telegram request failed")
                await message.answer("Hozir javob berib bo‘lmadi. Iltimos, qayta urinib ko‘ring.")

    return router
