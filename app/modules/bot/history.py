import asyncio
from pathlib import Path

import aiosqlite

from app.modules.faq.schemas import ChatTurn


class History:
    def __init__(self, db: aiosqlite.Connection):
        self.db = db
        self.lock = asyncio.Lock()

    @classmethod
    async def open(cls, path: Path) -> "History":
        path.parent.mkdir(parents=True, exist_ok=True)
        db = await aiosqlite.connect(path)
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute(
            "CREATE TABLE IF NOT EXISTS turns ("
            "id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, "
            "question TEXT NOT NULL, answer TEXT NOT NULL)"
        )
        await db.execute("CREATE INDEX IF NOT EXISTS turns_chat ON turns(chat_id, id)")
        await db.commit()
        return cls(db)

    async def get(self, chat_id: int) -> list[ChatTurn]:
        async with self.lock, self.db.execute(
            "SELECT question, answer FROM turns WHERE chat_id = ? ORDER BY id DESC LIMIT 10",
            (chat_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        return [ChatTurn(question=question, answer=answer) for question, answer in reversed(rows)]

    async def add(self, chat_id: int, question: str, answer: str) -> None:
        async with self.lock:
            try:
                await self.db.execute(
                    "INSERT INTO turns (chat_id, question, answer) VALUES (?, ?, ?)",
                    (chat_id, question, answer),
                )
                await self.db.execute(
                    "DELETE FROM turns WHERE chat_id = ? AND id NOT IN "
                    "(SELECT id FROM turns WHERE chat_id = ? ORDER BY id DESC LIMIT 10)",
                    (chat_id, chat_id),
                )
                await self.db.commit()
            except BaseException:
                await self.db.rollback()
                raise

    async def clear(self, chat_id: int) -> None:
        async with self.lock:
            await self.db.execute("DELETE FROM turns WHERE chat_id = ?", (chat_id,))
            await self.db.commit()

    async def close(self) -> None:
        await self.db.close()
