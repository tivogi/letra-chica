"""The exam: what the examiners said, how much they agree, and the key."""

import json
from collections import Counter
from pathlib import Path

from juicio.law import ROOT

EXAM = ROOT / "exam"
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


def agreement() -> dict:
    first, second = pairs("answers-first"), pairs("answers-second")
    a = [first[k]["verdict"] for k in first]
    b = [second[k]["verdict"] for k in first]
    same = sum(x == y for x, y in zip(a, b, strict=True))
    return {"questions": len(a), "same": same, "kappa": round(kappa(a, b), 3)}


def differences() -> None:
    """What the third examiner reads: the two answers without saying whose is whose."""
    first, second = pairs("answers-first"), pairs("answers-second")
    clauses = {row["id"]: row for row in read("exam")}
    rows = []
    for (name, day), one in first.items():
        two = second[name, day]
        if one["verdict"] == two["verdict"]:
            continue
        # Which one goes first changes from one row to the next.
        answers = [one, two] if len(rows) % 2 else [two, one]
        rows.append(clauses[name] | {"day": day, "answers": answers})
    write("differences", rows)
