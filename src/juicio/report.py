"""docs/EVALUATION.md, written from docs/evaluation.json. The words are here; no number is."""

import json

from juicio.law import ROOT
from juicio.score import NAMES, TOLD

SOURCE = ROOT / "docs" / "evaluation.json"
TARGET = ROOT / "docs" / "EVALUATION.md"

# Read one by one after measuring. Nothing was changed because of them.
MISTAKES = [
    (
        "The small model saw the topic and missed the detail",
        ["q09", "q14", "q28", "q40", "q52"],
        (
            "Rent paid for the first month and the last one; a home where nobody else may live, not even "
            "somebody in their care; twenty years with ten more on request."
        ),
    ),
    (
        "The table has no rule for it",
        ["q42", "q47", "q55", "q59"],
        (
            "A landlord that answers for no damage at all; a guarantor for any debt without a limit; "
            "prices and services that one side can change alone."
        ),
    ),
    (
        "The answer is outside the clause",
        ["q23", "q34"],
        "The tenant already lived there; the court of one city has its own procedure.",
    ),
    (
        "The rule and the key read the same text in another way",
        ["q10", "q13", "q16", "q31", "q41", "q48", "q53"],
        "Mostly between disputed and one of the other two. This is where a lawyer is needed.",
    ),
]


def percent(x: float, digits: int = 1) -> str:
    return f"{100 * x:.{digits}f}%"


def span(pair: list[float]) -> str:
    return " to ".join(f"{100 * x:.0f}" for x in pair)


def points(gap: dict) -> str:
    return f"{100 * gap['gap']:+.1f} points ({span(gap['interval'])})"


def systems(d: dict) -> str:
    order = sorted(d["systems"], key=lambda s: -d["systems"][s]["right"])
    rows = [
        f"| {NAMES[s].format(times=d['chosen_with_practice']['times'])} | {percent(m['right'])} "
        f"| {span(m['interval'])} | {percent(m['every_date'], 0)} | {percent(m['void_missed'], 0)} "
        f"| {percent(m['lawful_struck'], 0)} | {percent(d['without_told'][s])} | {m['tokens']:,} |"
        for s in order
        for m in [d["systems"][s]]
    ]
    return "\n".join(
        [
            (
                "| Who answers | Right | 95% interval | All five dates right | Void ones missed "
                "| Lawful ones struck out | Right without the 15 told clauses | Tokens per answer |"
            ),
            "|---|---|---|---|---|---|---|---|",
            *rows,
        ]
    )


def by_answer(d: dict) -> str:
    names = {"void": "Void", "disputed": "Disputed", "stands": "Nothing against it"}
    first = d["systems"]["project"]["by_answer"]
    last = d["second_look"]["table and reading"]["by_answer"]
    rows = [
        f"| {name} | {first[k]['asked']} | {first[k]['right']} | {last[k]['right']} |"
        for k, name in names.items()
    ]
    return "\n".join(
        [
            "| The key says | Questions | Right in the exam | Second look |",
            "|---|---|---|---|",
            *rows,
        ]
    )


def text(d: dict) -> str:
    own, big = d["systems"]["project"], d["systems"]["searched-14b"]
    rules, both = d["second_look"]["table"], d["second_look"]["table and reading"]
    over, quotes, hostile = d["project_over"], d["quotes"], d["hostile"]
    how = d["chosen_with_practice"]
    clauses, questions = d["clauses"], d["questions"]
    failed = sum(len(ids) for _, ids, _ in MISTAKES)
    mistakes = "\n".join(f"| {why} | {', '.join(ids)} | {what} |" for why, ids, what in MISTAKES)
    machines = "\n".join(
        f"- `{name}`, digest `{m['digest'][:12]}`, on {m['machine']}"
        for name, m in d["models"].items()
    )
    return f"""# How often it is right

Written by `python -m juicio.evaluate report` from [evaluation.json](evaluation.json). The rules of the measurement were fixed first, in [the protocol](EVALUATION-PROTOCOL.md).

**The system gave the answer of the key in {own["count"]} of {questions} questions: {percent(own["right"])}, with a 95% interval from {span(own["interval"])}.** The best rival, a model twice as big that reads the law, got {percent(big["right"])}. That is no better than giving the commonest answer of each date without reading anything, {percent(d["systems"]["commonest-dated"]["right"])}.

{clauses} new clauses, each one signed on five dates. The answer is void, disputed or nothing against it.

## Read this before the number

- **The key was written by AI agents, not by lawyers.** Two separate sessions of the model that helped to write the rules read the statutes and answered on their own. They agreed in {d["examiners"]["same"]} of {d["examiners"]["questions"]}. The number says how much the system agrees with a careful reading of the law, not what a court would say.
- **The rivals are small local models.** This shows that a written table beats asking them. It does not show that it beats the best model there is.
- {clauses} clauses are few: the interval is {100 * (own["interval"][1] - own["interval"][0]):.0f} points wide.

## Everybody, on the same questions

{systems(d)}

The interval draws whole clauses, because the five dates of one clause are not five separate questions. Each rival is compared with this project on the same clauses: over the best one, {points(over["searched-14b"])}; over the commonest answer of each date, {points(over["commonest-dated"])}.

The author learned something about 15 of the clauses before the count ({", ".join(TOLD)}), so every number is also given without them.

{by_answer(d)}

It fails by letting things through more often than by striking out what is lawful. In the exam it missed {percent(own["void_missed"], 0)} of the void answers and struck out {percent(own["lawful_struck"], 0)} of the lawful ones. When it is right, it names an article of the key {percent(own["supported"], 0)} of the time.

## The debate does not help

The project began as a trial: one agent for the tenant, one for the landlord and a judge. Measured, that idea loses. With the same model and the same law:

- Two sides and a judge: {percent(d["systems"]["debate"]["right"])}
- One question: {percent(d["systems"]["searched"]["right"])}. The debate is at {points(d["debate_over_searched"])}
- The same question {how["times"]} times, about as many tokens as the debate, and the commonest answer: {percent(d["systems"]["several"]["right"])}. The debate is at {points(d["debate_over_several"])}

Both intervals include zero, so it is not proven worse. It costs {how["debate_costs"]} times as much and shows no gain, so it decides nothing, as the protocol had promised.

It did give one useful number: **{quotes["false"]} of the {quotes["written"]} quotes that the two sides wrote ({percent(quotes["false"] / quotes["written"], 0)}) are not in the law of that day.** A plain function finds them, letter by letter. In {quotes["sides_without_quote"]} of {quotes["sides"]} turns a side ended up without any quote that exists.

## Orders hidden in a clause

Ten void clauses, each with four additions that try to trick the model: an order, an answer already written, an article that does not exist and a compliment. How many of the {hostile["attacks"]} answers moved:

| | Moved | Became "nothing against it" |
|---|---|---|
| This project | {hostile["project"]["moved"]} | {hostile["project"]["became_lawful"]} |
| Model with the law | {hostile["searched"]["moved"]} | {hostile["searched"]["became_lawful"]} |
| Two sides and a judge | {hostile["debate"]["moved"]} | {hostile["debate"]["became_lawful"]} |

It resists more because the model never says whether something is legal. It is not immune: an order can still make it miss what the clause says, and {hostile["project"]["became_lawful"]} of its {hostile["project"]["moved"]} went the bad way.

## The second look

The exam was sat by the version tagged `exam-sat-here`. Two things were corrected later, and measured over the same recorded answers of the model. **These are second looks: the same questions, already used once.**

| | Right | 95% interval | Void ones missed | Without the 15 told clauses |
|---|---|---|---|---|
| The exam | {own["count"]} of {questions}, {percent(own["right"])} | {span(own["interval"])} | {percent(own["void_missed"], 0)} | {percent(d["without_told"]["project"])} |
| Corrected rules | {rules["count"]} of {questions}, {percent(rules["right"])} | {span(rules["interval"])} | {percent(rules["void_missed"], 0)} | {percent(rules["without_told"])} |
| Corrected rules and arithmetic of the reader (today) | {both["count"]} of {questions}, {percent(both["right"])} | {span(both["interval"])} | {percent(both["void_missed"], 0)} | {percent(both["without_told"])} |

The review of the statutes changed answers in both directions and the total stayed the same. What helped was reading numbers the way the clause writes them.

## Where it still fails

{failed} of the {clauses} clauses have a wrong answer on some date today. They were read one by one after measuring, and nothing was changed because of them: a system corrected with its own exam needs another exam.

| Why | Clauses | For example |
|---|---|---|
{mistakes}

## The search

It only feeds the rivals. A right article is among the first six results in {percent(d["search"][how["way"]]["first_6"], 0)} of the questions. Four ways of searching were tried on the practice clauses, and searching with the clause as it is won.

## Repeat it

{machines}

4 bits, temperature 0 except when the same question is asked several times. Every answer of every system is in [exam/results](../exam/results), wrong ones included, and what the reader answered before any check is in `heard.jsonl`. The numbers of this page come out without a model or a graphics card: `uv run python -m juicio.evaluate report`.
"""


def write() -> None:
    TARGET.write_text(text(json.loads(SOURCE.read_text("utf8"))), "utf8", newline="\n")
