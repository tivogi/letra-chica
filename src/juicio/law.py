"""The law on a given day: every article that a rental clause can meet, cut in numbered units."""

from collections.abc import Iterator
from datetime import date
from functools import cache
from pathlib import Path

from juicio.corpus import history, special
from juicio.corpus.history import Version
from juicio.corpus.units import Unit, units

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


@cache
def law(raw: Path = RAW) -> dict[str, list[Version]]:
    return history.build(raw)[0] | special.build(raw)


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
    """The whole shelf with its dates, for people."""
    book = book or law()
    out = ["# The law by date", ""]
    for number in shelf(book):
        out.append(f"## {number}. {next(v.title for v in book[number] if v.text)}\n")
        for v in book[number]:
            until = v.valid_to or "today"
            out.append(f"**{v.valid_from} to {until}** ({v.act}) {v.state.replace('_', ' ')}\n")
            if v.note:
                out.append(f"_{v.note}_\n")
            for u in units(number, v.text) if v.state != "repealed" else []:
                out.append(f"- `{u.id}` {f'[{u.lead}] ' if u.lead else ''}{u.text}")
            out.append("")
    return "\n".join(out)
