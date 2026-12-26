"""One question to the model: with nothing in front of it, or with some law."""

from collections import Counter
from dataclasses import dataclass

from letra_chica.corpus.units import units
from letra_chica.debate import words
from letra_chica.debate.words import Case
from letra_chica.model import Answer, Model

HEAT = 0.8
LONGEST = {"short": 300, "steps": 600}  # tokens


@dataclass(frozen=True)
class Opinion:
    verdict: str
    units: tuple[str, ...]
    reason: str
    read: int
    written: int


def opinion(data: dict, spent: list[Answer]) -> Opinion:
    return Opinion(
        verdict=data.get("verdict") or "stands",  # cut in the middle: nothing was found against it
        units=tuple(u for u in [data.get("unit", "")] if u),
        reason=data.get("reason", ""),
        read=sum(a.read for a in spent),
        written=sum(a.written for a in spent),
    )


def data_of(answer: Answer) -> dict:
    try:
        return answer.data
    except ValueError:
        return {}


def ids_of(case: Case) -> list[str]:
    return [u.id for v in case.versions() for u in units(v.article, v.text)]


def alone(model: Model, case: Case, style: str = "short") -> Opinion:
    how = words.STYLES[style].format(what="del artículo")
    ask = words.ALONE.format(case=case.told(), day=words.spanish(case.day), style=how)
    answer = model.ask(words.SYSTEM, ask, words.answer_shape(None, style), limit=LONGEST[style])
    return opinion(data_of(answer), [answer])


def with_law(model: Model, case: Case, task: str, style: str, **chance) -> tuple[dict, Answer]:
    """`task` has a place for the style: a plain question, or the one of a judge."""
    how = words.STYLES[style].format(what="de la norma")
    ask = words.WITH_LAW.format(
        law=words.law_text(case.versions()), case=case.told(), task=task.replace("{style}", how)
    )
    shape = words.answer_shape(ids_of(case), style)
    answer = model.ask(words.SYSTEM, ask, shape, limit=LONGEST[style], **chance)
    return data_of(answer), answer


def once(model: Model, case: Case, style: str = "short") -> Opinion:
    data, answer = with_law(model, case, words.ANSWER, style)
    return opinion(data, [answer])


def several(model: Model, case: Case, times: int, style: str = "short") -> Opinion:
    """The same question many times with some chance in it. The commonest answer wins."""
    tries = [
        with_law(model, case, words.ANSWER, style, heat=HEAT, seed=100 + i) for i in range(times)
    ]
    said = Counter(data.get("verdict") for data, _ in tries)
    best = said.most_common(1)[0][0]
    first = next(data for data, _ in tries if data.get("verdict") == best)
    return opinion(first, [answer for _, answer in tries])
