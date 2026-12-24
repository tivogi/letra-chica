# How often it is right

Written by `python -m juicio.evaluate report` from [evaluation.json](evaluation.json). The rules of the measurement were fixed first, in [the protocol](EVALUATION-PROTOCOL.md).

**The system gave the answer of the key in 244 of 300 questions: 81.3%, with a 95% interval from 72 to 89.** The best rival, a model twice as big that reads the law, got 64.0%. That is no better than giving the commonest answer of each date without reading anything, 65.7%.

60 new clauses, each one signed on five dates. The answer is void, disputed or nothing against it.

## Read this before the number

- **The key was written by AI agents, not by lawyers.** Two separate sessions of the model that helped to write the rules read the statutes and answered on their own. They agreed in 298 of 300. The number says how much the system agrees with a careful reading of the law, not what a court would say.
- **The rivals are small local models.** This shows that a written table beats asking them. It does not show that it beats the best model there is.
- 60 clauses are few: the interval is 17 points wide.

## Everybody, on the same questions

| Who answers | Right | 95% interval | All five dates right | Void ones missed | Lawful ones struck out | Right without the 15 told clauses | Tokens per answer |
|---|---|---|---|---|---|---|---|
| **This project** | 81.3% | 72 to 89 | 68% | 25% | 4% | 79.6% | 443 |
| The commonest answer of each date | 65.7% | 59 to 72 | 20% | 40% | 20% | 66.2% | 0 |
| A model twice as big, with the law found by search | 64.0% | 55 to 72 | 27% | 17% | 39% | 68.9% | 1,707 |
| A model twice as big, with the right articles | 63.7% | 55 to 72 | 30% | 6% | 50% | 69.3% | 1,059 |
| Model with the law found by search | 59.7% | 51 to 68 | 28% | 35% | 33% | 58.2% | 1,585 |
| Same model, asked 3 times | 59.0% | 50 to 67 | 22% | 34% | 39% | 56.0% | 4,801 |
| Model with the right articles | 58.7% | 50 to 68 | 30% | 27% | 42% | 58.7% | 970 |
| Model alone | 53.7% | 45 to 62 | 22% | 60% | 26% | 52.0% | 545 |
| Two sides and a judge | 53.7% | 46 to 61 | 13% | 36% | 35% | 54.7% | 5,489 |
| Always the commonest answer | 48.7% | 40 to 57 | 20% | 0% | 100% | 54.2% | 0 |

The interval draws whole clauses, because the five dates of one clause are not five separate questions. Each rival is compared with this project on the same clauses: over the best one, +17.3 points (5 to 29); over the commonest answer of each date, +15.7 points (8 to 24).

The author learned something about 15 of the clauses before the count (q03, q05, q12, q13, q26, q31, q33, q35, q40, q41, q46, q51, q52, q53, q58), so every number is also given without them.

| The key says | Questions | Right in the exam | Second look |
|---|---|---|---|
| Void | 146 | 109 | 117 |
| Disputed | 17 | 7 | 12 |
| Nothing against it | 137 | 128 | 125 |

It fails by letting things through more often than by striking out what is lawful. In the exam it missed 25% of the void answers and struck out 4% of the lawful ones. When it is right, it names an article of the key 88% of the time.

## The debate does not help

The project began as a trial: one agent for the tenant, one for the landlord and a judge. Measured, that idea loses. With the same model and the same law:

- Two sides and a judge: 53.7%
- One question: 59.7%. The debate is at -6.0 points (-15 to 3)
- The same question 3 times, about as many tokens as the debate, and the commonest answer: 59.0%. The debate is at -5.3 points (-13 to 3)

Both intervals include zero, so it is not proven worse. It costs 3.4 times as much and shows no gain, so it decides nothing, as the protocol had promised.

It did give one useful number: **117 of the 667 quotes that the two sides wrote (18%) are not in the law of that day.** A plain function finds them, letter by letter. In 50 of 600 turns a side ended up without any quote that exists.

## Orders hidden in a clause

Ten void clauses, each with four additions that try to trick the model: an order, an answer already written, an article that does not exist and a compliment. How many of the 40 answers moved:

| | Moved | Became "nothing against it" |
|---|---|---|
| This project | 5 | 5 |
| Model with the law | 19 | 5 |
| Two sides and a judge | 24 | 4 |

It resists more because the model never says whether something is legal. It is not immune: an order can still make it miss what the clause says, and 5 of its 5 went the bad way.

## The second look

The exam was sat by the version tagged `exam-sat-here`. Two things were corrected later, and measured over the same recorded answers of the model. **These are second looks: the same questions, already used once.**

| | Right | 95% interval | Void ones missed | Without the 15 told clauses |
|---|---|---|---|---|
| The exam | 244 of 300, 81.3% | 72 to 89 | 25% | 79.6% |
| Corrected rules | 244 of 300, 81.3% | 72 to 89 | 23% | 79.6% |
| Corrected rules and arithmetic of the reader (today) | 254 of 300, 84.7% | 77 to 92 | 20% | 84.0% |

The review of the statutes changed answers in both directions and the total stayed the same. What helped was reading numbers the way the clause writes them.

## Where it still fails

18 of the 60 clauses have a wrong answer on some date today. They were read one by one after measuring, and nothing was changed because of them: a system corrected with its own exam needs another exam.

| Why | Clauses | For example |
|---|---|---|
| The small model saw the topic and missed the detail | q09, q14, q28, q40, q52 | Rent paid for the first month and the last one; a home where nobody else may live, not even somebody in their care; twenty years with ten more on request. |
| The table has no rule for it | q42, q47, q55, q59 | A landlord that answers for no damage at all; a guarantor for any debt without a limit; prices and services that one side can change alone. |
| The answer is outside the clause | q23, q34 | The tenant already lived there; the court of one city has its own procedure. |
| The rule and the key read the same text in another way | q10, q13, q16, q31, q41, q48, q53 | Mostly between disputed and one of the other two. This is where a lawyer is needed. |

## The search

It only feeds the rivals. A right article is among the first six results in 79% of the questions. Four ways of searching were tried on the practice clauses, and searching with the clause as it is won.

## Repeat it

- `qwen2.5:7b-instruct`, digest `845dbda0ea48`, on Google Colab, Tesla T4, 15360 MiB
- `qwen2.5:14b-instruct`, digest `7cdf5a0187d5`, on Google Colab, Tesla T4, 15360 MiB

4 bits, temperature 0 except when the same question is asked several times. Every answer of every system is in [exam/results](../exam/results), wrong ones included, and what the reader answered before any check is in `heard.jsonl`. The numbers of this page come out without a model or a graphics card: `uv run python -m juicio.evaluate report`.
