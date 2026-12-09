# Prompt — Artel servis yordamchisini noldan qurish

Bu avvalgi kengaytirilgan mashq topshirig‘i. Hozirgi Excel yordamchisining tuzilmasi va dars tartibi [README.md](README.md)da.

Joriy ish papkasida Codify 33-darsdagi **Artel servis yordamchisi**ni noldan qur. Python backend loyiha ildizida, Next.js frontend `frontend/`da bo‘lsin. Tayyor ilovada foydalanuvchi o‘zbekcha savol yuboradi, javob bilan Excel katagi, FAQ IDsi va bosiladigan rasmiy manba havolasini oladi. Bo‘sh ish papkasidan boshla. Fayllarni shu papkaga yoz, servislarni ishga tushir va natijani tekshir.

## 1. Tayyor loyiha va ma’lumotlar

- [Tekshirilgan loyiha nusxasi](https://github.com/xamidjonovk/chatbot/tree/3138dda430ee719125f8bae0d53fe8fd09b3a405) — struktura, sozlamalar va ko‘rinishni solishtirish uchun. Dastlab Excel → FastAPI → Next.js oqimini ishlat, keyin qolgan rejimlarni qo‘sh.
- Ushbu nusxadagi `data/artel-faq.xlsx`, `data/faq.json` va `frontend/public/appliances.webp` fayllarini mos manzillarga ol. Excel va JSON’dagi 21 ta FAQ qatori, IDlar, tartib, matn va havolalarni saqla. Sovitkich va kir yuvish mashinasi tasviri — sahifaning yuqori qismidagi mahalliy WebP fayli.
- Excel varag‘i `FAQ`, o‘qish oralig‘i `B5:J500`. `B5:J5` sarlavhalari shu tartibda bo‘lsin: `ID`, `Tur`, `Model`, `Kalit so‘zlar`, `Savol`, `Operator javobi`, `Rasmiy manba`, `Bo‘lim`, `Tekshirilgan sana`. Javob `G`da, HTTPS manba `H`da. Excel’da sarlavhani mahkamla, filtr va bosiladigan manba havolalarini saqla.
- Namuna fayli ochilmasa, muammoni aniq ayt. Ishlaydigan minimal Excel uchun quyidagi `REF-01` yozuvini oltinchi satrga qo‘y. Qolgan rasmiy javob va havolalarni yetkazilgan ma’lumotdan ol.

## 2. Texnologiyalar va tuzilma

Python 3.11–3.14, uv, FastAPI, Uvicorn, openpyxl, Pydantic Settings, OpenAI Python SDK, Instructor, HTTPX va Tenacity ishlat. Frontendda Node.js 22+, Next.js 16.5.1 App Router, React 19.3.1, TypeScript, Zod, Lucide va DM Sans Variable ishlat. `uv.lock` va `frontend/package-lock.json` yarat. Namuna nusxasi mavjud bo‘lsa, kutubxonalar versiyasini uning lock fayllari bilan mosla.

```text
app/
  main.py, api.py, settings.py
  domain/catalog.py
  application/ask.py
  adapters/catalog_rows.py, excel.py, sheets.py, openrouter.py, parameters.py
data/artel-faq.xlsx, data/faq.json
profiles/catalog.json, profiles/creative.json
lab_sdk.py, start.py, env.example, pyproject.toml, uv.lock
tests/
frontend/
  src/app/page.tsx, layout.tsx, globals.css
  src/app/api/ask/route.ts
  src/features/chat/contract.ts, ask-backend.ts, use-chat.ts
  src/features/chat/chat-workspace.tsx, chat-log.tsx, answer-sources.tsx, quick-questions.tsx
  public/appliances.webp
  env.example, package.json, package-lock.json
README.md
```

Qidiruv `domain` ichida oddiy Python bo‘lsin. `application` qidiruv va javob yig‘ishni `CatalogSource.get()` hamda `EntrySelector.select()` orqali boshqarsin. `adapters` Excel, ixtiyoriy manbalar va OpenRouter bilan ishlasin. `api.py` HTTP kirish va chiqishini boshqarsin, `main.py` bog‘liqliklarni `create_app()` va `lifespan`da yig‘sin. Muhim qiymatlarga aniq nom, ommaviy metodlarga tip ber. Hamma qatlam bir xil qidiruv yoki validatsiyani qayta yozmasin.

## 3. Qidiruv, Excel va OpenRouter

1. `HD-316FN`, `HD 316FN` va `HD316FN`ni bitta model kodi deb qabul qil. O‘zbekcha apostroflar va defis variantlarini bir xil ko‘rinishga keltir. Model kodi aniqlansa, faqat uning satrlarini kalit so‘z bo‘yicha bahola. Eng yaxshi bir xil ball olgan to‘rttagacha nomzodni qoldir. Noma’lum kod yoki mos dalil uchun `not_found` qaytar. Mahsulot savolida kod yetishmasa `needs_model` qaytar. `UMUMIY` servis savollariga model kodisiz javob berish mumkin.
2. Excel’ni `openpyxl` bilan o‘qish rejimida och, jismoniy satr raqamini saqla va faylni yop. Sarlavha, takroriy ID, yarim to‘la satr va manba URLini tekshir. Excel sanasini `YYYY-MM-DD`ga keltir. Model indeksi va kalit so‘zlarni xotirada saqla. Har savolda fayl metama’lumotini tekshir. Tahrirlangan Excel saqlangach, navbatdagi savol yangi matnni serverni qayta ishga tushirmasdan qaytarsin. Faylni o‘qish `asyncio.to_thread`da bo‘lsin va bitta o‘zgarish uchun parallel so‘rovlar qayta o‘qishni bo‘lishsin. O‘qib bo‘lmasa `503` qaytar.
3. Standart rejim `FAQ_SOURCE=excel`, `LLM_MODE=local`. `snapshot` rejimida JSON’ni ayni parser bilan o‘qi. `google` rejimini ixtiyoriy saqla. Google Sheets’ga service account yoki ADC orqali faqat o‘qishga ulan, 60 soniya keshlashni va parallel so‘rovlar uchun bitta yangilash vazifasini ishlat. Google uchun ruxsat bo‘lmasa, Excel rejimi to‘liq ishlasin.
4. `LLM_MODE=openrouter` rejimida `AsyncOpenAI`ni `https://openrouter.ai/api/v1` manziliga ula. Boshlang‘ich model IDsi `deepseek/deepseek-v4.1-flash-1017`, sozlamada almashtirish mumkin. Instructor’ning `MD_JSON` rejimi va Pydantic orqali `{"ids":["REF-01"]}` shaklini tekshir. Modelga faqat topilgan nomzodlarni yubor. Javobda kiritilgan IDlar orasidan faqat takrorlanmaydigan IDlar o‘tsin. Dalil bo‘lmasa API chaqirmagin. Yakuniy matn, katak va URLni Python tanlangan FAQ satridan olsin.
5. HTTP klientni servis ishga tushganda och va yopilganda tozala. Model chaqiruvlari uchun 8 ta parallel o‘rin va 45 soniyalik umumiy vaqt chegarasi ishlat. SDK avtomatik retry’i 0, Instructor’da validatsiya xatosi uchun jami 2 urinish. Model natijasi tekshiruvdan o‘tmasa `502`, u javob berishga ulgurmasa `504`. `profiles/catalog.json`da `temperature=0.2`, `profiles/creative.json`da `0.85`, ikkalasida `max_completion_tokens=768`. `lab_sdk.py`da `text`, `stream` va `instructor` rejimlari bo‘lsin.

## 4. HTTP javobi va Next.js oynasi

`GET /health` `status`, `faq_source`, `llm_mode`ni qaytarsin. FastAPI `POST /api/ask` JSON’da `{ "question": "HD-316FN necha litr?" }`ni qabul qilsin. Bo‘sh joylarni kesgach, 1–500 belgi oralig‘idan tashqaridagi savolga `422` qaytar. Muvaffaqiyatli javobning namunasi:

```json
{
  "status": "found",
  "answer": "Rasmiy do‘konda HD 316FN uchun 243 litr va Eco-Frost ko‘rsatilgan.",
  "sources": [
    {
      "id": "REF-01",
      "model": "HD 316FN",
      "cells": "FAQ!G6:H6",
      "url": "https://shop.artelelectronics.com/uz/catalog",
      "section": "HD 316FN mahsulot kartasi"
    }
  ]
}
```

`needs_model` va `not_found` holatlarida `sources: []` qaytar. `cells` qiymatini Excel’dagi haqiqiy satr raqamidan yasa. Birinchi yozuvni qayta yaratish kerak bo‘lsa, `REF-01` uchun kategoriyani `Sovitkich`, kalit so‘zlarni `sig‘imi hajmi litr necha qancha eco frost`, savolni `HD 316FN sig‘imi necha litr?` qilib yoz. Yuqoridagi matn, URL va bo‘limni mos ustunlarga joyla. `J6`ga manbada qayd etilgan `2026-12-08` sanasini yoz.

- Brauzerdagi forma savolni **Next.js**’dagi o‘zining `/api/ask` manziliga POST qilsin. Route Handler `application/json`ni talab qilsin (`415`), savolni Zod bilan tekshirsin (`422`) va serverdagi `CHATBOT_API_URL` orqali **FastAPI**’ga uzatsin. Standart manzil `http://127.0.0.1:8013`. Javob shakli va HTTPS URLni tekshir, HTTP statusni yetkaz va keshni o‘chir. Next.js so‘rovi 50 soniyadan ortiq kutmasin. `OPENROUTER_TOKEN` Python `.env` faylida qolsin.
- `useChat` suhbatni sahifa xotirasida saqlasin. `pending`, `answer`, `error` holatlarini ajrat. Bitta so‘rov kutayotganda takroran yuborishni blokla. Xatoda savolni chatda saqla va **Qayta urinish**ni ko‘rsat. **Yangi suhbat** tarixni tozalasin va kutayotgan so‘rovni bekor qilsin. `needs_model` holatida foydalanuvchi savolini tahrirga qaytara olsin. Enter yuborsin, Shift+Enter yangi satrga o‘tsin.
- `ChatLog` javob matnini, `AnswerSources` esa har bir manba uchun `cells`, `id`, `section` va `url`ni ko‘rsatsin. Havola yangi varaqda ochilsin. `sources` bo‘sh bo‘lsa manba kartasini chiqarmagin. Har savol mustaqil qidirilsin.
- Ko‘rinish: quyuq yashil sarlavha, och yalpiz rangli Artel kirish qismi va jihozlar rasmi, keng oq chat paneli. Desktopda namunaviy savollar o‘ngda, telefonda chat ustida uchalasi birga ko‘rinsin. **Sovitkich sig‘imi** (`HD-316FN necha litr?`), **Kir yuvish mashinasi** (`TC100P siqish taymeri qancha?`), **Changyutkich filtri** (`C2600 da HEPA filtr bormi?`) tugmalari mos matnni formaga qo‘ysin. Bosiladigan tugmalar, klaviatura fokusi va matn o‘lchamini mobil brauzerda tekshir. Taste Skill mavjud bo‘lsa, shu ish oynasini u bilan ko‘rib chiq.

## 5. Ishga tushirish va qabul sinovlari

`env.example`da `FAQ_SOURCE=excel`, `FAQ_EXCEL_PATH=data/artel-faq.xlsx`, `LLM_MODE=local`, bo‘sh `OPENROUTER_TOKEN`, yuqoridagi namuna model va `PARAMS_PATH=profiles/catalog.json` bo‘lsin. `frontend/env.example`da `CHATBOT_API_URL=http://127.0.0.1:8013` bo‘lsin. `.env`, `frontend/.env.local`, virtual muhit, `node_modules` va `.next` Git’da kuzatilmasin.

Loyiha ildizida bitta buyruq bilan ishga tushadigan `start.py` yoz. Shu skript `uv sync --locked`ni, frontend paketlari kerak bo‘lsa `npm ci`ni bajarsin. FastAPI’ni `app.main:create_app` orqali 8013-portda ochsin. API tayyor bo‘lgach Next.js’ni 3000-portda ishga tushirsin va chat manzilini chiqarsin. Ctrl+C bosilganda ikkalasini ham to‘xtatsin.

```text
uv run --no-project start.py
```

1. `http://localhost:3000`da `HD-316FN necha litr?` savolini yubor. **243 litr**, `REF-01`, `FAQ!G6:H6` va ochiladigan rasmiy Artel havolasi chiqsin. `C2600 da HEPA filtr bormi?` uchun `VAC-02`, `TC100P siqish taymeri qancha?` uchun `WAS-01` chiqsin.
2. `Muzlatgich necha litr?` savolida `needs_model`, `XYZ-999 necha litr?` savolida `not_found` va bo‘sh `sources`ni tekshir. Yaroqsiz model ID qaytsa, Instructor uni rad etishini soxta model javobi bilan sinab ko‘r.
3. Excel sinov nusxasida `G6` jumlasini o‘zgartirib saqla. Serverni qayta ishga tushirmasdan o‘sha savolni yubor. Matn yangilansin, `REF-01`, `FAQ!G6:H6` va o‘sha manba havolasi chiqsin. Sinovdan keyin asl matnni tikla.
4. Python’da `uv run --locked pytest -q` va `uv run --locked ruff check app tests lab_sdk.py`ni bajar. Frontendda `npm run lint`, `npm run typecheck`, `npm run build`ni bajar. API kalitisiz Excel rejimini va brauzerni kamida desktop hamda 390 px kenglikda tekshir. OpenRouter kaliti berilgan bo‘lsa, jonli rejimni ham tekshir.

`README.md`da ishga tushirish va savolning forma → Next.js → FastAPI → Excel → manba kartasi yo‘lini fayllar bo‘yicha tushuntir. Yakunda bajarilgan sinovlarni va tekshirilmagan joylar bo‘lsa ularni qisqa yoz.
