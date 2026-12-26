import itertools
from datetime import date

import pytest

from letra_chica.corpus.units import units
from letra_chica.law import on, unit
from letra_chica.quotes import Reason, verify_quote

BEFORE, AFTER = date(2023, 12, 28), date(2023, 12, 29)
DEPOSIT = "por cantidad mayor del importe equivalente al primer mes de alquiler"
FREE = "Las partes pueden determinar libremente las cantidades y moneda"


def test_the_whole_code_is_there(law):
    assert [str(n) for n in range(1, 2672) if str(n) not in law] == []
    assert law["1"][0].title == "Fuentes y aplicación"  # not the first article of the act
    assert law["2671"][0].title == "Derecho aplicable"


def test_periods_follow_each_other_without_gaps(law):
    for chain in law.values():
        assert chain[-1].valid_to is None
        for one, next_one in itertools.pairwise(chain):
            assert one.valid_to == next_one.valid_from


def test_no_article_carries_the_title_of_the_next_chapter(law):
    for chain in law.values():
        for v in chain:
            assert not v.text.rstrip().endswith(("CAPITULO", "SECCION", "TITULO"))
            assert "Artículo sustituido" not in v.text and "B.O." not in v.text


def test_the_deposit_changes_with_the_decree(law):
    assert verify_quote(law, "1196", DEPOSIT, BEFORE).ok
    assert verify_quote(law, "1196", FREE, AFTER).ok
    late = verify_quote(law, "1196", DEPOSIT, AFTER)
    assert (late.ok, late.reason, late.hint) == (False, Reason.OTHER_DATE, "2020-07-01/2023-12-29")


def test_notice_to_pay_was_argued_about_for_three_years(law):
    quote = "el locador debe intimar fehacientemente al locatario"
    found = [
        verify_quote(law, "1222", quote, day).reason
        for day in (date(2021, 1, 1), date(2025, 1, 1), date(2026, 12, 15))
    ]
    assert found == [Reason.OK, Reason.DISPUTED, Reason.OK]


def test_penalties_never_changed(law):
    assert len(law["794"]) == 1


@pytest.mark.parametrize(
    ("article", "quote", "reason"),
    [
        ("1196", "Las partes pueden determinar libremente las cantidades y monedas", "not_literal"),
        ("1196", "Las partes no pueden determinar libremente las cantidades", "not_literal"),
        ("794", FREE, "other_article"),
        ("9999", FREE, "no_article"),
        ("1202", "El locador debe pagar las mejoras necesarias", "other_date"),
        ("1204", "cualquier frase que nadie escribió nunca", "repealed"),
        ("1196", "Las partes", "too_short"),
        ("1196", "partes pueden determinar libremente las cantida", "not_literal"),
    ],
)
def test_bad_quotes_say_why(law, article, quote, reason):
    assert verify_quote(law, article, quote, AFTER).reason == reason


def test_a_line_break_or_quotation_marks_are_not_a_change(law):
    assert verify_quote(law, "1.196", "“Las partes  pueden\n determinar libremente”", AFTER).ok


def test_where_the_quote_is(law):
    check = verify_quote(law, "1196", FREE, AFTER)
    assert law["1196"][-1].text[check.start : check.end] == FREE


def test_every_word_of_the_law_is_in_one_unit(law):
    for number, chain in law.items():
        for v in chain:
            cut = units(number, v.text)
            assert len({u.id for u in cut}) == len(cut)
            lead = next((u.lead for u in cut if u.lead), "")
            joined = sum(letters(u.text) for u in cut) + letters(lead)
            assert abs(letters(v.text) - joined) <= 40, number


def letters(text: str) -> int:
    return sum(c.isalnum() for c in text)


def test_an_item_is_never_printed_without_its_heading(law):
    deposit = unit("1196.b", date(2021, 6, 1))
    assert deposit.whole.startswith("Si el destino es habitacional, no puede requerirse")
    with pytest.raises(KeyError):
        unit("1196.b", date(2024, 8, 1))  # the decree wrote this article again without items


def test_the_other_laws_have_dates_too():
    assert on("27.551/13", date(2020, 6, 30)) is None
    assert "ajustes anuales" in on("27.551/14", date(2021, 6, 1)).text
    assert "seis (6) meses" in on("27.551/14", date(2023, 11, 15)).text
    assert on("27.551/14", date(2024, 8, 1)).state == "repealed"
    assert "caución real" in on("CPCCN/684 bis", date(2024, 8, 1)).text
    assert "caución juratoria" in on("CPCCN/684 bis", date(2026, 12, 20)).text
