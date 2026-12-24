# How this is measured

Written and committed before the exam exists. The commit history shows the order.

## The question

Someone signs a rental contract for a home on a given day. Is this clause void, disputed, or is there nothing in the law against it? And which article says so?

## Who writes the exam

Not the author of the system. An outside examiner writes 60 clauses and answers each one for five dates, reading only [the law by date](../exam/lawbook.md). A second examiner answers the same clauses without seeing those answers. They do not see the rules, the prompts or the code of this project.

**Both examiners are AI agents, not lawyers.** This measures agreement with a careful reading of the statutes. It does not measure what a court would say. A lawyer has not reviewed the answers, and the report has to say it next to the headline.

- The key is what both say. Where they differ, a third examiner reads both reasons and decides. How often they differ is published with Cohen's kappa.
- The examiners also mark which articles support each answer.
- Clauses are not removed for being hard. A clause that cannot be understood stays, and counts.

## The five dates

| | Day | Law in force |
|---|---|---|
| A | 2018-03-01 | Code of 2015 |
| B | 2021-06-01 | Law 27.551 |
| C | 2023-11-15 | Law 27.737 |
| D | 2024-08-01 | Decree 70/2023 |
| E | 2026-12-20 | Law 27.831 |

The contract is signed, and the argument happens, on that day. New laws and running contracts are another question (article 7 of the Code) and are not in this exam.

## The three answers

- **Void:** a rule of that day that the parties cannot set aside forbids the clause, whole or in part.
- **Disputed:** the text of that day is itself argued about, or the law leaves the answer to a judge who must weigh the case.
- **Nothing against it:** no rule of the law book forbids it, however harsh it is.

## What is compared

| System | What it is |
|---|---|
| Always the commonest answer | The floor |
| Model alone | One question, without the law |
| Model with the law | One question, with the articles a search finds for that day |
| Model with the right articles | The same, with the articles of the key: the best a search could do |
| Two sides and a judge | Three roles of the same model argue with those articles |
| Same model, asked several times | As many tokens as the debate, and the commonest answer wins |
| **This project** | The model only reads what the clause says. Rules written from the law, one by one, decide |

All of them use the same local model, `qwen2.5:7b-instruct` in 4 bits, with temperature 0 except where several answers are asked for. Its digest is published.

## Measures

1. **Headline: right answers** over the 300 pairs of clause and date, with a 95% interval drawing whole clauses.
2. **Void clauses missed**, and lawful clauses called void.
3. **Every date right:** share of clauses with the five answers right.
4. **Supported:** of the answers that are right, how many cite an article that the key also cites.
5. **Reading:** how often the model understands what the clause is about.

## Rules of the game

- Prompts and rules are written with other clauses, in `exam/practice.jsonl`, written by the author. The exam is opened once.
- If the exam shows a mistake, it is written down. A corrected version may be measured again, but it is labelled as a second look and the first number stays.
- The answers of every system to every question are published, also the wrong ones.
- If the debate does not beat the same number of tokens without debate, the report says so and the debate decides nothing.

## Changes after the exam was written, before anything sat it

1. The first examiner found a hole in the law book: it mentioned the ban on indexing (Law 23.928, articles 7 and 10) without printing it. Both articles were added. The first examiner looked again only at the answers that depend on them, and the second one read the complete book. The author had seen neither the questions nor the answers.
