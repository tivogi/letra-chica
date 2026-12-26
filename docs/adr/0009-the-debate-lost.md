# 0009. The debate can be read, and decides nothing

**Status:** accepted, 2026-12-24

## Context

The project began as a trial, and was called that (El Juicio): an agent for the tenant, another for the landlord, and a judge. The protocol said, before the exam, that if the debate did not beat the same model asked as many times as its tokens allow, it would decide nothing.

| Same model, same law | Right | Tokens per answer |
|---|---|---|
| One question | 59.7% | 1,585 |
| The same question three times, the commonest answer wins | 59.0% | 4,801 |
| Two sides and a judge | 53.7% | 5,489 |
| Reads only, and the table decides | 81.3% | 443 |

The debate is 5.3 points under the repeated question (95% interval: -13 to 3). It is not proven worse. It is proven to cost more, with nothing in return.

Reading the debates shows why. A small model that is told to defend one side often argues for the other, or repeats the only article it understood. 12% of its quotes are not in the law (an earlier version said 18%: it counted as false the ones that our own limit of 300 letters had cut).

## Decision

The debate stays in the page as a hearing that can be watched, and decides nothing. What does not exist in the law is struck out in front of the reader, and the page says when the AI judge disagrees with the written rule. It also tells its score in the exam.

The one that is shown was recorded with `qwen2.5:14b-instruct`. The 7B one that sat the exam attributes the national Code to the Province of Buenos Aires in a third of its arguments. Both are in `trials/`.

## Alternatives

- **Leave only the ruling of the AI judge:** it is what people expect from an AI project, and it is right half of the time.
- **Take it out:** cleaner, and it hides the most useful result of the project.
- **Try longer debates or better instructions:** the exam was used. Another try needs new questions.
- **A bigger model:** it may well argue better. It was not measured, and nobody here says that debates never work.

## Consequences

The name had to go: it promised a trial, and what the project does is read the small print. It is Letra Chica since 25 December 2026. Whoever opens a hearing can read things that are not true, next to a warning.

The hearing can also run live with `python -m letra_chica.debate.live`, on the processor and with 5 GB of memory. It takes two or three minutes for each clause on a desktop computer from 2019, which is why the public page plays recordings.
