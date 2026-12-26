"""The rules as a table: every day has an answer, and every answer has law behind it."""

from datetime import date, timedelta

import pytest

from letra_chica.law import law, on, unit
from letra_chica.rules import Point, judge, kinds
from letra_chica.rules.judge import legal_term
from letra_chica.rules.table import days
from letra_chica.rules.when import BadCondition, parse

EDGES = sorted(days().values())
CASE = ("term_years", "business", "adhesion")
A, B, C, D, E = map(
    date.fromisoformat, ("2018-03-01", "2021-06-01", "2023-11-15", "2024-08-01", "2026-12-20")
)


def speaking(kind, day):
    """The rules that can give an answer that day: nothing after one that always applies."""
    out = []
    for rule in kind.rules:
        if rule.rules_on(day):
            out.append(rule)
            if rule.condition is None:
                break
    return out


def verdicts(kind, days_=(A, B, C, D, E), **values):
    case = {k: values.pop(k) for k in CASE if k in values}
    return [judge([Point(kind, values=values)], day, **case).verdict for day in days_]


@pytest.mark.parametrize("day", [d + timedelta(n) for d in EDGES for n in (0, 400)])
def test_every_rule_cites_law_that_was_there_that_day(day):
    for name, kind in kinds().items():
        for rule in speaking(kind, day):
            for cited in rule.units:
                assert unit(cited, day).whole, name
                state = on(cited.rpartition(".")[0], day).state
                assert state != "repealed"
                # What is argued about can only support a ruling that says so, or one that lets
                # the clause stand.
                assert state == "in_force" or rule.ruling != "void", (name, cited, day)


@pytest.mark.parametrize("day", EDGES)
def test_every_kind_always_has_an_answer(day):
    for name in kinds():
        assert judge([Point(name)], day).verdict in ("void", "disputed", "stands")


def test_rules_that_say_something_new_say_it_in_both_languages():
    for name, kind in kinds().items():
        assert kind.title["es"] and kind.title["en"]
        for rule in kind.rules:
            assert set(rule.act) in (set(), {"es", "en"}), name
            assert rule.act or rule.ruling != "void", name
            for text in (*rule.why.values(), *rule.act.values()):
                assert text.endswith(".") and len(text) < 230, text


def test_deposits_follow_the_law_of_each_day():
    assert verdicts("deposit", months=3) == ["void", "void", "void", "stands", "stands"]
    assert verdicts("deposit", months=3, term_years=3)[0] == "stands"
    assert verdicts("deposit", months=1) == ["stands"] * 5
    assert verdicts("deposit", months=1, gives_back="same_pesos")[1] == "void"
    ruling = judge([Point("deposit", values={"months": 4})], A, term_years=2).rulings[0]
    assert "2 meses" in ruling.why["es"] and "2 months" in ruling.why["en"]


def test_what_is_argued_about_is_not_decided():
    assert verdicts("taxes") == ["stands", "void", "void", "disputed", "disputed"]
    assert verdicts("payment_demand", days=5) == ["void", "void", "void", "disputed", "void"]
    # Whichever text of article 75 ruled in 2024, an electronic address can be agreed.
    assert verdicts("electronic_address") == ["stands"] * 5


def test_the_exact_day_the_law_changes():
    last, first = date(2023, 12, 28), date(2023, 12, 29)
    assert verdicts("deposit", (last, first), months=2) == ["void", "stands"]


def test_some_things_never_change():
    assert set(verdicts("excludes_people", children_or_dependants=True)) == {"void"}
    assert set(verdicts("self_help", takes_it_back=True)) == {"void"}
    assert set(verdicts("guarantor_extension", renewals_too=True)) == {"void"}
    assert set(verdicts("guarantor_waiver")) == {"stands"}


def test_a_business_cannot_make_tenants_give_up_rights():
    exits = {"forbidden": True}
    assert verdicts("early_exit", (D, E), **exits) == ["disputed", "disputed"]
    assert verdicts("early_exit", (D, E), business=True, **exits) == ["void", "void"]
    assert verdicts("early_exit", (D, E), fee_percent=30) == ["stands", "stands"]
    assert verdicts("early_exit", (D, E), business=True, fee_percent=30) == ["void", "void"]
    # A price is not a right: the consumer law does not touch it.
    assert verdicts("deposit", (D,), months=6, business=True) == ["stands"]


def test_what_the_law_lets_people_agree_is_for_a_judge_when_the_landlord_is_a_business():
    for kind, values in (
        ("setoff", {}),
        ("repaint", {}),
        ("far_court", {}),
        ("arrears", {"unpaid_months": 1}),
    ):
        assert verdicts(kind, (D, E), **values) == ["stands", "stands"], kind
        assert verdicts(kind, (D, E), business=True, **values) == ["disputed", "disputed"], kind
        assert verdicts(kind, (D, E), adhesion=True, **values) == ["disputed", "disputed"], kind


def test_a_reason_of_the_consumer_law_never_hides_what_is_owed_instead():
    ruling = judge([Point("early_exit", values={"fee_percent": 30})], D, business=True).rulings[0]
    own = ruling.rule.why["es"]
    assert ruling.why["es"].startswith(own) and "24.240" in ruling.why["es"].removeprefix(own)
    assert ruling.act["es"].startswith(ruling.rule.act["es"])


def test_each_waiver_meets_its_own_paragraph_of_the_consumer_law():
    def first(kind, **values):
        ruled = judge([Point(kind, values=values)], D, business=True)
        assert ruled.verdict == "void", kind
        return ruled.units[0]

    assert first("gives_up_claims", damages=True) == "24.240/37.a"
    assert first("gives_up_claims", burden=True) == "24.240/37.c"
    assert first("as_is", no_claims=True) == "24.240/37.a"
    assert first("repairs", tenant_pays_everything=True) == "24.240/37.a"
    assert first("early_exit", fee_percent=30) == "24.240/37.b"


def test_a_form_that_could_not_be_discussed_leaves_waivers_to_a_judge():
    exits = {"forbidden": True}
    assert verdicts("early_exit", (D,), adhesion=True, **exits) == ["disputed"]
    assert verdicts("early_exit", (D,), adhesion=True, fee_percent=30) == ["disputed"]
    assert verdicts("early_exit", (D,), adhesion=True, business=True, **exits) == ["void"]
    # It is about waivers: prices and what the law already forbids stay the same.
    assert verdicts("deposit", (B, D), months=6, adhesion=True) == ["void", "stands"]


def test_leaving_early_never_costs_more_than_the_cap_of_the_date():
    """The cap was in months until the decree: a percentage has to be turned into months."""
    assert verdicts("early_exit", fee_percent=25) == ["void"] * 3 + ["stands"] * 2
    # In two years, 18 months are left after the first six and 12 after the first year: one month
    # of rent is 8.33% of what is left, and a month and a half is the same share of 18.
    assert verdicts("early_exit", (A,), fee_percent=8.3, term_years=2) == ["stands"]
    assert verdicts("early_exit", (A,), fee_percent=8.4, term_years=2) == ["void"]
    # A home let for one year lasts two, whatever the contract says: the count is the same.
    assert verdicts("early_exit", (A,), fee_percent=8.4, term_years=1) == ["void"]
    assert verdicts("early_exit", (B,), fee_months=1.5) == ["stands"]
    flat = judge([Point("early_exit", values={"fee_months": 1.5, "same_fee_always": True})], B)
    assert (flat.verdict, flat.part) == ("void", True)


def test_giving_up_everything_is_forbidden_and_one_right_is_argued_about():
    assert set(verdicts("gives_up_claims", defences=True)) == {"void"}
    assert set(verdicts("gives_up_claims", every_right=True)) == {"void"}
    assert set(verdicts("gives_up_claims", damages=True)) == {"disputed"}
    assert set(verdicts("gives_up_claims")) == {"disputed"}


def test_what_a_reader_of_the_law_corrected():
    assert verdicts("key_return", can_refuse=True)[0] == "disputed"
    assert verdicts("landlord_exit") == ["void", "void", "void", "disputed", "disputed"]
    assert verdicts("landlord_exit", (D,), because_of_sale=True) == ["stands"]
    assert verdicts("term", (A, B, C), temporary=True, months=6) == ["disputed"] * 3
    assert verdicts("guarantee", (B,), worth_months=8) == ["void"]
    assert verdicts("guarantee", (B,), worth_months=8, payslip=True) == ["stands"]
    assert verdicts("guarantee", (B,), worth_months=11, payslip=True) == ["void"]
    assert set(verdicts("excludes_people", discriminates=True)) == {"void"}


def test_silence_is_never_told_as_a_fact():
    """What is missing is said to be missing: the page never invents what the clause does."""
    for name in ("deposit", "early_exit", "payment_demand", "arrears", "term", "penalty"):
        for day in (A, B, C, D, E):
            r = judge([Point(name)], day).rulings[0]
            fixed = name == "deposit" and day >= D or name == "early_exit" and day >= D
            assert fixed or "no dice" in r.why["es"], (name, day, r.why["es"])


def test_a_cap_is_written_with_one_decimal():
    ruling = judge([Point("deposit", values={"months": 4})], A, term_years=40 / 12).rulings[0]
    assert "3,3 meses" in ruling.why["es"] and "3.3 months" in ruling.why["en"]


def test_a_clause_is_as_good_as_its_worst_part():
    both = [Point("utilities"), Point("deposit", values={"months": 2})]
    ruled = judge(both, B)
    assert ruled.verdict == "void" and ruled.units == ("1196.b",)
    assert [r.verdict for r in ruled.rulings] == ["stands", "void"]


def test_what_the_clause_does_not_say_never_condemns_it():
    for name, kind in kinds().items():
        if not kind.reads:
            continue
        silent = {field: None for field in kind.reads}
        ruled = judge([Point(name, values=silent)], B).rulings[0]
        assert ruled.rule.condition is None, name


def test_conditions_are_not_programs():
    for text in ("__import__('os')", "months.real", "[m for m in months]", "unknown > 1"):
        with pytest.raises((BadCondition, KeyError)):
            parse(text, {"months"})


def test_every_rule_can_be_reached():
    """A rule behind another one that always applies would never speak."""
    for name, kind in kinds().items():
        spoken = {id(r) for day in EDGES for r in speaking(kind, day)}
        assert spoken == {id(r) for r in kind.rules}, name
        assert all(speaking(kind, day)[-1].condition is None for day in EDGES), name


def test_the_law_book_is_the_only_source():
    assert {
        n
        for k in kinds().values()
        for r in k.rules
        for u in r.units
        for n in [u.rpartition(".")[0]]
    } <= set(law())


def test_a_temporary_let_is_a_fact_of_the_whole_contract():
    two = {"fee_months": 2}
    assert verdicts("early_exit", (A, B, C), **two) == ["void"] * 3
    clause = [Point("term", values={"temporary": True, "months": 2, "furnished": True})]
    for day in (A, B, C):
        assert judge([Point("early_exit", values=two)], day, temporary=True).verdict == "stands"
        # The clause about the length says it for the others.
        assert judge([*clause, Point("early_exit", values=two)], day).verdict == "stands"


def test_a_contract_that_does_not_say_how_long_lasts_what_the_law_says():
    last, first = date(2020, 6, 30), date(2020, 7, 1)
    assert (legal_term(last), legal_term(first)) == (2.0, 3.0)
    assert (legal_term(date(2023, 12, 28)), legal_term(date(2023, 12, 29))) == (3.0, 2.0)
    assert verdicts("deposit", (last,), months=2) == ["stands"]


def test_a_two_month_deposit_for_a_year_is_argued_about():
    """The contract says one year and the law makes it last two."""
    assert verdicts("deposit", (A,), months=2, term_years=1) == ["disputed"]
    assert verdicts("deposit", (A,), months=3, term_years=1) == ["void"]


def test_what_the_second_review_corrected():
    """docs/LEGAL-REVIEW.md tells each one."""
    assert set(verdicts("agent_fee", no_licence=True)) == {"void"}
    assert set(verdicts("payment_demand", only_default=True)) == {"stands"}
    assert set(verdicts("fast_eviction", execution_days=5)) == {"void"}
    assert set(verdicts("fast_eviction", execution_days=5, before_ruling=True)) == {
        "disputed",
        "stands",
    }
    assert set(verdicts("gives_up_claims", any_damage=True)) == {"void"}
    assert judge([Point("gives_up_claims", values={"any_damage": True})], D).part
    assert set(verdicts("one_side_changes")) == {"void"}
    assert (
        verdicts("arrears", unpaid_months=2, not_in_a_row=True) == ["disputed"] * 3 + ["stands"] * 2
    )
    assert verdicts("guarantee", worth_months=8) == ["stands", "void", "void", "stands", "stands"]
    assert set(verdicts("penalty", interest_on_interest_months=1)) == {"void"}
    assert verdicts("landlord_exit", (D, E)) == ["disputed", "disputed"]
    assert verdicts("landlord_exit", (D, E), business=True) == ["void", "void"]
