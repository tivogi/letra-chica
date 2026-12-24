# 0009. The debate can be read, and decides nothing

**Status:** accepted, 2026-12-24

## Context

The project is called El Juicio because it began as a trial: an agent for the tenant, another for the landlord, and a judge. The protocol said, before the exam, that if the debate did not beat the same model asked as many times as its tokens allow, it would decide nothing.

| Same model, same law | Right | Tokens per answer |
|---|---|---|
| One question | 59.7% | 1,585 |
| The same question three times, the commonest answer wins | 59.0% | 4,801 |
| Two sides and a judge | 53.7% | 5,489 |
| Reads only, and the table decides | 81.3% | 443 |

The debate is 5.3 points under the repeated question (95% interval: -13 to 3). It is not proven worse. It is proven to cost more, with nothing in return.

Reading the debates shows why. A small model that is told to defend one side often argues for the other, or repeats the only article it understood. 18% of its quotes are not in the law.

## Decision

The debate stays in the page, closed, with a line that says that it is often wrong. What does not exist is struck out. The page tells its score.

The one that is shown was recorded with `qwen2.5:14b-instruct`. The 7B one that sat the exam attributes the national Code to the Province of Buenos Aires in a third of its arguments. Both are in `trials/`.

## Alternatives

- **Take it out:** cleaner, and it hides the most useful result of the project.
- **Try longer debates or better instructions:** the exam was used. Another try needs new questions.
- **A bigger model:** it may well argue better. It was not measured, and nobody here says that debates never work.

## Consequences

The name of the project tells where it came from, not how it decides. Whoever opens a debate reads things that are not true, next to a warning.
