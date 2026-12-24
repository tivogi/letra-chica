"""What the documents say is what was measured."""

import json

from juicio import report
from juicio.exam import read
from juicio.law import ROOT
from juicio.score import again, answers_of, measure

SAVED = json.loads(report.SOURCE.read_text("utf8"))


def percent(system: str) -> str:
    return report.percent(SAVED["systems"][system]["right"])


def test_the_report_is_the_one_of_these_numbers():
    assert report.TARGET.read_text("utf8") == report.text(SAVED), "python -m juicio.evaluate report"


def test_the_numbers_come_out_of_the_answers():
    key = read("key")
    assert measure(key, answers_of("project", key)) == SAVED["systems"]["project"]
    second = again(key)["table and reading"]
    assert measure(key, second)["count"] == SAVED["second_look"]["table and reading"]["count"]


def test_the_mistakes_that_the_report_explains_are_the_ones_there_are():
    key = read("key")
    second = again(key)["table and reading"]
    wrong = {
        row["id"]
        for row in key
        if any(
            row["answers"][d]["verdict"] != second[row["id"]][d]["verdict"] for d in second["q01"]
        )
    }
    told = [name for _, ids, _ in report.MISTAKES for name in ids]
    assert sorted(told) == sorted(wrong)


def test_the_readme_quotes_the_measured_numbers():
    text = (ROOT / "README.md").read_text("utf8")
    own, last = SAVED["systems"]["project"], SAVED["second_look"]["table and reading"]
    interval, second = report.span(own["interval"]), report.percent(last["right"])
    told = [
        f"{own['count']} of {SAVED['questions']} questions: {percent('project')} "
        + f"(95% interval: {interval})",
        f"{last['count']} of {SAVED['questions']} ({second})",
        f"misses {report.percent(own['void_missed'], 0)} of the void answers",
        f"strikes out {report.percent(own['lawful_struck'], 0)} of the lawful ones",
    ]
    rows = ("commonest-dated", "searched-14b", "searched", "debate", "project")
    for words in [*told, *(f"| {percent(s)} |" for s in rows)]:
        assert words in text, words
