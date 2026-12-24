"""Everything the page shows, in one file: the law by date, the rules, the contracts and the exam.

    python -m juicio.page.build

The page has no server and no model. It works the rulings out from the same table that the exam
measured, so `web/tests/rulings.json` carries thousands of cases that both languages must answer
the same. `contracts/book.schema.json` describes the file.
"""

import json
import random
import tomllib
from datetime import date
from importlib.resources import files
from itertools import product

from juicio.corpus.fetch import pages
from juicio.corpus.units import units
from juicio.exam import DAYS
from juicio.law import ROOT, law
from juicio.rules import Point, judge, kinds
from juicio.rules.judge import (
    ADHESION,
    ADHESION_ACT,
    ADHESION_WHY,
    CONSUMER,
    CONSUMER_ACT,
    CONSUMER_WHY,
    Ruling,
)
from juicio.rules.table import Kind, Rule, days
from juicio.rules.when import tree

BOOK = ROOT / "web" / "public" / "book.json"
CASES = ROOT / "web" / "tests" / "rulings.json"
TRIALS = ROOT / "trials"
RECORDED = "recorded.json"  # the run that the page tells
CHECKED = date(2026, 12, 24)  # the last day the official pages were read
LUCK = 12  # mixed cases for each kind, day and landlord
ALWAYS = {CONSUMER[0], *ADHESION}  # what is printed without being in the table

# What people call each one, and its official page
LAWS = {
    "code": ("Código de 2015", "Code of 2015", "ccc_original"),
    "27.551": ("Ley 27.551", "Law 27,551", "l27551"),
    "27.737": ("Ley 27.737", "Law 27,737", "l27737"),
    "70/2023": ("DNU 70/2023", "Decree 70/23", "dnu70"),
    "338/2025": ("Decreto 338/2025", "Decree 338/25", "ccc_vigente"),
    "27.831": ("Ley 27.831", "Law 27,831", "l27831"),
}
ORDER = ("usual", "agency", "owner")  # the contracts, as the page shows them
OTHER_PAGES = {"24.240": "l24240", "23.928": "l23928", "23.592": "l23592", "CPCCN": "l25488"}


class Missing(ValueError):
    """The page would show something that nobody wrote."""


def words() -> dict:
    return tomllib.loads((files("juicio.page") / "english.toml").read_text("utf8"))


# --- the law -------------------------------------------------------------------------------------


def regime(day: date) -> str:
    """The last law that had started by then."""
    return [name for name, start in days().items() if start <= day][-1]


def speaking(kind: Kind, day: date) -> list[Rule]:
    """The rules that can answer that day: nothing after one that always applies."""
    out = []
    for rule in kind.rules:
        if rule.rules_on(day):
            out.append(rule)
            if rule.condition is None:
                break
    return out


def printed() -> set[str]:
    """The units that a ruling can show."""
    out = set(ALWAYS)
    for kind in kinds().values():
        for day in days().values():
            out |= {u for rule in speaking(kind, day) for u in rule.units}
    return out


def passages(wanted: set[str]) -> list[dict]:
    """Each unit with its text by date, its translation and the words where the thread ends."""
    english = words()
    known = {(p["unit"], p["since"]): p for p in english["passage"]}
    used, out = set(), []
    for name in sorted(wanted):
        number = name.rpartition(".")[0]
        since = {}  # the first law with each text
        for version in law()[number]:
            text = next((u.whole for u in units(number, version.text) if u.id == name), None)
            if text is None or version.state == "repealed" or never_seen(version, name):
                continue
            key = name, since.setdefault(text, regime(max(version.valid_from, days()["code"])))
            if key not in known:
                raise Missing(f"translate {key}: {text}")
            row = known[key]
            used.add(key)
            for of, where in ((text, row["sewn"]), (row["en"], row["sewn_en"])):
                if where not in of:
                    raise Missing(f"{key}: {where!r} is not in the text")
            if version.title not in english["titles"]:
                raise Missing(f"translate the title {version.title!r}")
            out.append(
                {
                    "unit": name,
                    "from": str(version.valid_from),
                    "to": version.valid_to and str(version.valid_to),
                    "argued": version.state == "disputed",
                    "act": version.act,
                    "title": {"es": version.title, "en": english["titles"][version.title]},
                    "text": {"es": text, "en": row["en"]},
                    "sewn": {"es": row["sewn"], "en": row["sewn_en"]},
                    "url": address(name, version),
                }
            )
    if left := set(known) - used:
        raise Missing(f"translations of texts that no ruling prints: {sorted(left)}")
    return out


def never_seen(version, name: str) -> bool:
    """A text that was in force only while no rule cited it. Nobody needs its translation."""
    for day in days().values():
        if version.rules_on(day) and any(
            name in rule.units or name in ALWAYS
            for kind in kinds().values()
            for rule in speaking(kind, day)
        ):
            return False
    return True


def address(name: str, version) -> str:
    """The official page where that text can be read."""
    book = name.rpartition("/")[0]
    if book in OTHER_PAGES and not version.act.startswith("Ley 27.831"):
        return pages()[OTHER_PAGES[book]]
    if version.valid_to is None and not book:
        return pages()["ccc_vigente"]
    for law_name, (_, _, page) in LAWS.items():
        if version.act.partition(",")[0].endswith(f" {law_name}"):
            return pages()[page]
    return pages()["ccc_original"]


# --- the rules -----------------------------------------------------------------------------------


def rules_of(kind: Kind) -> list[dict]:
    out = []
    for n, rule in enumerate(kind.rules, 1):
        row = {
            "from": str(rule.start),
            "to": rule.end and str(rule.end),
            "ruling": rule.ruling,
            "units": list(rule.units),
            "why": rule.why,
            "act": rule.act,
        }
        for name in ("condition", "cap", "part"):
            if made := getattr(rule, name):
                row["when" if name == "condition" else name] = tree(made.text)
        if rule.gives_up:
            row["gives_up"] = True
        if places := stitches(kind.name, n, rule):
            row["sewn"] = places
        out.append(row)
    return out


def stitches(kind: str, n: int, rule: Rule) -> list[dict]:
    out = []
    for s in words()["stitch"]:
        start, stop = days()[s.get("since", "code")], days()[s["until"]] if "until" in s else None
        mine = s["kind"] == kind and s.get("rule", n) == n and s["unit"] in rule.units
        if mine and (rule.end is None or start < rule.end):
            out.append(
                {
                    "unit": s["unit"],
                    "from": str(start),
                    "to": stop and str(stop),
                    "es": s["sewn"],
                    "en": s["sewn_en"],
                }
            )
    return out


# --- the contracts -------------------------------------------------------------------------------


def recorded() -> dict:
    path = TRIALS / RECORDED
    return json.loads(path.read_text("utf8")) if path.exists() else {}


def contracts(told: dict) -> list[dict]:
    """The clauses, what each one does, and what the two sides said when the trial was recorded."""
    by_hand = json.loads((TRIALS / "readings.json").read_text("utf8"))
    out = []
    for contract in json.loads((TRIALS / "contracts.json").read_text("utf8")):
        clauses = []
        for clause in contract["clauses"]:
            name = f"{contract['id']}/{clause['id']}"
            heard = told.get(name)
            points = heard["points"] if heard else by_hand[name]
            whole = f"{clause['head']} {clause['text']}"
            for p in points:
                if p["words"] not in whole:
                    raise Missing(f"{name}: {p['words']!r} is not in the clause")
            row = clause | {"points": [split(p) for p in points]}
            if heard:
                row["said"] = {
                    d: {
                        "arguments": day["arguments"],
                        "model": day["model_would_say"]["verdict"],
                    }
                    for d, day in heard["days"].items()
                }
            clauses.append(row)
        out.append(contract | {"clauses": clauses})
    return sorted(out, key=lambda contract: ORDER.index(contract["id"]))


def split(point: dict) -> dict:
    values = {k: v for k, v in point.items() if k not in ("kind", "words") and v is not None}
    return {"kind": point["kind"], "words": point["words"], "values": values}


# --- the same answers in both languages ------------------------------------------------------------


def cases() -> list[list]:
    """[kind, day, landlord, term, values, ruling, rule, part, who gives the reason, cap]. The
    landlord is a person, a business or a person with a printed form."""
    rng, out = random.Random(7), []
    for name, kind in kinds().items():
        choices = {key: tries(kind, key) for key in kind.reads}
        for day in days().values():
            some = any(r.gives_up for r in kind.rules)
            for landlord in ("person", "business", "form") if some else ("person",):
                seen = [{}]
                seen += [{key: value} for key, options in choices.items() for value in options]
                every = list(product(*([None, *options] for options in choices.values())))
                for mix in rng.sample(every, min(LUCK, len(every))):
                    seen.append({k: v for k, v in zip(choices, mix, strict=True) if v is not None})
                for values in seen:
                    term = rng.choice([1, 2, 3])
                    r = judge(
                        [Point(name, values=values)],
                        day,
                        term_years=term,
                        business=landlord == "business",
                        adhesion=landlord == "form",
                    ).rulings[0]
                    cap = r.why["es"] if r.rule and r.rule.cap else ""
                    out.append(
                        [name, str(day), landlord, term, values, r.verdict,
                         kind.rules.index(r.rule), r.part, spoken_by(r), cap]
                    )  # fmt: skip
    return out


def spoken_by(ruling: Ruling) -> str:
    """Whose words explain it: the rule of the table, or one of the two that go before it."""
    if ruling.why is CONSUMER_WHY:
        return "consumer"
    return "adhesion" if ruling.why is ADHESION_WHY else "rule"


def tries(kind: Kind, key: str) -> list:
    field = kind.reads[key]
    if field.options:
        return list(field.options)
    if field.kind == "yes/no":
        return [True, False]
    limits = {
        n for rule in kind.rules if rule.condition for n in numbers(tree(rule.condition.text))
    }
    return sorted({x for n in limits for x in (n - 0.5, n, n + 1) if x >= 0} or {1})


def numbers(node: object) -> list[float]:
    if isinstance(node, list):
        return [n for part in node for n in numbers(part)]
    return [node] if isinstance(node, (int, float)) and not isinstance(node, bool) else []


# --- all together --------------------------------------------------------------------------------


def book() -> dict:
    told = recorded()
    exam = ROOT / "docs" / "evaluation.json"
    return {
        "checked": str(CHECKED),
        "days": DAYS,
        "laws": [
            {"name": name, "from": str(days()[name]), "es": es, "en": en, "url": pages()[page]}
            for name, (es, en, page) in LAWS.items()
        ],
        "passages": passages(printed()),
        "kinds": {
            name: {"title": kind.title, "rules": rules_of(kind)} for name, kind in kinds().items()
        },
        "consumer": {"units": [CONSUMER[0]], "why": CONSUMER_WHY, "act": CONSUMER_ACT},
        "adhesion": {"units": list(ADHESION), "why": ADHESION_WHY, "act": ADHESION_ACT},
        "contracts": contracts(told),
        "recorded": bool(told),
        "exam": json.loads(exam.read_text("utf8")) if exam.exists() else None,
    }


def text(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def rows(data: list) -> str:
    return "[\n" + ",\n".join(text(row).strip() for row in data) + "\n]\n"


def main() -> None:
    for path, body in ((BOOK, text(book())), (CASES, rows(cases()))):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, "utf8", newline="\n")
        print(path.relative_to(ROOT), f"{len(body.encode()) / 1000:.0f} KB")


if __name__ == "__main__":
    main()
