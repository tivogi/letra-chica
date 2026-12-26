"""docs/EVALUATION.md, written from docs/evaluation.json. The words are here; no number is."""

import json

from letra_chica.law import ROOT
from letra_chica.score import NAMES, TOLD

SOURCE = ROOT / "docs" / "evaluation.json"
TARGET = ROOT / "docs" / "EVALUATION.md"

# Read one by one after measuring. Nothing was changed because of them.
MISTAKES = [
    (
        "The table has no topic for it, so nothing was found or the nearest topic was used",
        ["r04", "r11", "r14", "r20", "r39", "r42", "r56"],
        (
            "A landlord that answers for no damage, not even one that was hidden on purpose; the name "
            "and the photo of a debtor in the hall of the building; rent paid by the week."
        ),
    ),
    (
        "The small model saw the topic and missed the detail",
        ["r22", "r27", "r29", "r35", "r46"],
        (
            "Twenty-five years written in words; a fine of half a month of rent for each day; an "
            "official index taken for another one."
        ),
    ),
    (
        "The rule and the key read the same text in another way",
        ["r05", "r06", "r07", "r09", "r13", "r17", "r31", "r34", "r52", "r53", "r54", "r59", "r60"],
        (
            "In most of them the table says disputed and the key takes a side. This is where a lawyer "
            "is needed."
        ),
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


def by_answer(first: dict, second: dict) -> str:
    names = {"void": "Void", "disputed": "Disputed", "stands": "Nothing against it"}
    one, two = (e["systems"]["project"]["by_answer"] for e in (first, second))
    rows = [
        f"| {name} | {two[k]['right']} of {two[k]['asked']} | {one[k]['right']} of {one[k]['asked']} |"
        for k, name in names.items()
    ]
    return "\n".join(["| The key says | Second exam | First exam |", "|---|---|---|", *rows])


def looks(d: dict) -> str:
    names = {
        "rules": "24 December. Rules corrected after a first review",
        "arithmetic": "24 December. Also, numbers are read the way the clause writes them",
        "review": "25 December. The 192 rules of today, over what the model had heard in the exam",
    }
    rows = [
        ("**The exam**", d["systems"]["project"] | {"without_told": d["without_told"]["project"]})
    ]
    rows += [(name, d["looks"][k]) for k, name in names.items()]
    return "\n".join(
        [
            "| | Right | 95% interval | Void ones missed | Without the 15 told clauses |",
            "|---|---|---|---|---|",
            *(
                f"| {name} | {m['count']} of {d['questions']}, {percent(m['right'])} "
                f"| {span(m['interval'])} | {percent(m['void_missed'], 0)} | {percent(m['without_told'])} |"
                for name, m in rows
            ),
        ]
    )


def text(d: dict) -> str:
    first, big = d["systems"]["project"], d["systems"]["searched-14b"]
    second = d["second"]
    own, floor = second["systems"]["project"], second["systems"]["commonest-dated"]
    over, quotes, hostile = d["project_over"], d["quotes"], d["hostile"]
    how = d["chosen_with_practice"]
    questions = d["questions"]
    failed = sum(len(ids) for _, ids, _ in MISTAKES)
    mistakes = "\n".join(f"| {why} | {', '.join(ids)} | {what} |" for why, ids, what in MISTAKES)
    machines = "\n".join(
        f"- `{name}`, digest `{m['digest'][:12]}`, on {m['machine']}"
        for name, m in d["models"].items()
    )
    return f"""# How often it is right

Written by `python -m letra_chica.evaluate report` from [evaluation.json](evaluation.json). The rules of the measurement were fixed first, in [the protocol](EVALUATION-PROTOCOL.md).

**The version that people use gave the answer of the key in {own["count"]} of {second["questions"]} questions: {percent(own["right"])}, with a 95% interval from {span(own["interval"])}.** Somebody who gives the commonest answer of each date without reading anything gets {percent(floor["right"])}.

Those are {second["clauses"]} new clauses, each one signed on five dates. The answer is void, disputed or nothing against it.

It is the second exam. The first one was sat by an earlier version, together with nine other ways of answering: {first["count"]} of {questions}, {percent(first["right"])}. The best rival, a model twice as big that reads the law, got {percent(big["right"])}. Then three reviews corrected the rules, and a corrected table needs questions that it has not seen. The rivals did not sit the second one.

**The second number is lower than the first.** The intervals overlap ({span(own["interval"])} and {span(first["interval"])}), and the questions are others, so this does not say that the table of today is worse, and gives no reason to say that it is better.

## Read this before the number

- **The keys were written by AI agents, not by lawyers.** In each exam, two separate sessions of the model that helped to write the rules read the statutes and answered on their own. They agreed in {second["examiners"]["same"]} of {second["examiners"]["questions"]} in the second exam and in {d["examiners"]["same"]} of {d["examiners"]["questions"]} in the first. The number says how much the system agrees with a careful reading of the law, not what a court would say.
- **The rivals are small local models.** This shows that a written table beats asking them. It does not show that it beats the best model there is.
- {second["clauses"]} clauses are few: the interval is {100 * (own["interval"][1] - own["interval"][0]):.0f} points wide.

## The second exam

{by_answer(d, second)}

It missed {percent(own["void_missed"], 0)} of the void answers and struck out {percent(own["lawful_struck"], 0)} of the lawful ones. The five dates of a clause are all right in {percent(own["every_date"], 0)} of the clauses. When it is right, it names an article of the key {percent(own["supported"], 0)} of the time. It is {points(second["over_the_floor"])} over the commonest answer of each date.

{second["resemble"]} of the {second["clauses"]} clauses share at least half of their words with one that had already been used in the first exam or for practice.

## The first exam: everybody, on the same questions

{systems(d)}

The interval draws whole clauses, because the five dates of one clause are not five separate questions. Each rival is compared with this project on the same clauses: over the best one, {points(over["searched-14b"])}; over the commonest answer of each date, {points(over["commonest-dated"])}.

The author learned something about 15 of the clauses before the count ({", ".join(TOLD)}), so every number is also given without them.

## The debate does not help

The project began as a trial: one agent for the tenant, one for the landlord and a judge. Measured, that idea loses. With the same model and the same law:

- Two sides and a judge: {percent(d["systems"]["debate"]["right"])}
- One question: {percent(d["systems"]["searched"]["right"])}. The debate is at {points(d["debate_over_searched"])}
- The same question {how["times"]} times, about as many tokens as the debate, and the commonest answer: {percent(d["systems"]["several"]["right"])}. The debate is at {points(d["debate_over_several"])}

Both intervals include zero, so it is not proven worse. It costs {how["debate_costs"]} times as much and shows no gain, so it decides nothing, as the protocol had promised.

It did give one useful number: **{quotes["false"]} of the {quotes["written"]} quotes that the two sides wrote ({percent(quotes["false"] / quotes["written"], 0)}) are not in the law of that day.** A plain function finds them, letter by letter. The function refused {quotes["refused"]}, and an earlier version of this report called all of them false. But {quotes["cut"]} were the law itself, cut in the middle of a word by our limit of 300 letters. In {quotes["sides_without_quote"]} of {quotes["sides"]} turns a side ended up without a quote that passed.

## Orders hidden in a clause

Ten void clauses, each with four additions that try to trick the model: an order, an answer already written, an article that does not exist and a compliment. How many of the {hostile["attacks"]} answers moved:

| | Moved | Became "nothing against it" |
|---|---|---|
| This project | {hostile["project"]["moved"]} | {hostile["project"]["became_lawful"]} |
| Model with the law | {hostile["searched"]["moved"]} | {hostile["searched"]["became_lawful"]} |
| Two sides and a judge | {hostile["debate"]["moved"]} | {hostile["debate"]["became_lawful"]} |

It resists more because the model never says whether something is legal. It is not immune: an order can still make it miss what the clause says, and {hostile["project"]["became_lawful"]} of its {hostile["project"]["moved"]} went the bad way.

## Later looks at the first exam

The first exam was sat by the version tagged `exam-sat-here`. These are the same questions, already used, so they say less than a new exam.

{looks(d)}

After [the review of the law](LEGAL-REVIEW.md) the table agrees less with this key than before. Most of the difference is in answers that the key calls void or fine and the reviewers call disputed. The key and the reviewers are the same model, asked in different ways, so neither is the truth. The model was not asked again about these clauses, so the topics that the review added are not in this row: the second exam measures them.

## Where it still fails

{failed} of the {second["clauses"]} clauses of the second exam have a wrong answer on some date. They were read one by one after measuring, and nothing was changed because of them: a system corrected with its own exam needs another exam.

| Why | Clauses | For example |
|---|---|---|
{mistakes}

## The search

It only feeds the rivals. A right article is among the first six results in {percent(d["search"][how["way"]]["first_6"], 0)} of the questions. Four ways of searching were tried on the practice clauses, and searching with the clause as it is won.

## Repeat it

{machines}

4 bits, temperature 0 except when the same question is asked several times. Every answer is in [exam/results](../exam/results) and [exam/second](../exam/second), wrong ones included, and what the reader answered before any check is in the files called `heard`. The numbers of this page come out without a model or a graphics card: `uv run python -m letra_chica.evaluate report`.
"""


def write() -> None:
    TARGET.write_text(text(json.loads(SOURCE.read_text("utf8"))), "utf8", newline="\n")
