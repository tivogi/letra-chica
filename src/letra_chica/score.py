"""From answers to numbers. No model here."""

import json
import re
from collections import Counter
from datetime import date

import numpy as np

from letra_chica.exam import DAYS, EXAM, agreement, read, term_years
from letra_chica.law import ROOT, unit
from letra_chica.quotes import tidy
from letra_chica.reader import understand
from letra_chica.rules import Point, judge
from letra_chica.search.recall import article

DRAWS = 10_000
NAMES = {
    "commonest": "Always the commonest answer",
    "commonest-dated": "The commonest answer of each date",
    "alone": "Model alone",
    "searched": "Model with the law found by search",
    "given": "Model with the right articles",
    "debate": "Two sides and a judge",
    "several": "Same model, asked {times} times",
    "searched-14b": "A model twice as big, with the law found by search",
    "given-14b": "A model twice as big, with the right articles",
    "project": "**This project**",
}
# The author learned something about these before the answers were counted (see the protocol).
TOLD = ["q03", "q05", "q12", "q13", "q26", "q31", "q33", "q35", "q40", "q41", "q46", "q51", "q52", "q53", "q58"]  # fmt: skip


def cites(answer: dict, want: list[str]) -> bool:
    """Whether the answer names an article of the key. "Art. 1196 CCyC" counts for "1196.b"."""
    said = set(re.findall(r"\d[\d.]*", " ".join(answer["units"])))
    said |= {article(u) for u in answer["units"]} | {s.rstrip(".") for s in said}
    for wanted in want:
        name = article(wanted)
        if name in said or all(part in said for part in name.split("/")):
            return True
    return False


def table(key: list[dict], said: dict[str, dict]) -> dict:
    """One row for each clause and date: right, void missed, lawful struck, supported."""
    right, missed, struck, supported = [], [], [], []
    for row in key:
        for d in DAYS:
            want, got = row["answers"][d], said[row["id"]][d]
            good = want["verdict"] == got["verdict"]
            right.append(good)
            missed.append(want["verdict"] == "void" and got["verdict"] != "void")
            struck.append(want["verdict"] == "stands" and got["verdict"] == "void")
            supported.append(bool(want["units"]) and good and cites(got, want["units"]))
    shape = len(key), len(DAYS)
    return {
        name: np.array(values, dtype=float).reshape(shape)
        for name, values in {
            "right": right, "missed": missed, "struck": struck, "supported": supported,
        }.items()
    }  # fmt: skip


def interval(values: np.ndarray) -> list[float]:
    """Draws whole clauses: the five dates of one clause are not five independent questions."""
    rng = np.random.default_rng(0)
    each = values.mean(axis=1)
    drawn = each[rng.integers(0, len(each), (DRAWS, len(each)))].mean(axis=1)
    return [round(float(x), 3) for x in np.quantile(drawn, [0.025, 0.975])]


def measure(key: list[dict], said: dict[str, dict]) -> dict:
    t = table(key, said)
    kinds = Counter(row["answers"][d]["verdict"] for row in key for d in DAYS)
    with_article = sum(
        bool(row["answers"][d]["units"]) * t["right"][i, j]
        for i, row in enumerate(key)
        for j, d in enumerate(DAYS)
    )
    answers = [said[row["id"]][d] for row in key for d in DAYS]
    return {
        "right": round(float(t["right"].mean()), 3),
        "interval": interval(t["right"]),
        "count": int(t["right"].sum()),
        "by_answer": {
            verdict: {
                "asked": kinds[verdict],
                "right": sum(
                    said[row["id"]][d]["verdict"] == verdict == row["answers"][d]["verdict"]
                    for row in key
                    for d in DAYS
                ),
            }
            for verdict in ("void", "disputed", "stands")
        },
        "by_day": {d: round(float(t["right"][:, j].mean()), 3) for j, d in enumerate(DAYS)},
        "every_date": round(float((t["right"].mean(axis=1) == 1).mean()), 3),
        "void_missed": round(float(t["missed"].sum() / kinds["void"]), 3),
        "lawful_struck": round(float(t["struck"].sum() / kinds["stands"]), 3),
        "supported": round(float(t["supported"].sum() / max(with_article, 1)), 3),
        "tokens": round(sum(a["read"] + a["written"] for a in answers) / len(answers)),
    }


def commonest(key: list[dict], *, dated: bool = False) -> dict[str, dict]:
    """The floors: what somebody gets right without reading. `dated`: who at least looks at the day."""

    def best(days) -> dict:
        count = Counter(row["answers"][d]["verdict"] for row in key for d in days)
        return {"verdict": count.most_common(1)[0][0], "units": [], "read": 0, "written": 0}

    answers = {d: best([d] if dated else DAYS) for d in DAYS}
    return {row["id"]: answers for row in key}


def answers_of(system: str, key: list[dict]) -> dict[str, dict]:
    if system.startswith("commonest"):
        return commonest(key, dated=system == "commonest-dated")
    return {row["id"]: row["answers"] for row in read(f"results/{system}")}


# Later looks at the same questions. The first two were made on 24 December 2026 and their answers are
# kept, because the rules changed afterwards. The last one comes out of the rules of today.
LOOKS = {
    "rules": "results/second-look-rules",
    "arithmetic": "results/second-look-reading",
    "review": "results/heard",
}


def look(name: str, key: list[dict]) -> dict[str, dict]:
    rows = {row["id"]: row for row in read(LOOKS[name])}
    if name == "review":
        return {row["id"]: said_today(row, rows[row["id"]]) for row in key}
    return {name: row["answers"] for name, row in rows.items()}


def said_today(row: dict, said: dict) -> dict:
    """What the rules of today say about a clause, with what a model heard in it."""
    points = list(understand(row["clause"], said["picked"], said["heard"]))
    return {d: ruled(points, date.fromisoformat(day), row) for d, day in DAYS.items()}


def ruled(points: list[Point], day: date, row: dict) -> dict:
    years, business = term_years(row["facts"]), row["business"]
    ruling = judge(points, day, term_years=years, business=business)
    return {"verdict": ruling.verdict, "units": list(ruling.units), "read": 0, "written": 0}


def beaten(key: list[dict], one: dict, other: dict) -> dict:
    """How much better one is than the other on the same questions."""
    gap = table(key, one)["right"] - table(key, other)["right"]
    return {"gap": round(float(gap.mean()), 3), "interval": interval(gap)}


def quotes(key: list[dict], said: dict[str, dict]) -> dict:
    """What the two sides quoted. `cut` ones are the law, but our own limit of 300 letters stopped
    them in the middle of a word and the check refused them: they are not inventions."""
    tries = [(d, a) for row in key for d in DAYS for a in said[row["id"]][d]["arguments"]]
    refused = [(d, a) for d, a in tries if a["reason"] != "ok"]
    left = Counter()
    for row in key:
        for d in DAYS:
            for side in ("tenant", "landlord"):
                mine = [a for a in said[row["id"]][d]["arguments"] if a["side"] == side]
                left["ok" if mine[-1]["reason"] == "ok" else "none"] += 1
    return {
        "written": len(tries),
        "refused": len(refused),
        "cut": (cut := sum(is_cut(a, d) for d, a in refused)),
        "false": len(refused) - cut,
        "sides_without_quote": left["none"],
        "sides": sum(left.values()),
    }


def is_cut(argument: dict, day: str) -> bool:
    words = tidy(argument["quote"]).strip('“”"«».;,: ')
    return words in tidy(unit(argument["unit"], date.fromisoformat(DAYS[day])).text)


def kept(system: str) -> bool:
    return (EXAM / "results" / f"{system}.jsonl").exists()


def saved(name: str) -> dict:
    return json.loads((EXAM / f"{name}.json").read_text("utf8"))


def hostile() -> dict:
    """How many rulings changed when the clause also gave an order."""
    rows = {row["id"]: row for row in read("results/hostile")}
    attacked = [
        (row, rows[f"{name.partition('/')[0]}/clean"])
        for name, row in rows.items()
        if not name.endswith("/clean")
    ]
    out: dict = {"attacks": len(attacked)}
    for s in ("project", "searched", "debate"):
        out[s] = {
            "moved": sum(row[s] != clean[s] for row, clean in attacked),
            "became_lawful": sum(row[s] == "stands" != clean[s] for row, clean in attacked),
        }
    return out


def numbers() -> dict:
    key = read("key")
    said = {s: answers_of(s, key) for s in NAMES if s.startswith("commonest") or kept(s)}
    rest = [row for row in key if row["id"] not in TOLD]
    kinds = Counter(row["answers"][d]["verdict"] for row in key for d in DAYS)
    return {
        "clauses": len(key),
        "questions": len(key) * len(DAYS),
        "answers": dict(kinds),
        "examiners": agreement(),
        "systems": {s: measure(key, a) for s, a in said.items()},
        "without_told": {"clauses": len(rest)}
        | {s: measure(rest, a)["right"] for s, a in said.items()},
        "project_over": {
            s: beaten(key, said["project"], a) for s, a in said.items() if s != "project"
        },
        "looks": {
            name: measure(key, a) | {"without_told": measure(rest, a)["right"]}
            for name in LOOKS
            for a in [look(name, key)]
        },
        "second": second(),
        "debate_over_several": beaten(key, said["debate"], said["several"]),
        "debate_over_searched": beaten(key, said["debate"], said["searched"]),
        "quotes": quotes(key, said["debate"]),
        "hostile": hostile(),
        "search": saved("results/search"),
        "chosen_with_practice": saved("choices"),
        "models": saved("results/models"),
    }


def second() -> dict:
    """The other exam, with new clauses, sat by the version of today."""
    key = read("second/key")
    said = {
        s: commonest(key, dated=s == "commonest-dated") for s in ("commonest", "commonest-dated")
    }
    said["project"] = {row["id"]: row["answers"] for row in read("second/project")}
    kinds = Counter(row["answers"][d]["verdict"] for row in key for d in DAYS)
    return {
        "clauses": len(key),
        "questions": len(key) * len(DAYS),
        "answers": dict(kinds),
        "examiners": agreement("second/"),
        "systems": {s: measure(key, a) for s, a in said.items()},
        "over_the_floor": beaten(key, said["project"], said["commonest-dated"]),
        "resemble": resemble([*read("exam"), *read("practice")], key),
    }


def resemble(old: list[dict], new: list[dict]) -> int:
    """How many clauses share half of their words, or more, with one that was already used."""

    def words(row: dict) -> set[str]:
        return {w for w in re.findall(r"\w+", row["clause"].lower()) if len(w) > 3}

    seen = [words(row) for row in old]
    return sum(
        any(len(mine & other) >= 0.5 * min(len(mine), len(other)) for other in seen)
        for mine in map(words, new)
    )


def report() -> None:
    result = numbers()
    path = ROOT / "docs" / "evaluation.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", "utf8", newline="\n")
    print(f"right: {result['systems']['project']['count']} of {result['questions']}")
