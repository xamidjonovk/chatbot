# AI ovozli yordamchi arxitekturasi

Sayt va Telegram bot bitta `AskFaq` xizmatidan foydalanadi. Sayt audio bilan brauzerda ishlaydi. Telegram bot ovozli xabarni serverda tanib, javobni OGG/Opus sifatida chatga yuboradi.

[Umumiy arxitektura rasmi](ai-ovozli-yordamchi-arxitekturasi.png)

## Tizim va ma’lumot chegaralari

```mermaid
flowchart LR
    subgraph Client["Mijoz qurilmasi"]
        Browser["Sayt brauzeri<br/>Mikrofon · STT · TTS · karnay"]
        TelegramClient["Telegram ilovasi<br/>Matn va ovozli xabar"]
    end

    subgraph Web["Next.js serveri"]
        Assets["/speech/local/*<br/>Model va runtime fayllari"]
        Proxy["POST /api/ask<br/>Validatsiya va proksi"]
    end

    subgraph App["Ilova serveri"]
        Api["FastAPI POST /api/ask"]
        Faq["AskFaq<br/>Umumiy mahsulot va servis javobi"]
        Excel[("Excel katalogi<br/>data/artel-faq.xlsx")]
        Bot["Aiogram bot<br/>Shaxsiy chat · long polling"]
        Local["LocalSpeech<br/>FFmpeg · TinyASR WASM · Gapiring ONNX"]
        History[("SQLite<br/>Har bir chatning oxirgi 10 navbati")]
    end

    Telegram["Telegram Bot API"]
    LLM["OpenRouter<br/>Sozlangan LLM"]

    Assets -->|Model va runtime| Browser
    Browser <-->|Savol va tarix · javob va manbalar| Proxy
    Proxy <-->|JSON| Api
    Api <--> Faq
    Faq <-->|Katalog satrlari| Excel
    Faq <-->|Savol, tarix, katalog · javob va satr IDlari| LLM
    TelegramClient <-->|Telegram xabarlari| Telegram
    Telegram <-->|Yangilanish, audio fayl va javob| Bot
    Bot <-->|Savol va tarix · javob| Faq
    Bot <-->|Audio va matn| Local
    Bot <-->|O‘qish, yozish, /reset| History
    TelegramClient -.->|Ixtiyoriy HTTPS Mini App| Browser
```

### Saytda matnli savol, ovozli savol va jonli qo‘ng‘iroq

```mermaid
sequenceDiagram
    actor M as Mijoz
    participant UI as Brauzerdagi chat
    participant STT as AudioWorklet va TinyASR Worker
    participant API as Next.js → FastAPI → AskFaq
    participant TTS as Gapiring Web Worker

    alt Matnli savol
        M->>UI: Savolni yozadi
    else Ovozli savol yoki qo‘ng‘iroq
        M->>UI: Mikrofon ruxsatini beradi
        Note over UI,TTS: STT va TTS modellari birinchi ovozli foydalanishda yuklanadi
        UI->>STT: Mikrofon audiosi, 16 kHz mono
        Note over M,STT: Ovozli xabarda mijoz yozuvni yakunlaydi<br/>Qo‘ng‘iroqda Silero VAD sukunatni aniqlaydi
        STT-->>UI: Yakuniy savol matni
    end

    UI->>API: POST /api/ask, savol va oxirgi 10 navbat
    API-->>UI: Javob matni, manbalar va token sarfi
    UI-->>M: Javob va manbalar chatda ko‘rinadi

    opt Ovozli rejim
        UI->>TTS: Talaffuzga tayyorlangan javob
        TTS-->>UI: 24 kHz PCM bo‘laklari
        UI-->>M: Web Audio orqali ovoz ijrosi
        opt Jonli qo‘ng‘iroq
            Note over UI,STT: Ijro vaqtida mikrofon tinglaydi<br/>Aks sadoni kamaytirish yoqilgan
            alt Mijoz gapni bo‘ladi
                M->>STT: Yangi gap boshlaydi
                STT-->>UI: Nutq aniqlandi
                UI->>TTS: Sintezni bekor qilish
                Note over UI: Rejalashtirilgan audio bo‘laklari to‘xtatiladi
                STT-->>UI: Ayni yozuvdan keyingi savol
            else Javob oxirigacha ijro etiladi
                Note over UI,STT: Keyingi savolni tinglash davom etadi
            end
        end
    end
```

Sayt suhbat tarixini sahifa xotirasida tutadi. Mikrofon audiosi va sintez qilingan javob audiosi brauzerda qoladi. Jonli qo‘ng‘iroq tugatilganda mikrofon treklari va `AudioContext` yopiladi. [Brauzer ovoz oqimi](../frontend/src/features/speech/voice-conversation.ts)

### Telegram’da matnli va ovozli savol

```mermaid
sequenceDiagram
    actor M as Mijoz
    participant TG as Telegram Bot API
    participant B as Aiogram bot
    participant S as Serverdagi LocalSpeech
    participant DB as SQLite
    participant FAQ as AskFaq

    M->>TG: Matn yoki ovozli xabar
    TG-->>B: Yangilanish, long polling
    alt Ovozli xabar, 60 soniya va 2 MB gacha
        B->>TG: getFile va audio faylni yuklash
        TG-->>B: Ovozli xabar baytlari
        B->>S: Audio baytlari
        Note over S: FFmpeg → 16 kHz mono PCM → doimiy Node.js TinyASR WASM jarayoni
        S-->>B: Savol matni
    else Matnli xabar
        Note over B: Savol matni xabardan olinadi
    end

    B->>DB: Shu chatning oxirgi 10 navbatini o‘qish
    DB-->>B: Suhbat tarixi
    B->>FAQ: Savol matni va tarix
    FAQ-->>B: Javob va manba ma’lumotlari
    B->>TG: Matnli javob
    TG-->>M: Javob matni
    B->>DB: Muvaffaqiyatli savol-javobni saqlash

    opt Savol ovozli xabar bo‘lsa
        B->>S: Talaffuzga tayyorlangan javob matni
        Note over S: Gapiring Edge v2 ONNX → 24 kHz PCM → FFmpeg OGG/Opus
        S-->>B: OGG/Opus audio
        B->>TG: sendVoice
        TG-->>M: Ovozli javob
    end
```

Bot bir chatdagi so‘rovlarni navbat bilan ishlaydi. STT jarayoni va TTS modeli qayta ishlatiladi. `/reset` shu chat tarixini tozalaydi. TTS’da xato bo‘lsa, avval yuborilgan matnli javob chatda bor. HTTPS manzil sozlanganda botdagi qo‘ng‘iroq tugmasi saytni Mini App sifatida ochadi va saytning brauzer oqimidan foydalanadi. [Aiogram ishlovchilari](../app/modules/bot/handlers.py) · [Serverdagi nutq modullari](../app/modules/bot/speech.py)

### Umumiy javob xizmati

```mermaid
flowchart LR
    Query["Savol + suhbat tarixi"] --> Read["AskFaq Excel katalogini o‘qiydi"]
    Read --> Request["Operator yo‘riqnomasi<br/>Savol + tarix + katalog satrlari"]
    Request --> LLM["OpenRouter<br/>Javob matni + satr IDlari"]
    LLM --> Check["Javob shakli va IDlar<br/>berilgan satrlarga mosligi tekshiriladi"]
    Check --> Result["Javob + manbalar + token sarfi"]
```

Lokal STT nutqni matnga aylantiradi, lokal TTS javobni ovozga o‘giradi. FAQ bosqichida savol, suhbat tarixi va katalog satrlari OpenRouter’ga yuboriladi. [AskFaq](../app/modules/faq/service.py) · [OpenRouter klienti](../app/modules/faq/openrouter.py)

### ImageGen prompti

<details>
<summary>Umumiy PNG rasm uchun ishlatilgan prompt</summary>

```text
Use case: infographic-diagram. Wide landscape engineering poster on white canvas, understated green and blue accents, no logos. Title exactly “AI ovozli yordamchi” and subtitle “Sayt va Telegram bot”. Create THREE horizontal rows, each a flat equation-like chain of five evenly spaced cards. Every row is independent, with exactly four straight right-pointing arrows →, one between each neighboring card. Absolutely no arrows between rows or at edges. The Uzbek labels below are exact. Center text in each card, use large clean sans-serif and normal sentence case. Use a short colored row title above each chain.

First title “Sayt · brauzerda STT va TTS”. Five cards from left to right, exactly: “Mikrofon”; “TinyASR STT”; “Next.js → FastAPI”; “AskFaq”; “Gapiring TTS → audio”. The arrow glyph inside two labels is a small typographic glyph inside the box.
Second title “Telegram · serverda STT va TTS”. Five cards from left to right, exactly: “Ovozli xabar”; “Bot API → aiogram”; “FFmpeg → TinyASR”; “AskFaq”; “Gapiring TTS → sendVoice”.
Third title “AskFaq · umumiy javob xizmati”. Five cards from left to right, exactly: “Savol + tarix”; “Excel katalogi”; “OpenRouter”; “Javob + manbalar”; “Matn yoki ovoz”.

At the foot, in three plain short separate text notes with no lines or arrows, exactly: “Sayt: audio qurilmada qoladi.” “Qo‘ng‘iroq: mijoz gapirsa, audio to‘xtaydi.” “Bot: tarix SQLite’da saqlanadi.” Use enough contrast for reading. Do not add text, labels or boxes other than the explicitly quoted labels. The rigid five-card chains are crucial.
```

</details>
