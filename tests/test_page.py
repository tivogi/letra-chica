"""The page shows what the rules say and what was recorded. Nothing else."""

import json
from datetime import date

import pytest
from jsonschema import Draft202012Validator

from letra_chica.corpus.units import units
from letra_chica.exam import DAYS
from letra_chica.law import RAW, ROOT, SHORT, law, on, shorten
from letra_chica.page import build
from letra_chica.reader import understand
from letra_chica.rules import Point, judge


@pytest.fixture(scope="module")
def book():
    return build.book()


def test_the_files_of_the_page_are_the_ones_the_project_makes(book):
    assert build.BOOK.read_text("utf8") == build.text(book), "python -m letra_chica.page.build"
    assert build.CASES.read_text("utf8") == build.rows(build.cases())


def test_the_book_follows_its_schema(book):
    schema = json.loads((ROOT / "contracts" / "book.schema.json").read_text("utf8"))
    Draft202012Validator.check_schema(schema)
    errors = Draft202012Validator(schema).iter_errors(book)
    assert [f"{'/'.join(map(str, e.path))}: {e.message[:120]}" for e in errors] == []


def test_every_text_is_the_official_one_and_the_thread_ends_inside_it(book):
    for p in book["passages"]:
        version = on(p["unit"].rpartition(".")[0], date.fromisoformat(p["from"]))
        whole = {u.id: u.whole for u in units(version.article, version.text)}
        assert whole[p["unit"]] == p["text"]["es"]
        assert all(p["sewn"][k] in p["text"][k] for k in ("es", "en"))
    for kind in book["kinds"].values():
        for rule in kind["rules"]:
            for s in rule.get("sewn", []):
                there = [
                    p
                    for p in book["passages"]
                    if p["unit"] == s["unit"]
                    and p["from"] >= s["from"]
                    and p["from"] < min(rule["to"] or "9999", s["to"] or "9999")
                    and (p["to"] or "9999") > rule["from"]
                ]
                assert there
                assert all(s[k] in p["text"][k] for p in there for k in ("es", "en"))


def test_every_ruling_of_every_day_finds_its_law(book):
    def text(unit, day):
        return [
            p for p in book["passages"] if p["unit"] == unit and p["from"] <= day < (p["to"] or "9")
        ]

    for contract in book["contracts"]:
        for clause in contract["clauses"]:
            points = [Point(p["kind"], p["words"], p["values"]) for p in clause["points"]]
            for day in [*DAYS.values(), *(entry["from"] for entry in book["laws"])]:
                ruling = judge(
                    points,
                    date.fromisoformat(day),
                    term_years=contract["months"] / 12,
                    business=contract["business"],
                    adhesion=contract["adhesion"],
                )
                assert all(len(text(u, day)) == 1 for r in ruling.rulings for u in r.units)


def test_the_model_reads_the_contracts_of_the_page_like_we_do(book):
    """The page says so. What it answered was recorded; the checks around it are today's."""
    heard = build.saved(build.HEARD)
    dates = [*DAYS.values(), *(entry["from"] for entry in book["laws"])]
    for contract in book["contracts"]:
        case = {
            "term_years": contract["months"] / 12,
            "business": contract["business"],
            "adhesion": contract["adhesion"],
        }
        for clause in contract["clauses"]:
            said = heard[f"{contract['id']}/{clause['id']}"]
            text = f"{clause['head']} {clause['text']}"
            model = list(understand(text, said["picked"], said["heard"]))
            ours = [Point(p["kind"], p["words"], p["values"]) for p in clause["points"]]
            for day in map(date.fromisoformat, dates):
                a, b = judge(model, day, **case), judge(ours, day, **case)
                assert (a.verdict, a.part) == (b.verdict, b.part), (clause["id"], day)


def test_nothing_that_a_model_said_is_left_half_way(book):
    for contract in book["contracts"]:
        for clause in contract["clauses"]:
            assert set(clause["said"]) == set(DAYS)
            for day in clause["said"].values():
                assert {a["side"] for a in day["arguments"]} == {"tenant", "landlord"}
                for a in day["arguments"]:
                    assert a["argument"].endswith((".", "!", "?", "…", '"', "”", "»"))
                    assert a["english"] and not build.CUT.search(a["argument"] + a["english"])


def test_a_piece_that_falls_is_not_a_clause_that_falls():
    day = date(2021, 6, 1)
    two = judge([Point("deposit", values={"months": 2})], day)
    assert (two.verdict, two.part) == ("void", True)
    trapped = judge([Point("early_exit", values={"forbidden": True})], day)
    assert (trapped.verdict, trapped.part) == ("void", False)
    assert not judge([Point("deposit", values={"months": 1})], day).part


def test_the_short_copy_of_the_law_is_the_official_one():
    if not (RAW / "ccc_vigente.html").exists():
        pytest.skip("needs the official pages: python -m letra_chica.corpus.fetch")
    assert len(law()) > 2000
    assert SHORT.read_text("utf8") == shorten()
