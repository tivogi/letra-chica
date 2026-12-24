"""The exam. Every system answers every clause on every date, and each answer is kept.

python -m juicio.evaluate practice   what can be adjusted: with the author's own clauses
python -m juicio.evaluate exam       opened once
python -m juicio.evaluate report     numbers and tables, from the answers already kept
"""

import re
import sys
import time
from dataclasses import asdict
from datetime import date

from juicio.debate.graph import debate
from juicio.debate.single import Opinion, alone, once, several
from juicio.debate.words import Case
from juicio.exam import DAYS, read, write
from juicio.law import ROOT
from juicio.model import Model
from juicio.reader import read as read_clause
from juicio.rules import judge
from juicio.search.find import search
from juicio.search.recall import article

FOUND = 6  # articles that the search gives to the model
TIMES = 5  # answers of "the same model, asked several times"
SYSTEMS = ("alone", "searched", "given", "debate", "several", "project")
MEMORY = ROOT / "data" / "cache" / "exam.jsonl"
YEARS = re.compile(r"plazo[^:;]*: *(\d+) *(mes|año)", re.IGNORECASE)


def term_years(facts: str) -> float | None:
    found = YEARS.search(facts)
    if not found:
        return None
    return int(found[1]) / (12 if found[2].lower() == "mes" else 1)


def cases(rows: list[dict]) -> dict[str, dict[tuple[str, str], Case]]:
    """The law that each system can read: what the search finds, or what the key cites."""
    days = {d: date.fromisoformat(text) for d, text in DAYS.items()}
    found = search([r["clause"] for r in rows], list(days.values()), FOUND)
    out: dict[str, dict] = {"searched": {}, "given": {}}
    for row in rows:
        cited = sorted({article(u) for a in row["answers"].values() for u in a["units"]})
        for d, day in days.items():
            told = row["clause"], day, row["facts"], row["business"]
            hits = tuple(hit["article"] for hit in found[row["clause"], day])
            out["searched"][row["id"], d] = Case(*told, hits)
            # The articles of all its dates, as they were that day. Giving only those of the day
            # would tell the model that a clause without articles is lawful.
            out["given"][row["id"], d] = Case(*told, tuple(cited) or hits)
    return out


def run(rows: list[dict], systems=SYSTEMS, model: Model | None = None, tell=print) -> dict:
    """Answers by system and by clause and date. What was asked once is not asked again."""
    model = model or Model(MEMORY)
    laws = cases(rows)
    out: dict[str, dict] = {s: {} for s in systems}
    began = time.time()
    for count, row in enumerate(rows, 1):
        if "project" in systems:
            for d, answer in project(model, row).items():
                out["project"][row["id"], d] = answer
        for d in DAYS:
            at = row["id"], d
            case, given = laws["searched"][at], laws["given"][at]
            if "searched" in systems:
                out["searched"][at] = plain(once(model, case))
            if "debate" in systems:
                said, arguments = debate(model, case)
                out["debate"][at] = plain(said) | {"arguments": arguments}
            if "several" in systems:
                out["several"][at] = plain(several(model, case, TIMES))
            if "given" in systems:
                out["given"][at] = plain(once(model, given))
            if "alone" in systems:
                out["alone"][at] = plain(alone(model, case))
        tell(f"{count} of {len(rows)}, {(time.time() - began) / 60:.1f} min", flush=True)
    return out


def project(model: Model, row: dict) -> dict[str, dict]:
    """The model reads the clause once. The rules of each day decide."""
    reading = read_clause(model, row["clause"])
    out = {}
    for d, text in DAYS.items():
        ruling = judge(
            list(reading.points),
            date.fromisoformat(text),
            term_years=term_years(row["facts"]),
            business=row["business"],
        )
        out[d] = {
            "verdict": ruling.verdict,
            "units": list(ruling.units),
            "reason": " ".join(r.why["es"] for r in ruling.rulings),
            "read": reading.read if d == "A" else 0,  # read once for the five dates
            "written": reading.written if d == "A" else 0,
            "points": [{"kind": p.kind, **p.values} for p in reading.points],
        }
    return out


def plain(opinion: Opinion) -> dict:
    return asdict(opinion) | {"units": list(opinion.units)}


def practice_rows() -> list[dict]:
    """The practice clauses with the answers of the written rules, in the shape of the key."""
    from juicio.rules import Point

    out = []
    for row in read("practice"):
        points = [
            Point(p["kind"], values={k: v for k, v in p.items() if k != "kind"})
            for p in row["points"]
        ]
        answers = {}
        for d, text in DAYS.items():
            years = term_years(row["facts"])
            ruling = judge(
                points, date.fromisoformat(text), term_years=years, business=row["business"]
            )
            answers[d] = {"verdict": ruling.verdict, "units": list(ruling.units)}
        out.append(row | {"answers": answers})
    return out


def keep(prefix: str, rows: list[dict], answers: dict) -> None:
    for system, said in answers.items():
        write(
            f"{prefix}/{system}",
            [{"id": r["id"], "answers": {d: said[r["id"], d] for d in DAYS}} for r in rows],
        )


def main() -> None:
    what = sys.argv[1]
    if what == "practice":
        only = sys.argv[2].split(",") if len(sys.argv) > 2 else SYSTEMS
        rows = practice_rows()[:: int(sys.argv[3]) if len(sys.argv) > 3 else 1]
        memory = Model(ROOT / "data" / "cache" / "answers.jsonl")
        answers = run(rows, only, memory)
        right = {(r["id"], d): r["answers"][d]["verdict"] for r in rows for d in DAYS}
        for system, said in answers.items():
            good = sum(said[k]["verdict"] == right[k] for k in right)
            tokens = sum(a["read"] + a["written"] for a in said.values()) / len(said)
            print(f"{system:10} {good}/{len(right)}  {tokens:.0f} tokens for each answer")
    elif what == "exam":
        rows = read("key")
        keep("results", rows, run(rows))
    else:
        from juicio.score import report

        report()


if __name__ == "__main__":
    main()
