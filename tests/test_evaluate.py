"""What is decided before the exam, and what the exam hands to each system."""

import json
from datetime import date

import numpy as np
import pytest

from letra_chica import evaluate, score
from letra_chica.exam import DAYS
from letra_chica.law import ROOT, on
from letra_chica.model import Model
from letra_chica.search import ways
from letra_chica.search.recall import recall

DAY = date(2021, 6, 1)


@pytest.fixture
def meanings(monkeypatch):
    """Each text means its own first number, so the nearest one is known."""

    def of_texts(texts, **_):
        out = {}
        for key, text in texts.items():
            word = next((w for w in ("depósito", "domicilio") if w in text.lower()), "")
            out[key] = {"depósito": [1.0, 0.0], "domicilio": [0.0, 1.0]}.get(word, [0.6, -0.8])
        return out

    monkeypatch.setattr(ways.vectors, "of_texts", of_texts)


def test_search_only_finds_the_law_of_that_day(law, meanings):
    asked = ways.questions("clause", ["Tres meses de depósito."], {})
    found = ways.find(asked, [DAY, date(2024, 8, 1)], 200)
    for (_, day), articles in found.items():
        assert len(articles) == len(set(articles))
        assert all(on(a, day).state != "repealed" for a in articles)


def test_two_ways_together_are_the_direction_between_them(meanings):
    both = ways.questions("clause and names", ["depósito"], {"depósito": "domicilio"})
    assert np.allclose(both["depósito"], [2**-0.5, 2**-0.5])


def test_recall_counts_only_questions_with_an_article():
    found = {("a", DAY): ("1", "2", "3", "4"), ("b", DAY): ("9",)}
    questions = [("a", DAY, {"4"}), ("b", DAY, set())]
    assert recall(questions, found, (3, 4)) == {"first_3": 0.0, "first_4": 1.0}


def test_a_memory_cut_by_a_power_failure_is_still_read(tmp_path):
    memory = tmp_path / "answers.jsonl"
    memory.write_text('["k", ["{}", 1, 1, 0.1]]\n["cut", ["{', encoding="utf8")
    assert list(Model(memory).answers) == ["k"]


def test_the_right_articles_do_not_give_the_answer_away(law, meanings, monkeypatch):
    """A clause that is lawful one day still comes with the articles of its other days."""
    answers = {
        d: {"verdict": "void" if d < "D" else "stands", "units": ["1196.b"] if d < "D" else []}
        for d in DAYS
    }
    row = {"id": "x", "clause": "Depósito.", "facts": "", "business": False, "answers": answers}
    given = evaluate.cases(None, [row], "clause")["given"]
    assert {given["x", d].articles for d in DAYS} == {("1196",)}


def test_the_bigger_model_keeps_its_answers_apart():
    assert evaluate.tag(Model()) == ""
    assert evaluate.tag(Model(name="qwen2.5:14b-instruct")) == "-14b"
    assert {"searched-14b", "given-14b"} <= set(score.NAMES)


def test_the_contracts_of_the_page_are_whole():
    book = json.loads((ROOT / "trials" / "contracts.json").read_text("utf8"))
    names = [c["id"] for contract in book for c in contract["clauses"]]
    assert len(names) == len(set(names)) == 25
    for contract in book:
        assert evaluate.term_years(f"plazo del contrato: {contract['months']} meses") >= 1
        assert all(c["text"] and c["en"] and c["head"] for c in contract["clauses"])
