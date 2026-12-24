"""Does the search find the articles that matter? By words, by meaning, and by both."""

from collections.abc import Iterable
from datetime import date

from juicio.exam import DAYS, read
from juicio.rules import Point, judge
from juicio.search.find import search

WAYS = {
    "words": {"meaning_weight": 0.0},
    "meaning": {"words_weight": 0.0},
    "both": {},
}
Question = tuple[str, date, set[str]]


def article(unit: str) -> str:
    """ "1196.b" and "27.551/13.2" belong to "1196" and "27.551/13"."""
    return unit.rpartition(".")[0]


def of_practice() -> list[Question]:
    out = []
    for row in read("practice"):
        points = [
            Point(p["kind"], values={k: v for k, v in p.items() if k != "kind"})
            for p in row["points"]
        ]
        for day in map(date.fromisoformat, DAYS.values()):
            ruling = judge(points, day, term_years=2.0, business=row["business"])
            out.append((row["clause"], day, {article(u) for u in ruling.units}))
    return out


def of_exam() -> list[Question]:
    return [
        (row["clause"], date.fromisoformat(DAYS[d]), {article(u) for u in answer["units"]})
        for row in read("key")
        for d, answer in row["answers"].items()
    ]


def recall(questions: Iterable[Question], at: tuple[int, ...] = (3, 6, 10)) -> dict:
    """Of the questions that some article answers, how many have one of them among the first."""
    asked = [q for q in questions if q[2]]
    clauses = list(dict.fromkeys(c for c, _, _ in asked))
    days = sorted({d for _, d, _ in asked})
    out = {}
    for way, weights in WAYS.items():
        found = search(clauses, days, max(at), **weights)
        out[way] = {
            f"first_{k}": round(
                sum(bool({r["article"] for r in found[c, d][:k]} & want) for c, d, want in asked)
                / len(asked),
                3,
            )
            for k in at
        }
    return {"questions": len(asked), **out}


if __name__ == "__main__":
    print(recall(of_practice()))
