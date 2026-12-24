"""Reads the rules and refuses a table that contradicts itself."""

import re
import tomllib
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from importlib.resources import files

from juicio.rules import when


class BrokenRules(ValueError):
    """The table cannot be used as it is."""


@dataclass(frozen=True)
class Rule:
    ruling: str
    units: tuple[str, ...]
    why: dict[str, str]
    act: dict[str, str]  # what the tenant can do
    start: date
    end: date | None
    condition: when.Condition | None = None
    cap: when.Condition | None = None
    gives_up: bool = False

    def rules_on(self, day: date) -> bool:
        return self.start <= day and (self.end is None or day < self.end)


@dataclass(frozen=True)
class Field:
    kind: str  # number, yes/no or choice
    ask: str
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Kind:
    name: str
    title: dict[str, str]
    says: str
    cues: tuple[re.Pattern, ...]
    reads: dict[str, Field]
    rules: tuple[Rule, ...] = field(repr=False)


FROM_THE_CASE = {"term_years"}
FIELD = re.compile(r"^(number|yes/no|one of: ([\w |]+)): (.+)$")
RULINGS = {"void", "disputed", "stands"}


@cache
def days() -> dict[str, date]:
    return _toml("days")


@cache
def kinds() -> dict[str, Kind]:
    return {name: _kind(name, table) for name, table in _toml("rules").items()}


def _toml(name: str) -> dict:
    return tomllib.loads((files("juicio.rules") / f"{name}.toml").read_text("utf8"))


def _kind(name: str, table: dict) -> Kind:
    reads = {key: _field(name, text) for key, text in table.get("reads", {}).items()}
    names = set(reads) | FROM_THE_CASE
    rules = tuple(_rule(name, row, names) for row in table["rule"])
    return Kind(
        name=name,
        title={"es": table["es"], "en": table["en"]},
        says=table["says"],
        cues=tuple(re.compile(c, re.IGNORECASE | re.DOTALL) for c in table["cues"]),
        reads=reads,
        rules=rules,
    )


def _field(kind: str, text: str) -> Field:
    found = FIELD.match(text)
    if not found:
        raise BrokenRules(f"{kind}: cannot understand the field {text!r}")
    what, options, ask = found.groups()
    if options:
        return Field("choice", ask, tuple(o.strip() for o in options.split("|")))
    return Field(what, ask)


def _rule(kind: str, row: dict, names: set[str]) -> Rule:
    if row["ruling"] not in RULINGS:
        raise BrokenRules(f"{kind}: {row['ruling']!r} is not a ruling")
    conditions = {key: when.parse(row[key], names) for key in ("when", "cap") if key in row}
    return Rule(
        ruling=row["ruling"],
        units=tuple(row["units"]),
        why={"es": row["why_es"], "en": row["why_en"]},
        act={k: row[f"do_{k}"] for k in ("es", "en") if f"do_{k}" in row},
        start=days()[row.get("from", "code")],
        end=days()[row["to"]] if "to" in row else None,
        condition=conditions.get("when"),
        cap=conditions.get("cap"),
        gives_up=row.get("gives_up", False),
    )
