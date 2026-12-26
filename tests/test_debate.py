"""The debate and the counting, with a model made of paper."""

import json
from datetime import date

import pytest

from letra_chica import score
from letra_chica.debate import graph
from letra_chica.debate.single import ids_of, several
from letra_chica.debate.words import SYSTEM, Case, law_text
from letra_chica.evaluate import term_years
from letra_chica.exam import DAYS
from letra_chica.model import Answer

CLAUSE = "El inquilino entrega tres meses de depósito."
LITERAL = "no puede requerirse del locatario"
FALSE = "nadie puede pedir jamás un depósito"


class Paper:
    """Says what it was told to say, in order, and remembers what it was asked."""

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def ask(self, system, user, shape, **how):
        self.asked.append((system, user, how))
        return Answer(json.dumps(self.answers.pop(0)), 100, 10, 0.1)


def says(quote, unit="1196.b"):
    return {"unit": unit, "quote": quote, "argument": "Porque sí."}


def ruling(verdict):
    return {"reason": "Porque sí.", "unit": "1196.b", "verdict": verdict}


@pytest.fixture
def case(law):
    return Case(CLAUSE, date(2021, 6, 1), articles=("1196", "958"))


def test_a_debate_with_true_quotes_takes_three_questions(case):
    model = Paper(says(LITERAL), says("Las partes son libres", "958.1"), ruling("void"))
    said, arguments = graph.debate(model, case)
    assert (said.verdict, len(model.asked), said.read) == ("void", 3, 300)
    assert [a["reason"] for a in arguments] == ["ok", "ok"]


def test_only_the_side_with_a_false_quote_speaks_again(case):
    true = says("Las partes son libres", "958.1")
    model = Paper(says(FALSE), true, says(LITERAL), ruling("void"))
    _, arguments = graph.debate(model, case)
    assert [(a["side"], a["reason"]) for a in arguments] == [
        ("tenant", "not_literal"),
        ("landlord", "ok"),
        ("tenant", "ok"),
    ]
    assert "no están escritas en la norma 1196.b" in model.asked[2][1]


def test_an_argument_with_two_false_quotes_never_reaches_the_judge(case):
    true = says("Las partes son libres", "958.1")
    model = Paper(says(FALSE), true, says(FALSE), ruling("stands"))
    graph.debate(model, case)
    assert FALSE not in model.asked[-1][1]
    assert "no encontró ninguna norma" in model.asked[-1][1]


def test_the_law_in_front_of_the_model_is_the_law_of_that_day(case):
    text = law_text(case.versions())
    assert "[1196.b]" in text and "al primer mes de alquiler" in text
    later = Case(CLAUSE, date(2024, 8, 1), articles=("1196",))
    assert "al primer mes de alquiler" not in law_text(later.versions())
    assert set(ids_of(case)) >= {"1196.a", "1196.b", "958.1"}


def test_the_commonest_of_several_answers_wins(case):
    model = Paper(*map(ruling, ["stands", "void", "void", "stands", "void"]))
    assert several(model, case, 5).verdict == "void"
    assert len({how["seed"] for _, _, how in model.asked}) == 5


def test_every_system_hears_the_same_first_words(case):
    model = Paper(says(LITERAL), says("Las partes son libres", "958.1"), ruling("void"))
    graph.debate(model, case)
    assert {system for system, _, _ in model.asked} == {SYSTEM}


@pytest.mark.parametrize(
    ("facts", "years"),
    [("plazo del contrato: 24 meses", 2), ("plazo: 3 años", 3), ("", None), ("es amigo", None)],
)
def test_reads_how_long_the_contract_lasts(facts, years):
    assert term_years(facts) == years


@pytest.mark.parametrize(
    ("said", "want", "right"),
    [
        (["1196.b"], ["1196.a"], True),
        (["Artículo 1196 del Código Civil y Comercial"], ["1196.b"], True),
        (["11960"], ["1196.b"], False),
        (["Ley 24.240, artículo 37"], ["24.240/37.b"], True),
        (["Ley 24.240, artículo 4"], ["24.240/37.b"], False),
        ([], ["1196.b"], False),
    ],
)
def test_knows_when_two_answers_cite_the_same_article(said, want, right):
    assert score.cites({"units": said}, want) is right


def test_counts():
    def row(name, *verdicts):
        answers = {
            d: {"verdict": v, "units": ["1196.b"], "read": 10, "written": 0}
            for d, v in zip(DAYS, verdicts, strict=True)
        }
        return {"id": name, "answers": answers}

    key = [row("a", *["void"] * 5), row("b", *["stands"] * 5)]
    said = {
        r["id"]: r["answers"] for r in [row("a", *["void"] * 4, "stands"), row("b", *["void"] * 5)]
    }
    got = score.measure(key, said)
    assert (got["count"], got["right"]) == (4, 0.4)
    assert (got["void_missed"], got["lawful_struck"], got["every_date"]) == (0.2, 1.0, 0.0)
    assert got["interval"][0] <= 0.4 <= got["interval"][1]
    assert got["by_answer"]["void"] == {"asked": 5, "right": 4}
    assert got["by_answer"]["stands"] == {"asked": 5, "right": 0}
    assert score.measure(key, score.commonest(key))["right"] == 0.5


def test_looking_at_the_date_is_a_higher_floor():
    def row(name, *verdicts):
        answers = {d: {"verdict": v, "units": []} for d, v in zip(DAYS, verdicts, strict=True)}
        return {"id": name, "answers": answers}

    key = [row(n, "void", "void", "void", "stands", "stands") for n in "ab"]
    assert score.measure(key, score.commonest(key))["right"] == 0.6
    assert score.measure(key, score.commonest(key, dated=True))["right"] == 1
