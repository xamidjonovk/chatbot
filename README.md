# Codify · Artel katalogi va FAQ chati

Vitrina Next.js’da ishlaydi. Pastki o‘ngdagi robotchadan savol yuboring. Python Excel jadvalidagi javobni va uning manbasini qaytaradi.

## Ishga tushirish

Python 3.11–3.14, `uv` va Node.js 22+ kerak. Loyiha ildizida bajaring.

```powershell
uv run --no-project start.py
```

[Saytni oching](http://127.0.0.1:3000) va **HD-316FN necha litr?** deb so‘rang. Javobda **243 litr** va `FAQ!G6:H6` chiqadi. **Ctrl+C** ikki servisni to‘xtatadi.

## Kodni qayerdan o‘qish kerak?

| Fayl | Nima qiladi? |
| --- | --- |
| [api.py](app/modules/faq/api.py) | Chatdan savolni oladi va javobni JSON qilib qaytaradi. |
| [service.py](app/modules/faq/service.py) | Model kodi va kalit so‘zlar bo‘yicha mos FAQ satrlarini qidiradi. |
| [excel.py](app/modules/faq/excel.py) | Excelni ochadi, satrlarni tekshiradi va har bir javobning katak manzilini yozadi. |
| [schemas.py](app/modules/faq/schemas.py) | Savol, Excel satri va javobda qaysi maydonlar borligini belgilaydi. |
| [main.py](app/main.py) | FastAPI’ni ishga tushiradi va chatga Excel fayli manzilini beradi. |

Excelni o‘qishdan boshlash uchun `excel.py`dagi `read_faq()`ni oching. Keyin `service.py`dagi `execute()` va `openrouter.py`dagi `selection_messages()`ni o‘qing. So‘nggi funksiya jadval va suhbat xabarlaridan modelga yuboriladigan kontekstni tayyorlaydi.

## Excel bilan mashq

1. Fayl [data/artel-faq.xlsx](data/artel-faq.xlsx). `FAQ` varag‘ida javob `G` ustunida, havola `H` ustunida turadi.
2. Nusxa oling va `FAQ_EXCEL_PATH`da nusxa yo‘lini ko‘rsating. `G6` katagini tahrirlab saqlang.
3. Savolni qayta yuboring. Backend Excelni har safar o‘qiydi, shuning uchun yangi matn darhol keladi. Satrni ko‘chirsangiz, katak manzili ham yangilanadi.
4. **Muzlatkich necha litr?** deb so‘rab ko‘ring. Chat savolga model kodini qo‘shishni so‘raydi.

`GET /health` Excelni o‘qib bo‘lsa `200`, muammo bo‘lsa `503` qaytaradi. `GET /health/live` server HTTP so‘roviga javob bera olishini bildiradi.

## Ixtiyoriy OpenRouter mashqi

Darsni API kalitisiz boshlash uchun `LLM_MODE=local` ishlating. Bu rejim har savolni alohida kalit so‘zlar orqali qidiradi. Suhbatlashuvchi AI uchun `LLM_MODE=openrouter`, `OPENROUTER_TOKEN` va `OPENROUTER_MODEL`ni sozlang. [openrouter.py](app/modules/faq/openrouter.py) modelga Excel satrlari va oxirgi 10 ta muvaffaqiyatli savol-javobni yuboradi. Model javob va unga asos bo‘lgan satr IDlarini qaytaradi. Manba havolalari Excel’dan olinadi. Tarix sahifa xotirasida turadi va yangi suhbat boshlanganida tozalanadi.

Har bir so‘rovda kontekst qayta yig‘iladi. Avval yo‘riqnoma va Excel’dagi `FAQ!B6:J500` oralig‘idan o‘qilgan satrlarning ID, tur, model, savol va javob maydonlari beriladi. Keyin oldingi savollar `user`, javoblar `assistant` xabari sifatida qo‘shiladi. Oxirida yangi savol yuboriladi. Jadval fayli o‘zi yuborilmaydi, Python uni matnga aylantiradi. IDlar Excel’dagi manbani ko‘rsatish uchun ishlatiladi.

Hozir jadvalning barcha o‘qilgan satrlari har safar yuboriladi. Tarix 10 ta savol-javob bilan cheklangan, undan oldingi xabarlar modelga uzatilmaydi. Bu qisqartirish xulosa yaratmaydi. Jadval kattalashsa kontekst hajmi va xarajat oshadi, modelning kontekst limitiga ham sig‘masligi mumkin. RAG va kontekstni siqish keyingi darslarda qo‘shilishi mumkin.

Har bir AI javobi ostida **Token sarfi**ni oching. Kirish — so‘rovga kirgan tokenlar, model javobi — hosil qilingan tokenlar, jami esa umumiy hisob. Kontekstga yo‘riqnoma, jadval, tarix, joriy savol va Instructor qo‘shgan format ko‘rsatmalari kiradi. Modelga qarab javob tokenlariga ichki fikrlash tokenlari ham kirishi mumkin. Instructor qayta urinsa, urinishlarning tokenlari yig‘iladi. Lokal rejimda yoki provayder bu ma’lumotni qaytarmasa, token soni mavjud bo‘lmaydi.

## Tekshiruv

```powershell
uv run --locked pytest -q
uv run --locked ruff check app tests lab_sdk.py start.py
```

[test_service.py](tests/test_service.py) model kodining yozilish variantlarini tekshiradi. [test_api.py](tests/test_api.py) chat javobi, Excel o‘zgarishi, health va OpenRouter natijalarini tekshiradi.
