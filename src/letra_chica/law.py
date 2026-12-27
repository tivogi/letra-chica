"""The law on a given day: every article that a rental clause can meet, cut in numbered units."""

import json
from collections.abc import Iterator
from dataclasses import asdict
from datetime import date
from functools import cache
from importlib.resources import files
from pathlib import Path

from letra_chica.corpus import history, special
from letra_chica.corpus.history import Version
from letra_chica.corpus.units import Unit, units

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
# What a rental contract touches: general rules, contracts, consumers, rentals, agents and sureties.
SHELF = [
    "7", "9", "10", "75", "389", "765", "766", "767", "768", "769", "770", "771", "772",
    *range(790, 805), *range(957, 966), *range(984, 990), *range(1092, 1097),
    *range(1117, 1123), *range(1187, 1227), *range(1345, 1356), *range(1574, 1599), "2239",
    "27.551/13", "27.551/14", "24.240/2", "24.240/37", "CPCCN/684 bis",
    "23.928/7", "23.928/10",
]  # fmt: skip
# What a reader of the law found missing after the first exam had been written. The rules and the second
# exam use it, but the first one and its rivals keep reading the shelf that its examiners had.
LATER = [
    "13", "24", "55", "886", "897", "904", "929", "944", "948", "1021", "1037", "1038", "1060", "1077",
    "1086", "1091", "1133", "1733", "1743", "2240", "20.266/33", "23.592/1", "27.551/15",
    "CPCCN/1", "CPCCN/2", "CPCCN/680 quáter",
]  # fmt: skip


SHORT = files("letra_chica.corpus") / "shelf.jsonl"


@cache
def law(raw: Path = RAW) -> dict[str, list[Version]]:
    """The whole Code when the official pages were downloaded. If not, the shelf, which comes with
    the project so that the rules, the page and the exam can be repeated without them."""
    if (raw / "ccc_vigente.html").exists():
        return history.build(raw)[0] | special.build(raw)
    return short()


def short() -> dict[str, list[Version]]:
    book: dict[str, list[Version]] = {}
    for line in SHORT.read_text("utf8").splitlines():
        row = json.loads(line)
        ends = row["valid_to"] and date.fromisoformat(row["valid_to"])
        version = Version(
            **row | {"valid_from": date.fromisoformat(row["valid_from"]), "valid_to": ends}
        )
        book.setdefault(version.article, []).append(version)
    return book


def shorten() -> str:
    """What `shelf.jsonl` has to say: the shelf and what came later."""
    book = law()
    rows = (asdict(v) for number in (*shelf(book), *LATER) for v in book[number])
    return "".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows)


def shelf(book: dict[str, list[Version]] | None = None) -> Iterator[str]:
    book = book or law()
    for number in map(str, SHELF):
        yield number
        yield from (key for key in (f"{number} bis", f"{number} ter") if key in book)


def on(number: str, day: date, book: dict[str, list[Version]] | None = None) -> Version | None:
    chain = (book or law()).get(number, [])
    return next((v for v in chain if v.rules_on(day)), None)


def unit(name: str, day: date, book: dict[str, list[Version]] | None = None) -> Unit:
    """ "1196.b" on a day. Raises when that unit did not exist then."""
    number = name.rpartition(".")[0]
    version = on(number, day, book)
    found = {u.id: u for u in units(number, version.text)} if version else {}
    if name not in found:
        raise KeyError(f"{name} is not in the law of {day}")
    return found[name]


def book_text(book: dict[str, list[Version]] | None = None) -> str:
    """The whole shelf with its dates, for people. What the examiners read."""
    book = book or law()
    out = ["# The law by date", ""]
    for number in (*shelf(book), *LATER):
        out.append(f"## {number}. {next(v.title for v in book[number] if v.text)}\n")
        for v in book[number]:
            until = v.valid_to or "today"
            out.append(f"**{v.valid_from} to {until}** ({v.act}) {v.state.replace('_', ' ')}\n")
            if v.note:
                out.append(f"_{v.note}_\n")
            if v.state != "repealed":
                out += [
                    f"- `{u.id}` {f'[{u.lead}] ' if u.lead else ''}{u.text}"
                    for u in units(number, v.text)
                ]
            out.append("")
    return "\n".join(out)
