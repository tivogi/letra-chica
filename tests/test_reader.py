"""What surrounds the model: numbers with their unit, words that must be in the clause, and doubts."""

import json

import pytest

from juicio.model import Answer
from juicio.numbers import daily_fine, quantities, said_in, unit_of
from juicio.reader import read, shown_in
from juicio.rules import kinds


@pytest.mark.parametrize(
    ("value", "unit", "text"),
    [
        (2, "months", "la suma equivalente a dos (2) meses de alquiler"),
        (1.5, "months", "pagando un mes y medio de alquiler"),
        (36, "months", "por tres años corridos"),
        (3, "months", "se abonará por trimestre adelantado"),
        (0.5, "months", "se paga cada quincena"),
        (0.25, "months", "por semana adelantada"),
        (1.5, "months", "por cuarenta y cinco días con fines de descanso"),
        (8, "months", "ocho alquileres mensuales"),
        (60, "days", "dentro de los 60 días"),
        (2, "days", "avisando con 48 horas"),
        (0, "days", "se devuelve en el acto"),
        (90, "days", "con tres meses de aviso"),
        (4.15, "percent", "equivalentes al 4,15 % del valor"),
        (10, "percent", "el diez por ciento de los alquileres"),
        (0.5, "percent", "el cinco por mil diario"),
        (36, "percent", "un treinta y seis por ciento anual"),
    ],
)
def test_a_number_counts_with_its_unit(value, unit, text):
    assert said_in(value, unit, text)


@pytest.mark.parametrize(
    ("value", "unit", "text"),
    [
        (10, "months", "se paga por mes adelantado, del primero al diez, por transferencia"),
        (5, "months", "antes del día 5 de cada mes"),
        (20, "months", "una bonificación del 20 %"),
        (3, "percent", "tres meses de alquiler"),
        (4, "months", "un mes"),
    ],
)
def test_a_number_for_something_else_does_not(value, unit, text):
    assert not said_in(value, unit, text)


def test_a_number_does_not_jump_over_another():
    assert quantities("entre dos y seis meses")["months"] >= {6}
    assert 2 not in quantities("entre dos y seis meses")["months"]


def test_daily_fines_in_rents():
    assert daily_fine("una multa diaria equivalente al triple del alquiler") == 10
    assert daily_fine("una multa diaria de cinco veces el alquiler proporcional") == pytest.approx(
        16.67
    )
    assert daily_fine("una multa equivalente al triple del alquiler mensual") is None


def test_every_number_field_has_a_unit():
    for kind in kinds().values():
        for name, field in kind.reads.items():
            if field.kind == "number":
                assert unit_of(name) or name == "days"


def test_words_must_be_in_the_clause():
    clause = "El  Locatario abonará  cuatro meses,\ncomo multa."
    assert (
        shown_in("el locatario abonara cuatro meses", clause)
        == "El  Locatario abonará  cuatro meses"
    )
    assert shown_in("el locatario deberá pagar seis meses", clause) == ""
    assert shown_in("dijo: cuatro meses, como multa. Fin", clause) == "cuatro meses,\ncomo multa."


class Fixed:
    """Answers from a list, and keeps what it was asked."""

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def ask(self, system, user, shape, *, limit=0):
        self.asked.append(user)
        return Answer(json.dumps(self.answers.pop(0)), 10, 5, 0.1)


CLAUSE = "El depósito será de un mes y el inquilino pagará las tasas."


def test_two_signs_are_enough():
    nothing = {"present": False, "words": "null", "months": 1, "gives_back": "not_said"}
    model = Fixed({"topics": ["deposit"]}, nothing, {"present": False, "words": ""})
    reading = read(model, CLAUSE)
    # Chosen and given away by its words: it stays. Only given away by its words: it does not.
    assert [p.kind for p in reading.points] == ["deposit"]
    assert reading.points[0].values["months"] == 1
    assert reading.cued == ("deposit", "taxes")
    assert reading.read == 30


def test_an_invented_number_is_dropped():
    said = {
        "present": True,
        "words": "El depósito será de un mes",
        "months": 6,
        "gives_back": "not_said",
    }
    reading = read(Fixed({"topics": ["deposit"]}, said, {"present": False, "words": ""}), CLAUSE)
    assert reading.points[0].values["months"] is None


def test_nothing_found_is_other():
    assert read(Fixed({"topics": ["other"]}), "Habrá un inventario.").points[0].kind == "other"


def test_a_cut_answer_does_not_break_the_reading():
    class Cut(Fixed):
        def ask(self, *a, **k):
            answer = super().ask(*a, **k)
            return answer if len(self.asked) == 1 else Answer(answer.text[:9], 1, 1, 0.1)

    reading = read(Cut({"topics": ["deposit"]}, {"present": True}, {"present": True}), CLAUSE)
    assert [p.kind for p in reading.points] == ["deposit"]
