"""Articles cut into units that can be cited whole: a sentence, or an item with its heading.

A literal piece can say the opposite of the law: "puede requerirse del locatario" is inside
"no puede requerirse del locatario". So nobody cites pieces. A unit has a number, and what is
printed is always the complete unit.
"""

import re
from dataclasses import dataclass

# "a) ...; b) ...": the letters have to come in order, so an "e)" inside a sentence is not an item.
ITEM = re.compile(r"(?:(?<=[:;.,] )|(?<=[;,] y )|(?<=; o )|^)(?P<mark>[a-z]|\d{1,2})\) ")
# A sentence ends in a full stop followed by a capital, but not in "N° 23.928" or "art. 5".
STOP = re.compile(r"(?<=[^\d\s][.])\s+(?=[A-ZÁÉÍÓÚÑ])")
SHORT = re.compile(r"\b(?:art|arts|inc|incs|Dr|Sr|Nro|Nº|N°)\.$", re.IGNORECASE)


@dataclass(frozen=True)
class Unit:
    id: str  # "1196.b" or "1196.2"
    lead: str  # the heading an item depends on, empty for a sentence
    text: str

    @property
    def whole(self) -> str:
        return f"{self.lead} {self.text}".strip()


def units(article: str, text: str) -> list[Unit]:
    items = _items(text)
    if not items:
        return [Unit(f"{article}.{k}", "", s) for k, s in enumerate(sentences(text), 1)]
    before = sentences(text[: items[0][1]])
    out = [Unit(f"{article}.{k}", "", s) for k, s in enumerate(before[:-1], 1)]
    lead = before[-1] if before else ""
    count = len(out)
    for (mark, start, begins), after in zip(items, [*items[1:], None], strict=True):
        body = text[begins : after[1] if after else len(text)].strip()
        body, rest = _tail(body) if after is None else (body, "")
        out.append(Unit(f"{article}.{mark}", lead, body.removesuffix(" y").removesuffix(" o")))
    for s in sentences(rest):
        count += 1
        out.append(Unit(f"{article}.{count}", "", s))
    return out


def sentences(text: str) -> list[str]:
    out: list[str] = []
    for piece in STOP.split(text.strip()):
        # "Renovación." is a title inside the article, not a sentence.
        if out and (SHORT.search(out[-1]) or len(out[-1].split()) < 3):
            out[-1] += " " + piece
        elif piece:
            out.append(piece)
    return out


def _items(text: str) -> list[tuple[str, int, int]]:
    found: list[tuple[str, int, int]] = []
    for match in ITEM.finditer(text):
        mark = match["mark"]
        expected = _next(found[-1][0]) if found else ("a", "1")
        if mark in expected:
            found.append((mark, match.start(), match.end()))
    return found if len(found) > 1 else []


def _next(mark: str) -> tuple[str, ...]:
    return (str(int(mark) + 1),) if mark.isdigit() else (chr(ord(mark) + 1),)


def _tail(body: str) -> tuple[str, str]:
    """After the last item the article may go on. The first sentence belongs to the item."""
    parts = sentences(body)
    return parts[0], " ".join(parts[1:])
