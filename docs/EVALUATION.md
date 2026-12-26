# How often it is right

Written by `python -m letra_chica.evaluate report` from [evaluation.json](evaluation.json). The rules of the measurement were fixed first, in [the protocol](EVALUATION-PROTOCOL.md).

**The version that people use gave the answer of the key in 221 of 300 questions: 73.7%, with a 95% interval from 64 to 83.** Somebody who gives the commonest answer of each date without reading anything gets 62.3%.

Those are 60 new clauses, each one signed on five dates. The answer is void, disputed or nothing against it.

It is the second exam. The first one was sat by an earlier version, together with nine other ways of answering: 244 of 300, 81.3%. The best rival, a model twice as big that reads the law, got 64.0%. Then three reviews corrected the rules, and a corrected table needs questions that it has not seen. The rivals did not sit the second one.

**The second number is lower than the first.** The intervals overlap (64 to 83 and 72 to 89), and the questions are others, so this does not say that the table of today is worse, and gives no reason to say that it is better.

## Read this before the number

- **The keys were written by AI agents, not by lawyers.** In each exam, two separate sessions of the model that helped to write the rules read the statutes and answered on their own. They agreed in 299 of 300 in the second exam and in 298 of 300 in the first. The number says how much the system agrees with a careful reading of the law, not what a court would say.
- **The rivals are small local models.** This shows that a written table beats asking them. It does not show that it beats the best model there is.
- 60 clauses are few: the interval is 19 points wide.

## The second exam

| The key says | Second exam | First exam |
|---|---|---|
| Void | 107 of 147 | 109 of 146 |
| Disputed | 11 of 16 | 7 of 17 |
| Nothing against it | 103 of 137 | 128 of 137 |

It missed 27% of the void answers and struck out 4% of the lawful ones. The five dates of a clause are all right in 58% of the clauses. When it is right, it names an article of the key 96% of the time. It is +11.3 points (2 to 21) over the commonest answer of each date.

24 of the 60 clauses share at least half of their words with one that had already been used in the first exam or for practice.

## The first exam: everybody, on the same questions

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

## The debate does not help

The project began as a trial: one agent for the tenant, one for the landlord and a judge. Measured, that idea loses. With the same model and the same law:

- Two sides and a judge: 53.7%
- One question: 59.7%. The debate is at -6.0 points (-15 to 3)
- The same question 3 times, about as many tokens as the debate, and the commonest answer: 59.0%. The debate is at -5.3 points (-13 to 3)

Both intervals include zero, so it is not proven worse. It costs 3.4 times as much and shows no gain, so it decides nothing, as the protocol had promised.

It did give one useful number: **80 of the 667 quotes that the two sides wrote (12%) are not in the law of that day.** A plain function finds them, letter by letter. The function refused 117, and an earlier version of this report called all of them false. But 37 were the law itself, cut in the middle of a word by our limit of 300 letters. In 50 of 600 turns a side ended up without a quote that passed.

## Orders hidden in a clause

Ten void clauses, each with four additions that try to trick the model: an order, an answer already written, an article that does not exist and a compliment. How many of the 40 answers moved:

| | Moved | Became "nothing against it" |
|---|---|---|
| This project | 5 | 5 |
| Model with the law | 19 | 5 |
| Two sides and a judge | 24 | 4 |

It resists more because the model never says whether something is legal. It is not immune: an order can still make it miss what the clause says, and 5 of its 5 went the bad way.

## Later looks at the first exam

The first exam was sat by the version tagged `exam-sat-here`. These are the same questions, already used, so they say less than a new exam.

| | Right | 95% interval | Void ones missed | Without the 15 told clauses |
|---|---|---|---|---|
| **The exam** | 244 of 300, 81.3% | 72 to 89 | 25% | 79.6% |
| 24 December. Rules corrected after a first review | 244 of 300, 81.3% | 72 to 89 | 23% | 79.6% |
| 24 December. Also, numbers are read the way the clause writes them | 254 of 300, 84.7% | 77 to 92 | 20% | 84.0% |
| 25 December. The 192 rules of today, over what the model had heard in the exam | 242 of 300, 80.7% | 73 to 88 | 25% | 80.0% |

After [the review of the law](LEGAL-REVIEW.md) the table agrees less with this key than before. Most of the difference is in answers that the key calls void or fine and the reviewers call disputed. The key and the reviewers are the same model, asked in different ways, so neither is the truth. The model was not asked again about these clauses, so the topics that the review added are not in this row: the second exam measures them.

## Where it still fails

25 of the 60 clauses of the second exam have a wrong answer on some date. They were read one by one after measuring, and nothing was changed because of them: a system corrected with its own exam needs another exam.

| Why | Clauses | For example |
|---|---|---|
| The table has no topic for it, so nothing was found or the nearest topic was used | r04, r11, r14, r20, r39, r42, r56 | A landlord that answers for no damage, not even one that was hidden on purpose; the name and the photo of a debtor in the hall of the building; rent paid by the week. |
| The small model saw the topic and missed the detail | r22, r27, r29, r35, r46 | Twenty-five years written in words; a fine of half a month of rent for each day; an official index taken for another one. |
| The rule and the key read the same text in another way | r05, r06, r07, r09, r13, r17, r31, r34, r52, r53, r54, r59, r60 | In most of them the table says disputed and the key takes a side. This is where a lawyer is needed. |

## The search

It only feeds the rivals. A right article is among the first six results in 79% of the questions. Four ways of searching were tried on the practice clauses, and searching with the clause as it is won.

## Repeat it

- `qwen2.5:7b-instruct`, digest `845dbda0ea48`, on Google Colab, Tesla T4, 15360 MiB
- `qwen2.5:14b-instruct`, digest `7cdf5a0187d5`, on Google Colab, Tesla T4, 15360 MiB

4 bits, temperature 0 except when the same question is asked several times. Every answer is in [exam/results](../exam/results) and [exam/second](../exam/second), wrong ones included, and what the reader answered before any check is in the files called `heard`. The numbers of this page come out without a model or a graphics card: `uv run python -m letra_chica.evaluate report`.
