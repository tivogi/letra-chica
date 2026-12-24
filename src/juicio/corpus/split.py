"""Turns an official page into articles, keeping every word as published."""

import html
import re
from dataclasses import dataclass, field

BREAK = re.compile(r"<\s*(?:br|/p|/div|/tr|/h\d|p|div)\b[^>]*>", re.IGNORECASE)
TAG = re.compile(r"<[^>]+>")
SKIP = re.compile(r"<(script|style)\b.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
SPACE = re.compile(r"\s+")
ORDINAL = r"(?:\s+(?P<extra>bis|ter|quater|quinquies))?"
HEADING = re.compile(
    r"^\s*(?:LIBRO|T[IÍ]TULO|CAP[IÍ]TULO|SECCI[OÓ]N|PAR[AÁ]GRAFO|ANEXO)\b[^.]{0,90}$", re.IGNORECASE
)


@dataclass
class Article:
    number: str
    title: str
    text: str
    notes: list[str] = field(default_factory=list)

    @property
    def repealed(self) -> bool:
        return not self.text and any("derogado" in n.lower() for n in self.notes)


def lines(page: bytes) -> list[str]:
    """The visible text. A line break in the source file means nothing in HTML."""
    text = SKIP.sub(" ", page.decode("cp1252", errors="strict" if clean(page) else "replace"))
    text = BREAK.sub("\x00", SPACE.sub(" ", text))
    text = html.unescape(TAG.sub("", text))
    return [line for line in (SPACE.sub(" ", x).strip() for x in text.split("\x00")) if line]


def clean(page: bytes) -> bool:
    try:
        page.decode("cp1252")
    except UnicodeDecodeError:
        return False
    return True


PRELIMINARY = re.compile(r"^T[IÍ]TULO\s+PRELIMINAR", re.IGNORECASE)
CODE = re.compile(
    rf"^ART[IÍ]CULO\s+(?P<n>\d+)\s*[°º]?{ORDINAL}\s*[.,\-–—° ]+\s*(?P<rest>.*)$", re.IGNORECASE
)


def split_code(page: bytes) -> dict[str, Article]:
    """The articles of the Civil and Commercial Code, in either official copy."""
    found: dict[str, Article] = {}
    current: list[str] = []
    number = None
    text = lines(page)
    # The index and the law that approves the Code come first, with their own articles 1 to 10.
    start = max(i for i, line in enumerate(text) if PRELIMINARY.match(line))
    for line in text[start:]:
        match = CODE.match(line)
        if match and follows(number, int(match["n"])):
            if number is not None:
                close(found, number, current)
            number = match["n"] + (f" {match['extra'].lower()}" if match["extra"] else "")
            current = [match["rest"]]
        elif number is not None:
            if line.startswith("Antecedentes Normativos"):
                break
            current.append(line)
    if number is not None:
        close(found, number, current)
    return found


def follows(previous: str | None, number: int) -> bool:
    """Articles that are quoted inside others do not come in order."""
    if previous is None:
        return number == 1
    return 0 <= number - int(previous.split()[0]) <= 3


NOTE = re.compile(
    r"\(\s*(?:Art[íi]culo|Inciso|P[áa]rrafo|[ÚU]ltimo|Expresi[óo]n|Nota|Denominaci[óo]n|Cap[íi]tulo"
    r"|Primer|Segundo|Tercer|Cuarto|Texto|Por art)[^()]*(?:\([^()]*\)[^()]*)*\)",
    re.IGNORECASE,
)


def until_heading(parts: list[str]) -> list[str]:
    """An article ends where the next chapter begins, whatever its title says."""
    for i, part in enumerate(parts[1:], 1):
        if HEADING.match(part):
            return parts[:i]
    return parts


def close(found: dict[str, Article], number: str, parts: list[str]) -> None:
    body = SPACE.sub(" ", " ".join(until_heading(parts))).strip()
    notes = [m.group(0) for m in NOTE.finditer(body) if is_note(m.group(0))]
    for note in notes:
        body = body.replace(note, " ")
    body = SPACE.sub(" ", body).strip()
    title, _, rest = body.partition(". ")
    if not rest or len(title) > 140:
        title, rest = "", body
    found.setdefault(number, Article(number, title, rest.strip(), notes))


def is_note(text: str) -> bool:
    return bool(
        re.search(
            r"(sustituid|derogad|incorporad|observad|B\.\s?O\.|vigencia)", text, re.IGNORECASE
        )
    )
