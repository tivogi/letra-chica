"""Numbers as contracts write them, with what they count: "tres (3) meses", "un mes y medio", "4,15 %".

A model can copy the right number for the wrong thing: "se paga del primero al diez" is not ten months.
So a number only counts if the clause says it next to its own unit.
"""

import re
import unicodedata

ONES = {
    "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4,
    "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18,
    "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintiun": 21, "veintidos": 22,
    "veintitres": 23, "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26, "veintisiete": 27,
    "veintiocho": 28, "veintinueve": 29, "treinta": 30, "cuarenta": 40, "cincuenta": 50,
    "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100,
    "medio": 0.5, "media": 0.5,
}  # fmt: skip
TIMES = {"doble": 2, "duplo": 2, "triple": 3, "cuadruple": 4, "quintuple": 5}
DAYS = {"dia": 1, "hora": 1 / 24, "semana": 7, "semanal": 7, "diari": 1}
MONTHS = {
    "mes": 1, "mensual": 1, "alquiler": 1, "canon": 1, "canones": 1, "periodo": 1, "cuota": 1,
    "quincena": 0.5, "bimestr": 2, "trimestr": 3, "cuatrimestr": 4, "semestr": 6, "ano": 12,
    "anual": 12,
}  # fmt: skip
AT_ONCE = re.compile(r"inmediat|en el acto|en el mismo acto|a la vista|al momento|contra entrega")
TOKEN = re.compile(r"\d+(?:[.,]\d+)?|[a-z]+|%")
REACH = 4  # words between a number and what it counts: "dos (2) meses", "cinco días hábiles"


def plain(text: str) -> str:
    split = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in split if not unicodedata.combining(c))


def _value(words: list[str], i: int) -> tuple[float, int] | None:
    """The number that starts at a word, and how many words it takes."""
    word = words[i]
    if word[0].isdigit():
        return float(word.replace(",", ".")), 1
    if word not in ONES:
        return None
    value, used = float(ONES[word]), 1
    # "treinta y seis"
    if 30 <= value <= 90 and words[i + 1 : i + 2] == ["y"] and i + 2 < len(words):
        more = ONES.get(words[i + 2], 99)
        if 1 <= more < 10:
            value, used = value + more, 3
    return value, used


def _length(word: str, table: dict) -> float | None:
    """How long a word lasts, in days or months."""
    for start, size in table.items():
        # Short names must be the whole word, or their plural: "mes" is not "mesa".
        if word in (start, start + "s", start + "es") or (
            len(start) > 5 and word.startswith(start)
        ):
            return size
    return None


def counted(text: str) -> dict[str, set[float]]:
    """The numbers that a text writes next to what they count, and nothing deduced from them."""
    words = TOKEN.findall(plain(text))
    out: dict[str, set[float]] = {"months": set(), "days": set(), "percent": set()}
    for i in range(len(words)):
        found = _value(words, i)
        if not found:
            continue
        value, used = found
        after = words[i + used : i + used + REACH]
        for k, next_word in enumerate(after):
            if next_word == "cada":  # "del 1 al 5 de cada mes" is a date
                break
            if next_word == "%" or after[k : k + 2] == ["por", "ciento"]:
                out["percent"].add(value)
                break
            if after[k : k + 2] == ["por", "mil"]:
                out["percent"].add(value / 10)
                break
            sizes = {u: _length(next_word, t) for u, t in (("months", MONTHS), ("days", DAYS))}
            unit = next((u for u, size in sizes.items() if size is not None), None)
            if unit:
                half = 0.5 if after[k + 1 : k + 3] in (["y", "medio"], ["y", "media"]) else 0
                out[unit].add((value + half) * sizes[unit])
                break
            # Another number, except the same one in digits, belongs to something else.
            other = _value(after, k)
            if other and other[0] != value:
                break
    return out


def quantities(text: str) -> dict[str, set[float]]:
    """Every months, days and percent that a text can mean."""
    words = TOKEN.findall(plain(text))
    out = counted(text)
    for i, word in enumerate(words):
        for unit, table in (("months", MONTHS), ("days", DAYS)):
            size = _length(word, table)
            if size is None:
                continue
            out[unit].add(size)  # "por mes", "semestralmente"
            if words[i + 1 : i + 3] in (["y", "medio"], ["y", "media"]):
                out[unit].add(size * 1.5)
    if AT_ONCE.search(plain(text)):
        out["days"].add(0.0)
        out["months"].add(0.0)
    out["months"] |= {d / 30 for d in out["days"]}
    out["days"] |= {m * k for m in out["months"] for k in (30, 365 / 12)}
    return out


def unit_of(field: str) -> str:
    """What a field counts, from its name."""
    return next((u for u in ("percent", "days", "months") if u in field), "sum")


def said_in(value: float, unit: str, text: str) -> bool:
    if (
        unit == "sum"
    ):  # money has no unit next to it: it is enough that the clause writes the number
        written = {
            float(n.replace(".", "").replace(",", ".")) for n in re.findall(r"\d[\d.,]*\d|\d", text)
        }
        return value in written
    slack = {"months": 0.06, "days": 0.6, "percent": 0.001}[unit]
    return any(abs(value - n) <= slack for n in quantities(text)[unit])


def meant(value: float, unit: str, text: str) -> float | None:
    """The number that the clause writes, when the model copied it in another way: "3 %" as 0.03, or
    "dos meses" as 24. Nothing, if the clause does not write one or writes several."""
    if said_in(value, unit, text):
        return value
    if unit == "percent" and said_in(value * 100, unit, text):
        return round(value * 100, 3)
    written = counted(text).get(unit, set())
    return written.pop() if len(written) == 1 else None


def daily_fine(text: str) -> float | None:
    """ "Una multa diaria del triple del alquiler proporcional", as a percent of the month."""
    words = TOKEN.findall(plain(text))
    if not re.search(r"diari|por (cada )?dia|proporcional|por jornada", plain(text)):
        return None
    for i, word in enumerate(words):
        if word in TIMES:
            return round(TIMES[word] * 100 / 30, 2)
        if word in ("veces", "vez") and i and (found := _value(words, i - 1)):
            return round(found[0] * 100 / 30, 2)
    return None
