# Codify · 33-dars: Artel servis yordamchisi

FastAPI repozitoriy ildizida, Next.js interfeysi `frontend/` papkasida. Yordamchi Artel’ning ochiq mahsulot ma’lumotlaridan tuzilgan Excel jadvalini qidiradi va javob bilan manbani qaytaradi.

## Ishga tushirish

Birinchi terminalda repozitoriy ildizidan FastAPI’ni ishga tushiring.

```text
uv sync --locked
uv run --locked uvicorn app.main:create_app --factory --port 8013
```

Ikkinchi terminalda Next.js’ni ishga tushiring.

```text
cd frontend
npm ci
npm run dev
```

[Chatni oching](http://localhost:3000) va **HD-316FN necha litr?** deb so‘rang. Javob ostida **Excel katagi**, FAQ IDsi va bosiladigan Artel manbasi chiqadi. FastAPI boshqa manzilda ishlasa, `frontend/env.example`dan `frontend/.env.local` nusxa olib `CHATBOT_API_URL`ni sozlang.

Python 3.11–3.14 va Node.js 22 yoki yangirog‘i ishlaydi. [Swagger UI](http://127.0.0.1:8013/docs)da `POST /api/ask`ga `{"question":"HD-316FN necha litr?"}` yuboring. Standart rejim [data/artel-faq.xlsx](data/artel-faq.xlsx) orqali **243 litr** va `FAQ!G6:H6` manbasini ko‘rsatadi.

## Savol kod bo‘ylab qanday o‘tadi?

1. [ChatWorkspace](frontend/src/features/chat/chat-workspace.tsx) formadan savolni oladi. [useChat](frontend/src/features/chat/use-chat.ts) xabarlar, kutish va qayta urinishni boshqaradi.
2. Brauzer `POST /api/ask`ni Next.js’ga yuboradi. [Route Handler](frontend/src/app/api/ask/route.ts) kirishni tekshiradi. [Python klienti](frontend/src/features/chat/ask-backend.ts) FastAPI’dan javob oladi va JSON shaklini tekshiradi.
3. FastAPI Excel’dagi satrni topadi. OpenRouter yoqilgan bo‘lsa, Instructor faqat nomzod IDni tanlaydi. Python matn va manbani o‘sha Excel satridan oladi.
4. [ChatLog](frontend/src/features/chat/chat-log.tsx) javobni chiqaradi. [AnswerSources](frontend/src/features/chat/answer-sources.tsx) API bergan katak, ID va havolani ko‘rsatadi.

Brauzer faqat Next.js manziliga murojaat qiladi. Excel fayli va `OPENROUTER_TOKEN` Python serverida qoladi. Suhbat tarixi sahifa xotirasida turadi. Javob berishda har savol mustaqil qidiriladi.

## Python fayllari

| Fayl | Mas’uliyat |
| --- | --- |
| [app/main.py](app/main.py) | Sozlamalarga mos adapterlarni yig‘adi va ulanishlarni ochib-yopadi. |
| [app/api.py](app/api.py) | JSONni tekshiradi, use case’ni chaqiradi va HTTP javobini tuzadi. |
| [app/application/ask.py](app/application/ask.py) | Savol → nomzod → tasdiqlangan matn oqimini boshqaradi. |
| [app/domain/catalog.py](app/domain/catalog.py) | Model kodi indeksi va kalit so‘z qidiruvi. |
| [app/adapters/excel.py](app/adapters/excel.py) | Excel saqlanganda jadvalni qayta o‘qiydi. |
| [app/adapters/openrouter.py](app/adapters/openrouter.py) | OpenRouter orqali Instructor bilan nomzod IDni tanlaydi. |
| [lab_sdk.py](lab_sdk.py) | SDK bilan matn, oqim va strukturali javob tajribalari. |

- **Excel.** `FAQ` varag‘idagi `G` ustunini tahrirlab faylni saqlang. Server navbatdagi savolda o‘zgarishni o‘qiydi. Boshqa fayl uchun `FAQ_EXCEL_PATH`ni sozlang. `B5:J5` sarlavhalarini saqlang va yangi qatorlarni 500-satrgacha kiriting.
- **Ixtiyoriy Google Sheets.** `env.example`dagi kerakli sozlamalarni `.env`ga qo‘shing. `FAQ_SOURCE=google` va `GOOGLE_SHEETS_ID`ni kiriting. `FAQ!B5:J5` sarlavhalari `data/faq.json`ning birinchi qatoriga mos bo‘lsin. Google Sheets API’ni yoqing va backendning service account’iga Viewer ruxsati bering.
- **OpenRouter va Instructor.** `LLM_MODE=openrouter`, `OPENROUTER_TOKEN` va `OPENROUTER_MODEL`ni sozlang. Instructor nomzod FAQ IDlarini tekshiradi, use case javob matnini shu satrlardan oladi.
## Tekshiruv

- Python ildizidan `uv run --locked pytest -q` va `uv run --locked ruff check app tests lab_sdk.py`. Testlar API kalitlarisiz ishlaydi.
- `frontend/` ichidan `npm run lint`, `npm run typecheck` va `npm run build`ni ketma-ket bajaring.
