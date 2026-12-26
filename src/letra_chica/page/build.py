"""Everything the page shows, in one file: the law by date, the rules, the contracts and the exam.

    python -m letra_chica.page.build

The page has no server and no model. It works the rulings out from the same table that the exam
measured, so `web/tests/rulings.json` carries thousands of cases that both languages must answer
the same. `contracts/book.schema.json` describes the file.
"""

import json
import random
import re
import tomllib
from datetime import date
from importlib.resources import files

from letra_chica.corpus.fetch import pages
from letra_chica.corpus.units import units
from letra_chica.exam import DAYS
from letra_chica.law import ROOT, law
from letra_chica.quotes import tidy
from letra_chica.rules import Point, judge, kinds
from letra_chica.rules.judge import (
    ADHESION,
    ADHESION_ACT,
    ADHESION_WHY,
    CONSUMER,
    CONSUMER_ACT,
    CONSUMER_JUDGE,
    CONSUMER_WHY,
)
from letra_chica.rules.table import Kind, Rule, days
from letra_chica.rules.when import tree

BOOK = ROOT / "web" / "public" / "book.json"
CASES = ROOT / "web" / "tests" / "rulings.json"
TRIALS = ROOT / "trials"
DEBATE = "recorded-14b.json"  # the two sides, by the model that writes better
HEARD = "heard-7b.json"  # what the reader of this project answered about the same clauses
CUT = re.compile(r"[^\u0000-\u024f\u2010-\u20bf].*$", re.DOTALL)  # the model lost its language here
CHECKED = date(2026, 12, 25)  # the last day the official pages were read
LUCK = 6  # mixed cases for each kind, day, landlord and thing it reads after the first
ALWAYS = {*CONSUMER, *ADHESION}  # what is printed without being in the table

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
OTHER_PAGES = {
    "20.266": "l20266",
    "23.592": "l23592",
    "23.928": "l23928",
    "24.240": "l24240",
    "CPCCN": "cpccn",
    "CPCCN/684 bis": "l25488",
}


class Missing(ValueError):
    """The page would show something that nobody wrote."""


def words() -> dict:
    return tomllib.loads((files("letra_chica.page") / "english.toml").read_text("utf8"))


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
            out |= {u for rule in speaking(kind, day) for u in cited(rule)}
    return out


def cited(rule: Rule) -> set[str]:
    return {*rule.units, *([rule.struck_by] if rule.struck_by else [])}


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
            # Two articles can share a title: "1187. Definición" goes before "Definición".
            titles, own = english["titles"], f"{number}. {version.title}"
            if not {own, version.title} & set(titles):
                raise Missing(f"translate the title {version.title!r}")
            out.append(
                {
                    "unit": name,
                    "from": str(version.valid_from),
                    "to": version.valid_to and str(version.valid_to),
                    "argued": version.state == "disputed",
                    "act": version.act,
                    "title": {"es": version.title, "en": titles.get(own) or titles[version.title]},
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
            name in cited(rule) or name in ALWAYS
            for kind in kinds().values()
            for rule in speaking(kind, day)
        ):
            return False
    return True


def address(name: str, version) -> str:
    """The official page where that text can be read."""
    book, article = name.rpartition("/")[0], name.rpartition(".")[0]
    page = OTHER_PAGES.get(article) or OTHER_PAGES.get(book)
    if page and not version.act.startswith("Ley 27.831"):
        return pages()[page]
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
        for name in ("gives_up", "struck_by"):
            if said := getattr(rule, name):
                row[name] = said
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


def saved(name: str) -> dict | list:
    return json.loads((TRIALS / name).read_text("utf8"))


def contracts() -> list[dict]:
    """The clauses, what each one does, and what the two sides said when the trial was recorded.

    The words that are underlined were chosen by hand. The model read the same: a test compares the
    rulings of both readings on every date."""
    by_hand, told = saved("readings.json"), saved(DEBATE)
    out = []
    for contract in saved("contracts.json"):
        clauses = []
        for clause in contract["clauses"]:
            name = f"{contract['id']}/{clause['id']}"
            points = by_hand[name]
            whole = f"{clause['head']} {clause['text']}"
            for p in points:
                if p["words"] not in whole:
                    raise Missing(f"{name}: {p['words']!r} is not in the clause")
            said = {
                d: heard(day, date.fromisoformat(DAYS[d])) for d, day in told[name]["days"].items()
            }
            clauses.append(clause | {"points": [split(p) for p in points], "said": said})
        out.append(contract | {"clauses": clauses})
    return sorted(out, key=lambda contract: ORDER.index(contract["id"]))


def heard(day: dict, on: date) -> dict:
    """The hearing of a clause on a date: each try of the two sides, and the opinion of the AI judge."""
    judge = day["model_would_say"]
    out = {"arguments": spoken(day["arguments"], on), "model": judge["verdict"]}
    reason = {"es": judge.get("reason"), "en": judge.get("reason_english")}
    told = {"reason": {k: finished(v) for k, v in reason.items() if v}} if reason["es"] else {}
    if judge.get("seconds"):
        told["seconds"] = judge["seconds"]
    return out | ({"judge": told} if told else {})


def spoken(arguments: list[dict], on: date) -> list[dict]:
    """What a side said, once: a second try often repeats the first word for word."""
    out: list[dict] = []
    for a in arguments:
        if any(a["side"] == b["side"] and a["quote"] == b["quote"] for b in out):
            continue
        whole = {k: finished(a[k]) for k in ("argument", "english")}
        one = {k: a[k] for k in ("side", "unit", "quote", "reason")} | whole
        if a["reason"] == "not_literal" and half_a_word(a["unit"], a["quote"], on):
            one["reason"] = "cut"
        if a.get("seconds"):
            one["seconds"] = a["seconds"]
        out.append(one)
    return out


def half_a_word(name: str, quote: str, on: date) -> bool:
    """The quote is in the law, and the model ran out of room in the middle of a word. It does not
    count either, but the page cannot say that the law does not have it."""
    number = name.rpartition(".")[0]
    quote = tidy(quote)
    return any(
        quote in tidy(u.whole)
        for version in law().get(number, [])
        if version.rules_on(on)
        for u in units(number, version.text)
        if u.id == name
    )


def finished(text: str) -> str:
    """An answer that ran out of room says so."""
    text = CUT.sub("", text).strip()
    return text if text.endswith((".", "!", "?", '"', "”", "»")) else text.rstrip(",;: ") + "…"


def split(point: dict) -> dict:
    values = {k: v for k, v in point.items() if k not in ("kind", "words") and v is not None}
    return {"kind": point["kind"], "words": point["words"], "values": values}


# --- the same answers in both languages ------------------------------------------------------------


def cases() -> list[list]:
    """[kind, day, landlord, term, temporary, values, ruling, rule, part, law that decides, units,
    reason]. The landlord is a person, a business or a person with a printed form. The reason is there
    the first time that it is not the one of the rule as it is written."""
    rng, out, told = random.Random(7), [], set()
    for name, kind in kinds().items():
        options = {key: tries(kind, key) for key in kind.reads}
        waived = any(rule.gives_up for rule in kind.rules)
        for day in days().values():
            for landlord in ("person", "business", "form") if waived else ("person",):
                for values in readings(options, rng):
                    term, short = rng.choice([None, 1, 2, 3]), rng.random() < 0.2
                    r = judge(
                        [Point(name, values=values)],
                        day,
                        term_years=term,
                        temporary=short,
                        business=landlord == "business",
                        adhesion=landlord == "form",
                    ).rulings[0]
                    new = r.why["es"] not in told | {r.rule.why["es"]}
                    told.add(r.why["es"])
                    out.append(
                        [name, str(day), landlord, term, short, values, r.verdict,
                         kind.rules.index(r.rule), r.part, r.by, list(r.units),
                         r.why["es"] if new else ""]
                    )  # fmt: skip
    return out


def readings(options: dict[str, list], rng: random.Random) -> list[dict]:
    """What a clause could say: nothing, each thing alone, and mixes by luck."""
    out = [{}, *({key: value} for key, values in options.items() for value in values)]
    for _ in range(LUCK * (len(options) - 1)):
        mix = {key: rng.choice([None, *values]) for key, values in options.items()}
        out.append({key: value for key, value in mix.items() if value is not None})
    return out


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


def exam() -> dict:
    """The part of docs/evaluation.json that the page tells."""
    d = json.loads((ROOT / "docs" / "evaluation.json").read_text("utf8"))
    second = d["second"]
    shown = ("right", "interval", "void_missed", "lawful_struck", "tokens")
    return {
        "clauses": second["clauses"],
        "questions": second["questions"],
        "right": second["systems"]["project"]["count"],
        "interval": second["systems"]["project"]["interval"],
        "examiners": {k: second["examiners"][k] for k in ("same", "questions")},
        "first": {"questions": d["questions"], "right": d["systems"]["project"]["count"]},
        "quotes": {k: d["quotes"][k] for k in ("written", "false")},
        "systems": {name: {k: m[k] for k in shown} for name, m in d["systems"].items()},
    }


def book() -> dict:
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
        "consumer": {
            "units": list(CONSUMER),
            "why": CONSUMER_WHY,
            "judge": CONSUMER_JUDGE,
            "act": CONSUMER_ACT,
        },
        "adhesion": {"units": list(ADHESION), "why": ADHESION_WHY, "act": ADHESION_ACT},
        "contracts": contracts(),
        "exam": exam(),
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
