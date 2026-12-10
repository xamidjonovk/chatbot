import asyncio
from pathlib import Path

from app.modules.faq.excel import read_faq
from app.modules.faq.openrouter import OpenRouterChat
from app.modules.faq.schemas import AnswerResponse, ChatTurn, Source


class AskFaq:
    def __init__(self, excel_path: Path, chat: OpenRouterChat):
        self.excel_path = excel_path
        self.chat = chat

    async def execute(self, question: str, history: list[ChatTurn]) -> AnswerResponse:
        rows = await asyncio.to_thread(read_faq, self.excel_path)
        reply, usage = await self.chat.answer(question, rows, history)

        rows_by_id = {row.id: row for row in rows}
        cited_rows = [rows_by_id[entry_id] for entry_id in reply.ids]
        return AnswerResponse(
            status="found" if cited_rows else "not_found",
            answer=reply.answer,
            sources=[
                Source(id=row.id, model=row.model, cells=row.cells, url=row.url, section=row.section)
                for row in cited_rows
            ],
            usage=usage,
        )
