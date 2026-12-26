"""Every article with the days it was in force.

The two official copies of the Code give the first and the last text. The acts
in between give the rest. Each chain must end, word for word, in the text that
is in force today: if it does not, something was missed and the load stops.
"""

import hashlib
import tomllib
from dataclasses import dataclass, replace
from datetime import date
from importlib.resources import files
from pathlib import Path

from letra_chica.corpus.amend import amendments
from letra_chica.corpus.split import Article, split_code


class BrokenHistory(ValueError):
    pass


@dataclass(frozen=True)
class Version:
    article: str
    title: str
    text: str
    valid_from: date
    valid_to: date | None
    act: str
    state: str  # in_force, repealed or disputed
    note: str = ""

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode()).hexdigest()

    def rules_on(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)


def acts() -> dict:
    return tomllib.loads((files("letra_chica.corpus") / "acts.toml").read_text("utf8"))


def build(raw: Path) -> tuple[dict[str, list[Version]], dict]:
    table = acts()
    code = table["code"]

    def page(name: str) -> bytes:
        return (raw / f"{name}.html").read_bytes()

    first, last = split_code(page(code["original"])), split_code(page(code["current"]))
    changes: dict[str, list[tuple[date, str, Article | None]]] = {}
    for act in table["acts"].values():
        for number, (own, new) in (amendments(page(act["page"])) if "page" in act else {}).items():
            if number in first or number in last:
                label = f"{act['name']}, artículo {own}"
                changes.setdefault(number, []).append((act["in_force"], label, new))
    for extra in table.get("single", []):
        # Acts that changed one article once: the text after them is today's text.
        for number in extra["articles"]:
            changes.setdefault(number, []).append((extra["in_force"], extra["name"], last[number]))
    slips = {slip["article"] for slip in table.get("slip", [])}
    doubts = {doubt["article"]: doubt for doubt in table.get("disputed", [])}

    history, broken = {}, []
    for number in last:
        chain: list[Version] = []
        if number in first:
            old = last[number] if number in slips else first[number]
            chain.append(
                Version(
                    number, old.title, old.text, code["in_force"], None, code["act"], "in_force"
                )
            )
        for day, label, new in sorted(changes.get(number, []), key=lambda c: c[0]):
            if chain:
                chain[-1] = until(chain[-1], day)
            state = "in_force" if new and new.text else "repealed"
            title, text = (new.title, new.text) if new else ("", "")
            chain.append(Version(number, title, text, day, None, label, state))
        if number in doubts:
            chain = with_doubt(chain, doubts[number])
        if (chain[-1].title, chain[-1].text) != (last[number].title, last[number].text):
            broken.append(number)
        history[number] = chain
    if broken:
        raise BrokenHistory(f"these articles do not end in today's text: {', '.join(broken)}")
    same = sum(len(chain) == 1 for chain in history.values())
    return history, {
        "articles": len(history),
        "never_changed": same,
        "changed": len(history) - same,
    }


def until(version: Version, day: date) -> Version:
    return replace(version, valid_to=day)


def with_doubt(chain: list[Version], doubt: dict) -> list[Version]:
    """A period where the text itself is argued about keeps the official copy, and says so."""
    start, stop = doubt["from"], doubt.get("to")
    out = []
    for v in chain:
        if v.valid_from >= start or (v.valid_to is not None and v.valid_to <= start):
            out.append(v)
            continue
        argued = {"act": doubt["act"], "state": "disputed", "note": doubt["why"]}
        out += [until(v, start), replace(v, valid_from=start, valid_to=stop, **argued)]
        if stop is not None and v.valid_to != stop:
            out.append(replace(v, valid_from=stop))
    return out
