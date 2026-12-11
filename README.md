# Codify · Artel katalogi va FAQ chati

Vitrina Next.js’da ishlaydi. Pastki o‘ngdagi robotcha chatni ochadi. FastAPI Excel’dagi ma’lumotni modelga yuboradi va javob bilan birga manbalarni qaytaradi.

## Ishga tushirish

Python 3.11–3.14, `uv` va Node.js 22+ kerak. `env.example` faylidan `.env` nusxasini yarating va `OPENROUTER_TOKEN` qiymatini kiriting. So‘ng loyiha ildizida ishga tushiring.

```powershell
uv run --no-project start.py
```

[Saytni oching](http://127.0.0.1:3000) va **HD-316FN necha litr?** deb so‘rang. Javobda **243 litr** va `FAQ!G6:H6` chiqadi. **Ctrl+C** ikki servisni to‘xtatadi.

## Ovozli savol va qo‘ng‘iroq

- **Ovozli savol.** Chatda mikrofonni bosing, ruxsat bering va «Tinglanmoqda…» chiqqach gapiring. Yozuvni tugatish tugmasi savolni yuboradi. Javob matni chatda chiqadi va ovozda ijro etiladi.
- **Qo‘ng‘iroq.** Chatdagi **Ovozli qo‘ng‘iroq** tugmasini bosing. Alohida panelda taymer va suhbatning joriy holati ko‘rinadi. Gap tugagach savol avtomatik yuboriladi, javob tugagach mikrofon yana tinglaydi. Qizil tugma qo‘ng‘iroqni tugatadi.

Chrome yoki Edge’da `localhost` yoki HTTPS orqali oching. Model va ishchi fayllar [frontend/speech-assets](frontend/speech-assets/README.md) papkasida, STT va TTS alohida kataloglarga joylangan. Boshqa mos papkani ishlatish uchun `frontend/.env.local` faylida `LOCAL_SPEECH_WEB_DIR`ga uning to‘liq yo‘lini yozing.

Next.js model fayllarini brauzerga uzatadi. O‘zbekcha nutqni TinyASR va Silero VAD taniydi. Gapiring Edge v2 INT8 Web Worker’da javob audiosini yaratadi, tayyor bo‘laklar ketma-ket ijro etiladi. Modellar ovozli rejimda yuklanib, sahifa davomida qayta ishlatiladi. FastAPI FAQ uchun savol matni va suhbat tarixini oladi. Mikrofon audiosi brauzerda qoladi.

Talaffuz qoidasi katalog va FAQ manbalaridagi model kodlarini TTS uchun harfma-harf va raqamma-raqam o‘qiladigan matnga aylantiradi. Masalan, `TC100P` ovozda «te se bir nol nol pe» bo‘ladi va chat matnida `TC100P` shaklida qoladi.

Gapiring by Gapi, an adaptation of Kyutai Pocket TTS, CC BY 4.0. [Gapiring litsenziyasi](frontend/speech-assets/assets/tts/LICENSE) · [TinyASR litsenziyasi](frontend/speech-assets/LICENSE-tinyasr.txt)

## Telegram bot

Bot shaxsiy chatda matnli savolga matn, ovozli savolga matn va ovozli javob qaytaradi. `OPENROUTER_TOKEN` bilan birga `.env` faylida `TELEGRAM_BOT_TOKEN`ni kiriting. Node.js 22+, `uv` va PATH orqali `ffmpeg` kerak. Loyiha ildizida ishga tushiring.

```powershell
uv run --locked --extra bot python -m app.modules.bot
```

Bot long polling bilan ishlaydi. Token boshqa polling jarayonida ishlatilmasligi kerak. `/reset` shaxsiy suhbat tarixini tozalaydi. Har bir chatning oxirgi 10 ta savol-javobi `data/telegram-history.sqlite3` faylida saqlanadi. Ovozli xabar 60 soniya va 2 MB bilan cheklangan. Fayl yo‘lini `TELEGRAM_HISTORY_PATH` bilan o‘zgartirish mumkin.

Ovoz Telegram va bot serveri orqali o‘tadi. Serverda mavjud TinyASR WASM va Gapiring Edge v2 fayllari ishlatiladi. Bir vaqtning o‘zida STT va TTS ishlari navbatga qo‘yiladi. FAQ javobi OpenRouter orqali yaratiladi. Bu bot ovozli xabarlar bilan muloqot qiladi.

Sayt HTTPS orqali nashr qilingan bo‘lsa, uning manzilini `TELEGRAM_MINI_APP_URL`ga yozish `/start` xabariga saytni ochadigan **Ovozli qo‘ng‘iroq** tugmasini qo‘shadi. Qo‘ng‘iroq saytning Mini App ko‘rinishida ishlaydi va mikrofon ruxsati hamda qurilma imkoniyatlariga bog‘liq. Mini App’dagi chat tarixi Telegram bot tarixidan alohida.

## Kodni qayerdan o‘qish kerak?

| Fayl | Nima qiladi? |
| --- | --- |
| [api.py](app/modules/faq/api.py) | Chatdan savolni oladi va javobni JSON qilib qaytaradi. |
| [service.py](app/modules/faq/service.py) | Jadvalni o‘qiydi, modeldan javob oladi va unga Excel manbalarini biriktiradi. |
| [excel.py](app/modules/faq/excel.py) | Excelni ochadi, satrlarni tekshiradi va har bir javobning katak manzilini yozadi. |
| [schemas.py](app/modules/faq/schemas.py) | Savol, Excel satri va javobda qaysi maydonlar borligini belgilaydi. |
| [openrouter.py](app/modules/faq/openrouter.py) | Modelga yuboriladigan xabarlarni yig‘adi, javob IDlarini tekshiradi va token hisobini oladi. |
| [main.py](app/main.py) | FastAPI, OpenRouter klienti va FAQ xizmatini ulaydi. |
| [voice-conversation.ts](frontend/src/features/speech/voice-conversation.ts) | Nutqni tanish, FAQ javobi va ovoz sintezi navbatini boshqaradi. |
| [spoken-answer.ts](frontend/src/features/speech/spoken-answer.ts) | Model kodlari uchun TTS talaffuzini tayyorlaydi. |
| [bot](app/modules/bot/__main__.py) | Telegram xabarlari, tarix va serverdagi nutq modellarini ulaydi. |

Excelni o‘qishdan boshlash uchun `excel.py`dagi `read_faq()`ni oching. Keyin `service.py`dagi `execute()` va `openrouter.py`dagi `build_messages()`ni o‘qing. So‘nggi funksiya jadval va suhbat xabarlaridan modelga yuboriladigan kontekstni tayyorlaydi.

## Excel bilan mashq

1. Fayl [data/artel-faq.xlsx](data/artel-faq.xlsx). `FAQ` varag‘ida javob `G` ustunida, havola `H` ustunida turadi.
2. Nusxa oling va `FAQ_EXCEL_PATH`da nusxa yo‘lini ko‘rsating. `G6` katagini tahrirlab saqlang.
3. Savolni qayta yuboring. Backend Excelni har safar o‘qiydi, shuning uchun yangi matn darhol keladi. Satrni ko‘chirsangiz, katak manzili ham yangilanadi.
4. **Narxi qancha?** deb davom eting. Model ikkinchi savolni oldingi model kodi bilan bog‘lash uchun suhbat tarixini oladi.

`GET /health` Excelni o‘qib bo‘lsa `200`, muammo bo‘lsa `503` qaytaradi. `GET /health/live` server HTTP so‘roviga javob bera olishini bildiradi.

## OpenRouter va suhbat konteksti

Modelni `.env` dagi `OPENROUTER_MODEL` bilan almashtiring. Model javob va unga asos bo‘lgan satr IDlarini qaytaradi. Manba havolalari Excel’dan olinadi. Tarix sahifa xotirasida turadi va yangi suhbat boshlanganida tozalanadi.

Har bir so‘rovda kontekst qayta yig‘iladi. Avval yo‘riqnoma va Excel’dagi `FAQ!B6:J500` oralig‘idan o‘qilgan satrlarning ID, tur, model, savol va javob maydonlari beriladi. Keyin oldingi savollar `user`, javoblar `assistant` xabari sifatida qo‘shiladi. Oxirida yangi savol yuboriladi. Jadval fayli o‘zi yuborilmaydi, Python uni matnga aylantiradi. IDlar Excel’dagi manbani ko‘rsatish uchun ishlatiladi.

Hozir jadvalning barcha o‘qilgan satrlari har safar yuboriladi. Tarix 10 ta savol-javob bilan cheklangan, undan oldingi xabarlar modelga uzatilmaydi. Bu qisqartirish xulosa yaratmaydi. Jadval kattalashsa kontekst hajmi va xarajat oshadi, modelning kontekst limitiga ham sig‘masligi mumkin. RAG va kontekstni siqish keyingi darslarda qo‘shilishi mumkin.

Har bir AI javobi ostida **Token sarfi**ni oching. Kirish — so‘rovga kirgan tokenlar, model javobi — hosil qilingan tokenlar, jami esa umumiy hisob. Kontekstga yo‘riqnoma, jadval, tarix, joriy savol va Instructor qo‘shgan format ko‘rsatmalari kiradi. Modelga qarab javob tokenlariga ichki fikrlash tokenlari ham kirishi mumkin. Instructor qayta urinsa, urinishlarning tokenlari yig‘iladi. Token hisobini provayder qaytaradi.

## Tekshiruv

```powershell
uv run --locked pytest -q
uv run --locked ruff check app tests lab_sdk.py start.py
```

[test_api.py](tests/test_api.py) chat javobi, Excel o‘zgarishi, health, suhbat tarixi va token hisobini tekshiradi. Testlarda OpenRouter javobi taqlid qilinadi, shuning uchun API kaliti kerak emas.
