"""Does the search find the articles that matter?"""

from collections.abc import Iterable
from datetime import date

Question = tuple[str, date, set[str]]  # a clause, a day, and the articles that answer it


def article(unit: str) -> str:
    """ "1196.b" and "27.551/13.2" belong to "1196" and "27.551/13"."""
    return unit.rpartition(".")[0]


def recall(questions: Iterable[Question], found: dict, at: tuple[int, ...] = (3, 6, 10)) -> dict:
    """Of the questions that some article answers, how many have one of them among the first."""
    asked = [q for q in questions if q[2]]
    hits = {k: sum(bool({*found[c, d][:k]} & want) for c, d, want in asked) for k in at}
    return {f"first_{k}": round(n / len(asked), 3) for k, n in hits.items()}
