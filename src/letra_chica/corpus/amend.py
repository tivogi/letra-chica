"""Reads what an act replaced: "sustitúyese el artículo X por el siguiente: …"."""

import re

from letra_chica.corpus.split import SPACE, Article, lines, until_heading

ORDER = re.compile(
    r"^(?:Art[íi]culo|Art\.)\s*(?P<own>\d+)\s*[°ºo]?\s*[.\-–—° ]+\s*(?P<what>.*)$", re.IGNORECASE
)
LISTED = re.compile(r"\b(\d{1,3}\.\d{3}|\d+)(?:\s+(bis|ter))?")
CODE = re.compile(r"C[óo]digo\s+Civil\s+y\s+Comercial", re.IGNORECASE)
VERB = re.compile(r"^(sustit[úu]y|agr[ée]g|incorp[óo]r|der[óo]g|modif[íi]c)", re.IGNORECASE)
QUOTED = re.compile(
    r"^[“\"«]?\s*Art[íi]culo\s+(?P<n>\d{1,3}\.\d{3}|\d+)\s*[°º]?(?:\s+(?P<extra>bis|ter|quater))?\s*[:.\-–—° ]+\s*(?P<rest>.*)$",
    re.IGNORECASE,
)


def amendments(page: bytes) -> dict[str, tuple[str, Article | None]]:
    """For each article of the Code: who changed it and its new text, or None if repealed."""
    found: dict[str, tuple[str, Article | None]] = {}
    text = lines(page)
    i = 0
    while i < len(text):
        order = ORDER.match(text[i])
        if not order or not VERB.match(order["what"]):
            i += 1
            continue
        start, i = i, i + 1
        while i < len(text) and not (
            (m := ORDER.match(text[i])) and (VERB.match(m["what"]) or not QUOTED.match(text[i]))
        ):
            i += 1
        what = SPACE.sub(" ", " ".join(text[start:i]))
        head = what.split("siguiente")[0] if "siguiente" in what else what
        if not CODE.search(head[:420]):
            continue
        if re.match(r"^der[óo]g", order["what"], re.IGNORECASE):
            for n in LISTED.finditer(CODE.split(order["what"])[0]):
                found[name(n[1], n[2])] = (order["own"], None)
            continue
        body = [k for k in range(start + 1, i) if QUOTED.match(text[k])]
        if not body:
            continue
        first = QUOTED.match(text[body[0]])
        parts = until_heading([first["rest"], *text[body[0] + 1 : i]])
        whole = SPACE.sub(" ", " ".join(parts)).strip().rstrip('”"»').strip()
        title, _, rest = whole.partition(". ")
        number = name(first["n"], first["extra"])
        found[number] = (order["own"], Article(number, title, rest.strip()))
    return found


def name(number: str, extra: str | None) -> str:
    return number.replace(".", "") + (f" {extra.lower()}" if extra else "")
