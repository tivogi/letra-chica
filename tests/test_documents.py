"""What the documents say is what was measured."""

import json

from letra_chica import report
from letra_chica.exam import DAYS, read
from letra_chica.law import ROOT
from letra_chica.score import answers_of, look, measure, second

SAVED = json.loads(report.SOURCE.read_text("utf8"))


def percent(system: str) -> str:
    return report.percent(SAVED["systems"][system]["right"])


def test_the_report_is_the_one_of_these_numbers():
    assert report.TARGET.read_text("utf8") == report.text(SAVED), (
        "python -m letra_chica.evaluate report"
    )


def test_the_numbers_come_out_of_the_answers():
    key = read("key")
    assert measure(key, answers_of("project", key)) == SAVED["systems"]["project"]
    assert measure(key, look("review", key))["count"] == SAVED["looks"]["review"]["count"]
    assert second() == SAVED["second"]


def test_what_was_published_before_stays():
    assert SAVED["systems"]["project"]["count"] == 244
    assert [SAVED["looks"][name]["count"] for name in ("rules", "arithmetic")] == [244, 254]


def test_the_mistakes_that_the_report_explains_are_the_ones_there_are():
    said = {row["id"]: row["answers"] for row in read("second/project")}
    wrong = {
        row["id"]
        for row in read("second/key")
        if any(row["answers"][d]["verdict"] != said[row["id"]][d]["verdict"] for d in DAYS)
    }
    told = [name for _, ids, _ in report.MISTAKES for name in ids]
    assert sorted(told) == sorted(wrong)


def test_the_readme_quotes_the_measured_numbers():
    text = (ROOT / "README.md").read_text("utf8")
    second_exam, first = SAVED["second"], SAVED["systems"]["project"]
    own = second_exam["systems"]["project"]
    told = [
        f"{own['count']} of {second_exam['questions']} questions: {report.percent(own['right'])} "
        + f"(95% interval: {report.span(own['interval'])})",
        f"{first['count']} of {SAVED['questions']}, {percent('project')}",
        f"misses {report.percent(own['void_missed'], 0)} of the void answers",
        f"strikes out {report.percent(own['lawful_struck'], 0)} of the lawful ones",
    ]
    rows = ("commonest-dated", "searched-14b", "searched", "debate", "project")
    for words in [*told, *(f"| {percent(s)} |" for s in rows)]:
        assert words in text, words
