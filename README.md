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

Excelni o‘qishdan boshlash uchun `excel.py`dagi `read_faq()`ni oching. Keyin `service.py`dagi `find_answers()`ni o‘qing. U model kodi bo‘yicha satrlarni ajratadi va savolga eng mos kalit so‘zlar bor satrlarni qaytaradi.

## Excel bilan mashq

1. Fayl [data/artel-faq.xlsx](data/artel-faq.xlsx). `FAQ` varag‘ida javob `G` ustunida, havola `H` ustunida turadi.
2. Nusxa oling va `FAQ_EXCEL_PATH`da nusxa yo‘lini ko‘rsating. `G6` katagini tahrirlab saqlang.
3. Savolni qayta yuboring. Backend Excelni har safar o‘qiydi, shuning uchun yangi matn darhol keladi. Satrni ko‘chirsangiz, katak manzili ham yangilanadi.
4. **Muzlatkich necha litr?** deb so‘rab ko‘ring. Chat savolga model kodini qo‘shishni so‘raydi.

`GET /health` Excelni o‘qib bo‘lsa `200`, muammo bo‘lsa `503` qaytaradi. `GET /health/live` server HTTP so‘roviga javob bera olishini bildiradi.

## Ixtiyoriy OpenRouter mashqi

Darsni API kalitisiz boshlash uchun `LLM_MODE=local` ishlating. OpenRouter mashqi uchun [env.example](env.example)dagi `LLM_MODE=openrouter`, `OPENROUTER_TOKEN` va `OPENROUTER_MODEL`ni sozlang. [openrouter.py](app/modules/faq/openrouter.py) Excel qidiruvidan chiqqan nomzodlar orasidan ID tanlatadi. Model sozlamalari sxemasi `schemas.py` oxirida. [lab_sdk.py](lab_sdk.py) bilan matn, oqim va strukturali javobni alohida mashq qilish mumkin.

## Tekshiruv

```powershell
uv run --locked pytest -q
uv run --locked ruff check app tests lab_sdk.py start.py
```

[test_service.py](tests/test_service.py) model kodining yozilish variantlarini tekshiradi. [test_api.py](tests/test_api.py) chat javobi, Excel o‘zgarishi, health va OpenRouter natijalarini tekshiradi.
