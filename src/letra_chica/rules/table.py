"""Reads the rules and refuses a table that contradicts itself."""

import re
import tomllib
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from importlib.resources import files

from letra_chica.rules import when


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
    gives_up: bool | str = False  # "judge": the law itself lets people agree otherwise
    struck_by: str | None = None  # the paragraph of the consumer law, when it is not the usual one
    part: when.Condition | None = None  # when only a piece of the clause falls

    def rules_on(self, day: date) -> bool:
        return self.start <= day and (self.end is None or day < self.end)


@dataclass(frozen=True)
class Field:
    kind: str  # number, yes/no or choice
    ask: str
    options: tuple[str, ...] = ()
    near: tuple[re.Pattern, ...] = ()  # it only counts if the clause has one of these
    yes: tuple[re.Pattern, ...] = ()  # the clause says so in these words
    unless: tuple[re.Pattern, ...] = ()  # these words give it another meaning


@dataclass(frozen=True)
class Kind:
    name: str
    title: dict[str, str]
    says: str
    cues: tuple[re.Pattern, ...]
    needs: tuple[re.Pattern, ...]  # without any of these words it cannot be about this
    reads: dict[str, Field]
    rules: tuple[Rule, ...] = field(repr=False)


FROM_THE_CASE = {"term_years", "temporary"}
FIELD = re.compile(r"^(number|yes/no|one of: ([\w |]+)): (.+)$")
RULINGS = {"void", "disputed", "stands"}


@cache
def days() -> dict[str, date]:
    return _toml("days")


@cache
def kinds() -> dict[str, Kind]:
    return {name: _kind(name, table) for name, table in _toml("rules").items()}


def _toml(name: str) -> dict:
    return tomllib.loads((files("letra_chica.rules") / f"{name}.toml").read_text("utf8"))


def _kind(name: str, table: dict) -> Kind:
    words = dict(_toml("words").get(name, {}))
    needs = words.pop("needs", [])
    reads = {
        key: _field(name, text, words.pop(key, {})) for key, text in table.get("reads", {}).items()
    }
    if words:
        raise BrokenRules(f"{name}: words for fields that do not exist: {sorted(words)}")
    names = set(reads) | FROM_THE_CASE
    rules = tuple(_rule(name, row, names) for row in table["rule"])
    return Kind(
        name=name,
        title={"es": table["es"], "en": table["en"]},
        says=table["says"],
        cues=_patterns(table["cues"]),
        needs=_patterns(needs),
        reads=reads,
        rules=rules,
    )


def _patterns(texts: list[str]) -> tuple[re.Pattern, ...]:
    return tuple(re.compile(t, re.IGNORECASE | re.DOTALL) for t in texts)


def _field(kind: str, text: str, words: dict) -> Field:
    found = FIELD.match(text)
    if not found:
        raise BrokenRules(f"{kind}: cannot understand the field {text!r}")
    what, options, ask = found.groups()
    hints = {name: _patterns(words.get(name, [])) for name in ("near", "yes", "unless")}
    if options:
        return Field("choice", ask, tuple(o.strip() for o in options.split("|")), **hints)
    return Field(what, ask, **hints)


def _rule(kind: str, row: dict, names: set[str]) -> Rule:
    if row["ruling"] not in RULINGS:
        raise BrokenRules(f"{kind}: {row['ruling']!r} is not a ruling")
    if row.get("gives_up", False) not in (True, False, "judge"):
        raise BrokenRules(f"{kind}: gives_up cannot be {row['gives_up']!r}")
    if row.get("part") is True:
        row = row | {"part": "1 == 1"}
    conditions = {key: when.parse(row[key], names) for key in ("when", "cap", "part") if key in row}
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
        struck_by=row.get("struck_by"),
        part=conditions.get("part"),
    )
