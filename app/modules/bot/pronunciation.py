import re

LETTERS = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    ("a", "be", "se", "de", "e", "ef", "ge", "ha", "i", "je", "ka", "el", "em",
     "en", "o", "pe", "qu", "er", "es", "te", "u", "ve", "dubl ve", "iks", "igrek", "zet"),
    strict=True,
))
DIGITS = ("nol", "bir", "ikki", "uch", "to‘rt", "besh", "olti", "yetti", "sakkiz", "to‘qqiz")


def spoken_answer(text: str, models: list[str]) -> str:
    for model in sorted(set(models), key=len, reverse=True):
        if not re.search(r"[A-Z]", model) or not re.search(r"\d", model):
            continue
        parts = re.findall(r"[A-Z][a-z]+|[a-z]+|[A-Z]+|\d+|[.,]", model)
        words = []
        for part in parts:
            if part.isdigit():
                words.extend(DIGITS[int(digit)] for digit in part)
            elif part.isupper():
                words.extend(LETTERS[letter] for letter in part)
            elif part in ".,":
                words.append("vergul")
            else:
                words.append(part)
        pattern = re.escape(model).replace(r"\ ", r"[\s\-‐‑–]*").replace(r"\-", r"[\s\-‐‑–]*")
        text = re.sub(rf"(?<!\w){pattern}(?!\w)", " ".join(words), text, flags=re.IGNORECASE)
    return text
