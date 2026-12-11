import assert from "node:assert/strict";
import test from "node:test";
import { prepareSpokenAnswer } from "../src/features/speech/spoken-answer.ts";

test("reads model identifiers consistently across separator and case variants", () => {
  const answer = { text: "TC100P, tc-100p va HD‑316FN.", modelCodes: ["TC100P", "HD 316FN"] };
  assert.equal(prepareSpokenAnswer(answer), "te se bir nol nol pe, te se bir nol nol pe va ha de uch bir olti ef en.");
  assert.equal(answer.text, "TC100P, tc-100p va HD‑316FN.");
});

test("handles mixed model names, leading zeroes and known models with spaces", () => {
  assert.equal(prepareSpokenAnswer({
    text: "Apetito 01-G V1, GWD0220, MK 10 va SHD WH 1,5.",
    modelCodes: ["Apetito 01-G V1", "MK 10", "SHD WH 1,5"],
  }), "Apetito nol bir ge ve bir, ge dubl ve de nol ikki ikki nol, em ka bir nol va es ha de dubl ve ha bir vergul besh.");
});

test("leaves prices, measurements and ordinary model names for the TTS normalizer", () => {
  const text = "Shahrisabz 12000, 243 litr, 12 000 BTU, 4K, USD100, $12.50 va 12,5%.";
  assert.equal(prepareSpokenAnswer({ text, modelCodes: ["Shahrisabz 12000", "UMUMIY"] }), text);
});
