# Codify · 33-dars: Artel servis yordamchisi

Loyiha [lesson33-sheets](lesson33-sheets/) papkasida. Python dasturi o‘quv FAQ jadvali bo‘yicha savolni qidiradi va javobga rasmiy manbani biriktiradi. Namuna Artel’ning ochiq mahsulot ma’lumotlaridan tuzilgan.

```text
cd lesson33-sheets
uv sync --locked --python 3.11
uv run --locked uvicorn app.main:create_app --factory --port 8013
```

[Swagger UI](http://127.0.0.1:8013/docs) ichida `POST /api/ask`ni ochib, `{"question":"HD-316FN necha litr?"}` yuboring. Standart rejim `data/faq.json`ni o‘qiydi va `REF-01` dalili bilan javob qaytaradi.

- **Jonli Google Sheets.** `env.example`dan `.env` yarating. `FAQ_SOURCE=google` va `GOOGLE_SHEETS_ID`ni yozing. `FAQ!B5:J5` sarlavhalari `data/faq.json`ning birinchi qatoriga mos bo‘lsin. Google Sheets API’ni yoqing, service account’ga Viewer ruxsati bering va kerak bo‘lsa `GOOGLE_SERVICE_ACCOUNT_FILE`ni ko‘rsating.
- **OpenRouter va Instructor.** `LLM_MODE=openrouter`, `OPENROUTER_TOKEN` va `OPENROUTER_MODEL`ni sozlang. Model Python topgan FAQ IDlarini tanlaydi. `lab_sdk.py`da `text`, `stream` va `instructor` rejimlarini sinash mumkin.
- **Tekshiruv.** `uv run --locked pytest -q` va `uv run --locked ruff check .` buyruqlarini `lesson33-sheets` ichida bajaring. Sinovlar haqiqiy API kalitlarini talab qilmaydi.
