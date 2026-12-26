"""The debate: one side, the other, a check that no model does, and a judge.

tenant -> landlord -> judge
   ^          |
   +-- once --+   only the side whose quote is not in the law
"""

import operator
from functools import cache
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from letra_chica.corpus.units import units
from letra_chica.debate import words
from letra_chica.debate.single import Opinion, data_of, ids_of, opinion, with_law
from letra_chica.debate.words import Case
from letra_chica.model import Answer, Model
from letra_chica.quotes import SHORTEST, tidy, whole_words

MOST_TRIES = 2
WHY = {
    "not_literal": "esas palabras no están escritas en la norma {unit}.",
    "too_short": "la cita es demasiado corta.",
}


class Argument(TypedDict):
    side: str
    unit: str
    quote: str
    argument: str
    reason: str  # "ok", or why it was thrown out


class State(TypedDict):
    model: Model
    case: Case
    style: str
    said: Annotated[list[Argument], operator.add]  # every try, also the ones thrown out
    spent: Annotated[list[Answer], operator.add]
    ruling: dict


def check(case: Case, unit: str, quote: str) -> str:
    """The words have to be in that unit of the law of that day, one by one."""
    text = next(
        (u.whole for v in case.versions() for u in units(v.article, v.text) if u.id == unit), ""
    )
    quote = tidy(quote).strip('“”"«».;,: ')
    if len(quote.split()) < SHORTEST:
        return "too_short"
    return "ok" if whole_words(quote, tidy(text)) >= 0 else "not_literal"


def standing(said: list[Argument], side: str) -> Argument | None:
    return next((a for a in reversed(said) if a["side"] == side and a["reason"] == "ok"), None)


def speak(side: str):
    def node(state: State) -> dict:
        mine = [a for a in state["said"] if a["side"] == side]
        if mine and mine[-1]["reason"] == "ok":
            return {}
        case, model = state["case"], state["model"]
        task = words.SIDES[side]
        if mine:
            task += words.AGAIN.format(why=WHY[mine[-1]["reason"]].format(unit=mine[-1]["unit"]))
        ask = words.WITH_LAW.format(
            law=words.law_text(case.versions()), case=case.told(), task=task
        )
        answer = model.ask(words.SYSTEM, ask, words.side_shape(ids_of(case)))
        got = data_of(answer)
        data = {k: got.get(k, "") for k in ("unit", "quote", "argument")}
        reason = check(case, data["unit"], data["quote"])
        return {"said": [Argument(side=side, reason=reason, **data)], "spent": [answer]}

    return node


def go_on(state: State) -> str:
    for side in words.SIDES:
        tries = [a for a in state["said"] if a["side"] == side]
        if tries[-1]["reason"] != "ok" and len(tries) < MOST_TRIES:
            return "again"
    return "judge"


def decide(state: State) -> dict:
    names = {"tenant": "Por la persona que alquila", "landlord": "Por la parte dueña"}
    parts = []
    for side, name in names.items():
        a = standing(state["said"], side)
        parts.append(
            f"{name}: {a['argument']} Cita [{a['unit']}]: «{a['quote']}»"
            if a
            else f"{name}: no encontró ninguna norma que lo apoye."
        )
    task = words.JUDGE.replace("{arguments}", "\n".join(parts))
    ruling, answer = with_law(state["model"], state["case"], task, state["style"])
    return {"ruling": ruling, "spent": [answer]}


@cache
def flow():
    graph = StateGraph(State)
    graph.add_node("tenant", speak("tenant"))
    graph.add_node("landlord", speak("landlord"))
    graph.add_node("judge", decide)
    graph.add_edge(START, "tenant")
    graph.add_edge("tenant", "landlord")
    graph.add_conditional_edges("landlord", go_on, {"again": "tenant", "judge": "judge"})
    graph.add_edge("judge", END)
    return graph.compile()


def debate(model: Model, case: Case, style: str = "short") -> tuple[Opinion, list[Argument]]:
    begin = {"model": model, "case": case, "style": style, "said": [], "spent": [], "ruling": {}}
    done = flow().invoke(begin)
    return opinion(done["ruling"], done["spent"]), done["said"]
