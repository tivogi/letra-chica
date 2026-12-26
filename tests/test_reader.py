"""What surrounds the model: numbers with their unit, words that must be in the clause, and doubts."""

import json

import pytest

from letra_chica.model import Answer
from letra_chica.numbers import daily_fine, meant, quantities, said_in, unit_of
from letra_chica.reader import read, shown_in, understand
from letra_chica.rules import kinds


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


@pytest.mark.parametrize(
    ("value", "unit", "text", "written"),
    [
        (0.03, "percent", "una multa del tres por ciento (3%) por cada día de atraso", 3),
        (24, "months", "un depósito equivalente a dos meses de alquiler", 2),
        (2, "months", "un depósito equivalente a dos meses de alquiler", 2),
        (6, "months", "un depósito", None),  # invented
        (6, "months", "de uno a dos meses, o cinco meses si hay mora", None),  # which one?
        (10, "months", "se paga por mes adelantado, del primero al diez", None),
    ],
)
def test_the_number_is_the_one_of_the_clause(value, unit, text, written):
    assert meant(value, unit, text) == written


def test_an_invented_number_is_dropped():
    said = {"present": True, "words": "El depósito se entrega", "months": 6, "gives_back": None}
    points = understand("El depósito se entrega al firmar.", ["deposit"], {"deposit": said})
    assert points[0].values["months"] is None


@pytest.mark.parametrize(
    ("clause", "excluded"),
    [
        ("Queda prohibido el ingreso de niños como convivientes.", True),
        ("No se admiten familias con hijos.", True),
        ("No se prohíbe que vivan niños.", False),
        ("Queda prohibido tener perros.", False),
    ],
)
def test_children_are_not_left_to_the_model(clause, excluded):
    said = {"present": True, "words": clause, "children_or_dependants": False}
    points = understand(clause, ["excludes_people"], {"excludes_people": said})
    assert points[0].values["children_or_dependants"] is excluded


def test_a_topic_that_nobody_asked_about_is_left_out():
    """Answers recorded before a word pattern existed can still be read."""
    said = {"present": True, "words": "El depósito será de un mes", "months": 1}
    assert [p.kind for p in understand(CLAUSE, ["deposit"], {"deposit": said})] == ["deposit"]


def test_nothing_found_is_other():
    assert read(Fixed({"topics": ["other"]}), "Habrá un inventario.").points[0].kind == "other"


def test_a_cut_answer_does_not_break_the_reading():
    class Cut(Fixed):
        def ask(self, *a, **k):
            answer = super().ask(*a, **k)
            return answer if len(self.asked) == 1 else Answer(answer.text[:9], 1, 1, 0.1)

    reading = read(Cut({"topics": ["deposit"]}, {"present": True}, {"present": True}), CLAUSE)
    assert [p.kind for p in reading.points] == ["deposit"]
