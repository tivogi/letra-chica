"""How a clause becomes a question for the law, and the ways that were tried.

A contract says "pagará una multa"; the Code says "cláusula penal". So the model may first say how
the Code would call the topic. It never says what the law decides.

The scan is exact and lives in memory: the law book of a rental has some 150 articles on any day.
`store.py` does the same inside Postgres, for a corpus that does not fit in a hand.
"""

from collections.abc import Iterable
from datetime import date

import numpy as np

from letra_chica.corpus.history import Version
from letra_chica.law import on, shelf
from letra_chica.model import Model
from letra_chica.search import vectors
from letra_chica.search.vectors import key_of

NAMES = """Traducís el lenguaje de los contratos al lenguaje de los códigos. Leés una cláusula de \
un contrato de alquiler argentino y escribís cómo titularía el Código Civil y Comercial los \
artículos que tratan ese tema: de uno a tres títulos cortos, con las palabras técnicas de la ley. \
No opinás si la cláusula es legal."""
SHAPE = {
    "type": "object",
    "properties": {
        "titles": {
            "type": "array",
            "items": {"type": "string", "maxLength": 60},
            "minItems": 1,
            "maxItems": 3,
        }
    },
    "required": ["titles"],
}
# From the simplest to the most expensive. If two are equally good, the first one wins.
WAYS = ("clause", "context", "names", "clause and names")


def legal_names(model: Model, clause: str) -> str:
    answer = model.ask(NAMES, f"Cláusula:\n<<<\n{clause}\n>>>", SHAPE, limit=120)
    try:
        return " ".join(f"{title.strip(' .')}." for title in answer.data["titles"])
    except (ValueError, KeyError):
        return clause


def questions(way: str, clauses: Iterable[str], names: dict[str, str]) -> dict[str, np.ndarray]:
    """One direction in the space of meanings for each clause."""
    texts = {
        "clause": lambda c: [c],
        "context": lambda c: [f"Contrato de locación de vivienda. {c}"],
        "names": lambda c: [names[c]],
        "clause and names": lambda c: [c, names[c]],
    }[way]
    asked = {c: texts(c) for c in clauses}
    known = vectors.of_texts({key_of(t): t for group in asked.values() for t in group})
    return {c: unit(sum(unit(known[key_of(t)]) for t in group)) for c, group in asked.items()}


def unit(vector) -> np.ndarray:
    vector = np.asarray(vector, dtype=float)
    return vector / np.linalg.norm(vector)


def book_on(day: date) -> tuple[list[Version], np.ndarray]:
    versions = [v for n in shelf() if (v := on(n, day)) and v.state != "repealed" and v.text]
    known = vectors.of_texts({v.sha256: f"{v.title}. {v.text}" for v in versions})
    return versions, np.array([unit(known[v.sha256]) for v in versions])


def find(asked: dict[str, np.ndarray], days: Iterable[date], limit: int) -> dict:
    """The numbers of the nearest articles in force on each day, best first."""
    out = {}
    for day in days:
        versions, matrix = book_on(day)
        for clause, vector in asked.items():
            best = np.argsort(-(matrix @ vector), kind="stable")[:limit]
            out[clause, day] = tuple(versions[i].article for i in best)
    return out
