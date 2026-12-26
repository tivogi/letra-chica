"""The few articles of other laws that decide a rental clause."""

import re
import tomllib
from importlib.resources import files
from pathlib import Path

from letra_chica.corpus.history import BrokenHistory, Version
from letra_chica.corpus.split import NOTE, SPACE, is_note, lines

NEXT = re.compile(r"^\s*(?:ART[IÍ]CULO|Art\.)\s*\d+", re.IGNORECASE)
# What is left at the end when a note of the site is taken out.
LEFTOVER = re.compile(r"(?<=\.)(?:\s+\.|\s*\(Ver Notas? Infoleg[^)]*\)\.?)+\s*$", re.IGNORECASE)
CHAPTER = re.compile(r"^\s*(?:T[IÍ]TULO|CAP[IÍ]TULO)\b", re.IGNORECASE)


def build(raw: Path) -> dict[str, list[Version]]:
    table = tomllib.loads((files("letra_chica.corpus") / "special.toml").read_text("utf8"))
    history = {}
    for article in table["article"]:
        key = f"{article['statute']}/{article['number']}"
        chain = [
            Version(
                article=key,
                title=article["title"],
                text=read((raw / f"{v['page']}.html").read_bytes(), v["begins"]),
                valid_from=v["from"],
                valid_to=v.get("to"),
                act=v["act"],
                state="in_force",
            )
            for v in article["versions"]
        ]
        if article.get("ended_by"):
            end = chain[-1].valid_to
            chain.append(Version(key, "", "", end, None, article["ended_by"], "repealed"))
        history[key] = chain
    return history


def read(page: bytes, begins: str) -> str:
    """From the line that begins like that to the next article."""
    text = lines(page)
    starts = [i for i, line in enumerate(text) if line.startswith(begins)]
    if len(starts) != 1:
        raise BrokenHistory(f"{len(starts)} lines begin with {begins!r}, one was expected")
    parts = [text[starts[0]]]
    for line in text[starts[0] + 1 :]:
        if NEXT.match(line) or CHAPTER.match(line):
            break
        parts.append(line)
    while parts[-1].isupper():  # the heading of what comes next
        parts.pop()
    if NEXT.match(begins):
        parts[0] = parts[0][len(begins) :]
    body = " ".join(parts)
    for note in NOTE.finditer(body):
        if is_note(note.group(0)):
            body = body.replace(note.group(0), " ")
    return LEFTOVER.sub("", SPACE.sub(" ", body)).strip()
