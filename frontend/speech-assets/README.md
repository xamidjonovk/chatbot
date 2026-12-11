# Speech

Bu papkada chatbot ishlatadigan LocalSpeech modellari va brauzer ishchi fayllari saqlanadi.

| Fayl yoki papka | Vazifasi |
| --- | --- |
| `assets/stt/stt.tzf` | O‘zbekcha nutqni taniydigan TinyASR modeli. |
| `assets/stt/silero_vad.onnx` | Nutq va sukunatni aniqlaydi. |
| `assets/stt/tinyasr.wasm` | TinyASR modelini brauzerda ishlatadi. |
| `assets/stt/recognizer.js` va `microphone.js` | STT ishchi jarayoni va mikrofon oqimini 16 kHz ga o‘tkazish. |
| `assets/tts/*_int8.onnx` | Gapiring Edge v2 matn, ovoz va dekoder modellari. |
| `assets/tts/tts-text.mjs` | O‘zbekcha matn va raqamlarni o‘qishga tayyorlash. |
| `assets/tts/voices/f1.bin` va `m1.bin` | Ayol va erkak ovozlari. Chatbot `f1` ovozidan foydalanadi. |
| `assets/tts/ort/` | Modellarni brauzerda ishlatadigan ONNX Runtime Web. |
| `assets/tts/bundle.json` va `tokenizer.json` | Model sozlamalari va matn tokenizatori. |
| `assets/tts/pocket_tts.js` va `pocket_text.js` | Gapiring modelining brauzer dasturi. |

Next.js fayllarni `/speech/local/` manzilidan uzatadi. Chatdagi ovozli rejim [frontend speech modulida](../src/features/speech) boshqariladi.

Gapiring yuklagichi ikkala ovozni yuklaydi. Model va runtime fayllari shu nusxada ishlash uchun zarur. Litsenziya fayllari tegishli dasturlar bilan birga saqlanadi.

TinyASR reviziyasi `529f4b15dcef77c7f05787aa0f056b9a29fc5dc5`. Modelning SHA-256 qiymati `1d792a998e99f902e9fb5222efcbf9c0672bcd933f7b547f796dc5e29586058a`. [TinyASR manbasi](https://github.com/dkaraush/tinyasr/tree/529f4b15dcef77c7f05787aa0f056b9a29fc5dc5) · [Litsenziya](LICENSE-tinyasr.txt)

Gapiring by Gapi, an adaptation of Kyutai Pocket TTS, CC BY 4.0. [Gapiring litsenziyasi](assets/tts/LICENSE) · [ONNX Runtime litsenziyasi](assets/tts/ort/LICENSE.txt)
