"""How well the reader does with the practice clauses. Prompts are adjusted here, never with the exam."""

import sys
from datetime import date

from letra_chica.exam import DAYS, read
from letra_chica.law import ROOT
from letra_chica.model import PROCESSOR, Model
from letra_chica.reader import ahead
from letra_chica.reader import read as read_clause
from letra_chica.rules import Point, judge


def main() -> None:
    model = Model(ROOT / "data" / "cache" / "answers.jsonl", place=PROCESSOR)
    only = set(sys.argv[1:])
    right_kinds = right_all = total = seconds = 0
    rows = [r for r in read("practice") if not only or r["id"] in only]
    ahead(model, [row["clause"] for row in rows])
    for row in rows:
        reading = read_clause(model, row["clause"])
        seconds += reading.seconds
        gold = [
            Point(p["kind"], values={k: v for k, v in p.items() if k != "kind"})
            for p in row["points"]
        ]
        a, b = {p.kind for p in reading.points}, {p.kind for p in gold}
        right_kinds += a == b
        term = 2.0
        same = [
            judge(
                list(reading.points),
                date.fromisoformat(d),
                term_years=term,
                business=row["business"],
            ).verdict
            == judge(gold, date.fromisoformat(d), term_years=term, business=row["business"]).verdict
            for d in DAYS.values()
        ]
        right_all += sum(same)
        total += len(same)
        if a != b or not all(same):
            got = {
                p.kind: {k: v for k, v in p.values.items() if v is not None} for p in reading.points
            }
            print(
                row["id"],
                "want",
                {p.kind: p.values for p in gold},
                "\n    got",
                got,
                "\n    picked",
                reading.picked,
                "cued",
                reading.cued,
                "same",
                "".join("x"[s:] or "." for s in same),
                flush=True,
            )
    print(f"topics {right_kinds}/{len(rows)}  rulings {right_all}/{total}  {seconds:.0f} s")


if __name__ == "__main__":
    main()
