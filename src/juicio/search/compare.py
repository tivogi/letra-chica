"""Does Postgres find the same articles as the scan in memory?

    docker compose up -d --wait
    python -m juicio.search.find       loads the law
    python -m juicio.search.compare

It uses the practice clauses whose vector is already known, so no model runs.
"""

import sys
import time
from datetime import date

from juicio.exam import DAYS, read
from juicio.search import store, ways
from juicio.search.vectors import key_of, remembered

FOUND = 6


def main() -> int:
    known = remembered()
    clauses = [row["clause"] for row in read("practice") if key_of(row["clause"]) in known]
    days = [date.fromisoformat(d) for d in DAYS.values()]
    ours = ways.find(ways.questions("clause", clauses, {}), days, FOUND)
    same, began = 0, time.perf_counter()
    with store.connect() as db:
        for (clause, day), articles in ours.items():
            rows = store.find(db, "", known[key_of(clause)], day, FOUND, words_weight=0)
            same += tuple(r["article"] for r in rows) == articles
    each = (time.perf_counter() - began) * 1000 / len(ours)
    print(
        f"{len(clauses)} clauses, {len(days)} dates: {same} of {len(ours)} equal, {each:.1f} ms each"
    )
    return same != len(ours)


if __name__ == "__main__":
    sys.exit(main())
