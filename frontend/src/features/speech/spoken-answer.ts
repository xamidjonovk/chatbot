export type SpokenAnswer = { text: string; modelCodes: readonly string[] };

const LETTER_NAMES: Record<string, string> = {
  A: "a", B: "be", C: "se", D: "de", E: "e", F: "ef", G: "ge", H: "ha", I: "i",
  J: "je", K: "ka", L: "el", M: "em", N: "en", O: "o", P: "pe", Q: "qu", R: "er",
  S: "es", T: "te", U: "u", V: "ve", W: "dubl ve", X: "iks", Y: "igrek", Z: "zet",
};
const DIGIT_NAMES = ["nol", "bir", "ikki", "uch", "to‘rt", "besh", "olti", "yetti", "sakkiz", "to‘qqiz"];
const SEPARATOR = /[\s\-‐‑–]+/;
const CODE_BOUNDARY = /[\s\-‐‑–]+|(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])/;
const CODE_PART = /[A-Z][a-z]+|[a-z]+|[A-Z]+|\d+|[.,]/g;
const TOKEN_START = String.raw`(?<![\p{L}\p{N}_/])`;
const TOKEN_END = String.raw`(?![\p{L}\p{N}_/]|[.,]\d|[-‐‑–]\d)`;
const UNLISTED_CODE = new RegExp(
  TOKEN_START + String.raw`(?:(?!(?:UZS|USD|EUR|RUB)[-‐‑–]?\d)` +
  String.raw`[A-Z]+[-‐‑–]?\d{2,}[A-Z0-9]*(?:[-‐‑–][A-Z0-9]+)*|` +
  String.raw`[A-Z]{1,5} +\d{2,}[A-Z][A-Z0-9]*|\d{3,}[-‐‑–][A-Z][A-Z0-9]*)` + TOKEN_END,
  "gu",
);

function codeKey(code: string) {
  return code.toUpperCase().split(SEPARATOR).join("");
}

function sayCode(code: string) {
  return (code.match(CODE_PART) ?? []).flatMap((part) => {
    if (/^\d+$/.test(part)) return Array.from(part, (digit) => DIGIT_NAMES[Number(digit)]);
    if (/^[A-Z]+$/.test(part)) return Array.from(part, (letter) => LETTER_NAMES[letter]);
    if (part === "," || part === ".") return "vergul";
    return part;
  }).join(" ");
}

export function prepareSpokenAnswer({ text, modelCodes }: SpokenAnswer) {
  const codes = [...new Set(modelCodes.map((code) => code.trim()))]
    .filter((code) => /\d/.test(code) && (code.match(CODE_PART) ?? []).some((part) => /^[A-Z]+$/.test(part)))
    .sort((left, right) => right.length - left.length);

  if (codes.length) {
    const spokenCodes = new Map(codes.map((code) => [codeKey(code), sayCode(code)]));
    const variants = codes.map((code) => code.split(CODE_BOUNDARY)
      .map((part) => part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
      .join("[ \\t\\u00a0‐‑–-]*"));
    const listedCodes = new RegExp(`${TOKEN_START}(?:${variants.join("|")})${TOKEN_END}`, "giu");
    text = text.replace(listedCodes, (code) => spokenCodes.get(codeKey(code)) ?? code);
  }

  return text.replace(UNLISTED_CODE, sayCode);
}
