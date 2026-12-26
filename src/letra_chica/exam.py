"""The two exams: what the examiners said, how much they agree, and the key.

`where` is the folder of the second one, "second/". The first one is at the top.
"""

import json
import re
from collections import Counter

from letra_chica.law import ROOT

EXAM = ROOT / "exam"
YEARS = re.compile(r"plazo[^:;]*: *(\d+) *(mes|año)", re.IGNORECASE)
DAYS = {
    "A": "2018-03-01",
    "B": "2021-06-01",
    "C": "2023-11-15",
    "D": "2024-08-01",
    "E": "2026-12-20",
}


def read(name: str) -> list[dict]:
    text = (EXAM / f"{name}.jsonl").read_text("utf8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def write(name: str, rows: list[dict]) -> None:
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (EXAM / f"{name}.jsonl").write_text(lines, encoding="utf8", newline="\n")


def pairs(name: str) -> dict[tuple[str, str], dict]:
    return {(row["id"], day): row["answers"][day] for row in read(name) for day in DAYS}


def kappa(a: list[str], b: list[str]) -> float:
    """Cohen: agreement beyond what two people answering at random would have."""
    same = sum(x == y for x, y in zip(a, b, strict=True)) / len(a)
    first, second = Counter(a), Counter(b)
    luck = sum(first[k] * second[k] for k in first) / len(a) ** 2
    return (same - luck) / (1 - luck)


def agreement(where: str = "") -> dict:
    first, second = pairs(f"{where}answers-first"), pairs(f"{where}answers-second")
    a = [first[k]["verdict"] for k in first]
    b = [second[k]["verdict"] for k in first]
    same = sum(x == y for x, y in zip(a, b, strict=True))
    return {"questions": len(a), "same": same, "kappa": round(kappa(a, b), 3)}


def differences(where: str = "") -> None:
    """What the third examiner reads: the two answers without saying whose is whose."""
    first, second = pairs(f"{where}answers-first"), pairs(f"{where}answers-second")
    clauses = {row["id"]: row for row in read(f"{where}exam")}
    rows = []
    for (name, day), one in first.items():
        two = second[name, day]
        if one["verdict"] == two["verdict"]:
            continue
        # Which one goes first changes from one row to the next.
        answers = [one, two] if len(rows) % 2 else [two, one]
        rows.append(clauses[name] | {"day": day, "answers": answers})
    write(f"{where}differences", rows)


VERDICTS = {"void": "void", "disputed": "disputed", "valid": "stands"}


def key(where: str = "") -> list[dict]:
    """What both say, and what the third one decided where they differ."""
    first, second = pairs(f"{where}answers-first"), pairs(f"{where}answers-second")
    decided = {(row["id"], row["day"]): row for row in read(f"{where}decisions")}
    rows = []
    for clause in read(f"{where}exam"):
        answers = {}
        for day in DAYS:
            at = clause["id"], day
            one, two = first[at], second[at]
            agree = one["verdict"] == two["verdict"]
            final = one if agree else decided[at]
            units = one["units"] + two["units"] if agree else final["units"]
            answers[day] = {
                "verdict": VERDICTS[final["verdict"]],
                "units": sorted(set(units)),
                "agreed": agree,
            }
        rows.append(clause | {"answers": answers})
    write(f"{where}key", rows)
    return rows


def term_years(facts: str) -> float | None:
    found = YEARS.search(facts)
    if not found:
        return None
    return int(found[1]) / (12 if found[2].lower() == "mes" else 1)
