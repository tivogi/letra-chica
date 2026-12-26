"""The hearing of the page, with a model made of paper and nothing on the network but this machine."""

import json
from datetime import date
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from letra_chica.debate import hearing
from letra_chica.debate.live import serve
from letra_chica.exam import DAYS
from letra_chica.law import unit
from letra_chica.model import Answer
from letra_chica.quotes import tidy
from letra_chica.rules import Point

LITERAL = "no puede requerirse del locatario"
DEPOSIT = [Point("deposit", "tres meses", {"months": 3})]
DAY = date(2021, 6, 1)


class Paper:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def ask(self, system, user, shape, **how):
        self.asked.append((system, user, shape, how))
        return Answer(json.dumps(self.answers.pop(0)), 100, 10, 1.5)


def says(quote, unit="1196.b"):
    return {"unit": unit, "quote": quote, "argument": "Porque sí."}


def decides(verdict):
    result = next(k for k, v in hearing.RESULT.items() if v == verdict)
    notes = {"clause_says": "tres meses", "law_says": "un mes"}
    return notes | {"unit": "1196.b", "result": result, "reason": "Porque sí."}


def steps(model, points=DEPOSIT, day=DAY, **contract):
    return list(hearing.hear(model, "Tres meses de depósito.", points, day, **contract))


def test_the_hearing_goes_step_by_step_and_the_table_has_the_last_word():
    model = Paper(says(LITERAL), says(LITERAL), decides("stands"))
    got = steps(model)
    assert [name for name, _ in got] == [
        "reader", "argument", "check", "argument", "check", "judge", "ruling",
    ]  # fmt: skip
    assert got[5][1]["verdict"] == "stands"
    assert (got[6][1]["verdict"], got[6][1]["units"]) == ("void", ["1196.b"])


def test_a_false_quote_is_struck_out_and_the_side_tries_once_more():
    model = Paper(
        says("nadie puede pedir un depósito"), says(LITERAL), says(LITERAL), decides("void")
    )
    checks = [(d["side"], d["reason"]) for name, d in steps(model) if name == "check"]
    assert checks == [("tenant", "not_literal"), ("tenant", "ok"), ("landlord", "ok")]
    assert "no están escritas" in model.asked[1][1]


def test_a_quote_that_our_own_limit_cuts_is_still_the_law():
    text = tidy(unit("1196.b", DAY).whole)[0:]
    cut = text[: hearing.LONGEST]
    assert cut[-1].isalpha() and text[hearing.LONGEST].isalpha(), "it stops inside a word"
    got = steps(Paper(says(cut), says(LITERAL), decides("void")))
    assert [d["reason"] for name, d in got if name == "check"] == ["ok", "ok"]


def test_what_was_struck_out_never_reaches_the_judge():
    false = says("nadie puede pedir un depósito")
    model = Paper(false, false, says(LITERAL), decides("void"))
    steps(model)
    assert "nadie puede pedir" not in model.asked[-1][1]
    assert "no encontró una norma" in model.asked[-1][1]


def test_the_law_of_the_example_does_not_exist(law):
    assert "900.1" in hearing.VOICE["tenant"]
    assert "bicicleta" not in " ".join(v.text for v in law["900"])


def test_the_model_never_reads_the_ruling():
    model = Paper(says(LITERAL), says(LITERAL), decides("void"))
    got = steps(model)
    asked = " ".join(system + user for system, user, *_ in model.asked)
    assert got[-1][1]["why"]["es"] not in asked


def test_two_dates_with_the_same_law_are_the_same_question():
    one, two = (
        Paper(*[says(LITERAL)] * 2, decides("void")),
        Paper(*[says(LITERAL)] * 2, decides("void")),
    )
    steps(one, day=date(2021, 6, 1))
    steps(two, day=date(2022, 3, 9))
    assert [a[:3] for a in one.asked] == [a[:3] for a in two.asked]


def test_it_runs_on_the_processor_unless_the_card_is_asked_for():
    model = Paper(says(LITERAL), says(LITERAL), decides("void"))
    steps(model)
    assert all(how["place"]["num_gpu"] == 0 for *_, how in model.asked)


def test_every_clause_of_the_page_has_law_to_read_on_every_date():
    for name in hearing.names():
        for day in DAYS.values():
            t = hearing.trial(name, date.fromisoformat(day))
            assert hearing.shelf(t["points"], t["day"]) or t["points"][0].kind == "other", (
                name,
                day,
            )


@pytest.fixture
def address():
    server = serve(Paper(says(LITERAL), says(LITERAL), decides("void")), port=0)
    Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_the_live_hearing_sends_each_step(address):
    ask = Request(
        f"{address}/hear?contract=agency&clause=a3&day=2021-06-01",
        headers={"Origin": "http://localhost:5302"},
    )
    with urlopen(ask, timeout=5) as reply:
        body = reply.read().decode()
    assert body.count("event: ") == 7 and "event: ruling" in body
    assert reply.headers["Access-Control-Allow-Origin"] == "http://localhost:5302"


@pytest.mark.parametrize(
    ("path", "origin", "code"),
    [
        ("/hear?contract=agency&clause=a3&day=2021-06-01", "https://example.com", 403),
        ("/hear?contract=agency&clause=nope&day=2021-06-01", "", 404),
        ("/hear?contract=agency&clause=a3&day=2010-01-01", "", 404),
        ("/../../etc/passwd", "", 404),
    ],
)
def test_the_live_hearing_answers_only_to_this_machine_and_its_contracts(
    address, path, origin, code
):
    with pytest.raises(HTTPError) as error:
        urlopen(Request(address + path, headers={"Origin": origin} if origin else {}), timeout=5)
    assert error.value.code == code
