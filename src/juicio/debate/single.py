"""One question to the model: with nothing in front of it, or with some law."""

from collections import Counter
from dataclasses import dataclass

from juicio.corpus.units import units
from juicio.debate import words
from juicio.debate.words import Case
from juicio.model import Answer, Model

HEAT = 0.8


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


def alone(model: Model, case: Case) -> Opinion:
    ask = words.ALONE.format(case=case.told(), day=words.spanish(case.day))
    answer = model.ask(words.SYSTEM, ask, words.answer_shape(None))
    return opinion(data_of(answer), [answer])


def ids_of(case: Case) -> list[str]:
    return [u.id for v in case.versions() for u in units(v.article, v.text)]


def with_law(model: Model, case: Case, task: str = words.ANSWER, **how) -> tuple[dict, Answer]:
    ask = words.WITH_LAW.format(law=words.law_text(case.versions()), case=case.told(), task=task)
    answer = model.ask(words.SYSTEM, ask, words.answer_shape(ids_of(case)), **how)
    return data_of(answer), answer


def once(model: Model, case: Case) -> Opinion:
    data, answer = with_law(model, case)
    return opinion(data, [answer])


def several(model: Model, case: Case, times: int) -> Opinion:
    """The same question many times with some chance in it. The commonest answer wins."""
    tries = [with_law(model, case, heat=HEAT, seed=100 + i) for i in range(times)]
    said = Counter(data.get("verdict") for data, _ in tries)
    best = said.most_common(1)[0][0]
    first = next(data for data, _ in tries if data.get("verdict") == best)
    return opinion(first, [answer for _, answer in tries])
