"""From a clause to the articles of its day."""

import hashlib
import re
import sys
import unicodedata
from datetime import date

from juicio.law import law
from juicio.search import store, vectors

WORD = re.compile(r"[a-záéíóúñü]{4,}")
# Words of every rental contract: they are in the question, not in the answer.
EVERYWHERE = {
    "para",
    "como",
    "este",
    "esta",
    "estos",
    "estas",
    "sera",
    "seran",
    "debera",
    "deberan",
    "podra",
    "podran",
    "sobre",
    "entre",
    "hasta",
    "desde",
    "cada",
    "todo",
    "toda",
    "todos",
    "todas",
    "cual",
    "cuyo",
    "cuya",
    "dicho",
    "dicha",
    "presente",
    "contrato",
    "locador",
    "locataria",
    "locatario",
    "locadora",
    "inquilino",
    "inquilina",
    "propietario",
    "propietaria",
    "parte",
    "partes",
    "inmueble",
    "vivienda",
    "caso",
    "cuando",
    "quien",
    "mismo",
    "misma",
    "otro",
    "otra",
    "otros",
    "otras",
    "tambien",
    "ademas",
    "dias",
    "meses",
    "clausula",
}


def terms(clause: str) -> str:
    """The words of the clause that can lead to an article, any of them."""
    words = dict.fromkeys(WORD.findall(clause.lower()))
    return " | ".join(w for w in words if _plain(w) not in EVERYWHERE)


def _plain(word: str) -> str:
    split = unicodedata.normalize("NFD", word)
    return "".join(c for c in split if not unicodedata.combining(c))


def key_of(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def build() -> int:
    """Embeds the whole law and loads it. About ten minutes the first time."""
    book = law()
    texts = {v.sha256: f"{v.title}. {v.text}" for chain in book.values() for v in chain if v.text}

    def tell(done: int, of: int) -> None:
        if done % 320 == 0 or done == of:
            print(f"{done} of {of}", flush=True)

    known = vectors.of_texts(texts, tell=tell)
    with store.connect() as db:
        return store.load(db, book, known)


def search(clauses: list[str], days: list[date], limit: int = 6, **weights) -> dict:
    """The articles found for each clause and day, best first."""
    asked = vectors.of_texts({key_of(c): c for c in clauses})
    with store.connect() as db:
        return {
            (c, day): store.find(db, terms(c), asked[key_of(c)], day, limit, **weights)
            for c in clauses
            for day in days
        }


if __name__ == "__main__":
    print(build(), "versions of articles", file=sys.stderr)
