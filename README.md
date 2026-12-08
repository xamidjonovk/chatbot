# Codify · 33-dars: Artel servis yordamchisi

Python loyihasi repozitoriy ildizida. Yordamchi Artel’ning ochiq mahsulot ma’lumotlaridan tuzilgan Excel jadvalini qidiradi va javob bilan manbani qaytaradi.

```text
uv sync --locked
uv run --locked uvicorn app.main:create_app --factory --port 8013
```

Python 3.11–3.14 ishlaydi. [Swagger UI](http://127.0.0.1:8013/docs)da `POST /api/ask`ga `{"question":"HD-316FN necha litr?"}` yuboring. Standart rejim [data/artel-faq.xlsx](data/artel-faq.xlsx) orqali **243 litr** va `FAQ!G6:H6` manbasini ko‘rsatadi.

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
- **Tekshiruv.** `uv run --locked pytest -q` va `uv run --locked ruff check app tests lab_sdk.py`. Testlar API kalitlarisiz ishlaydi.
