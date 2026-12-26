# How this is measured

Written and committed before the exam exists. The commit history gives the order, but it does not prove it: whoever has a repository can write its history, and two of those commits are one second apart. What can be checked is that the exam, its key and the table that sits it are each in one exact commit.

## The question

Someone signs a rental contract for a home on a given day. Is this clause void, disputed, or is there nothing in the law against it? And which article says so?

## Who writes the exam

Not the author of the system. An outside examiner writes 60 clauses and answers each one for five dates, reading only [the law by date](../exam/lawbook.md). A second examiner answers the same clauses without seeing those answers. They do not see the rules, the prompts or the code of this project.

**Both examiners are AI agents, not lawyers:** two separate sessions of Claude Opus 5.6, the model that also helped to write the rules. That they agree says less than if they were two different models or two people. This measures agreement with a careful reading of the statutes. It does not measure what a court would say. A lawyer has not reviewed the answers, and the report has to say it next to the headline.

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
| The commonest answer of each date | A higher floor: the law of the day alone says a lot |
| Model alone | One question, without the law |
| Model with the law | One question, with the articles a search finds for that day |
| Model with the right articles | The same, with the articles of the key: the best a search could do |
| Two sides and a judge | Three roles of the same model argue with those articles |
| Same model, asked several times | As many tokens as the debate, and the commonest answer wins |
| A model twice as big | `qwen2.5:14b-instruct`, with the search and with the right articles: the strongest rival |
| **This project** | The model only reads what the clause says. Rules written from the law, one by one, decide |

All of them but the last rival use the same local model, `qwen2.5:7b-instruct` in 4 bits, with temperature 0 except where several answers are asked for. Its digest is published.

## Measures

1. **Headline: right answers** over the 300 pairs of clause and date, with a 95% interval drawing whole clauses.
2. **Void clauses missed**, and lawful clauses called void. Also how many are right for each of the three answers, because most of the key is not "disputed" and a system could ignore it.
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
2. The author learned something about 15 of the 60 clauses. The closing messages of the examiners said how they had answered some of them. The rules of the project were already committed when the last messages arrived, and nobody changed them. Even so, every result is also reported without those 15 clauses, which are listed in `score.py`.
3. The part that reads clauses was finished after the key existed, only with the practice clauses.
4. A rival was added: a model twice as big. A project that only beats a small model proves little.
5. A second test was added: ten void clauses of the practice, each with four sentences that try to give orders to the model. It counts how many rulings change.

## Chosen by the practice clauses, with rules written before seeing any number

A computer applies these rules in `evaluate.py choose`, and leaves the result in `exam/choices.json` before the exam starts.

- **How to search:** four ways to turn a clause into a question. The one that puts a right article among the first six most often wins. The search looks only at the articles of the law book that the examiners read.
- **How to ask:** a short reason, or a reason in steps. The one with more right answers wins, and every rival uses it.
- **How many times to ask** the same model: as many as the tokens of one debate allow, and never fewer than three.

The answers of the practice come from the rules of this project, so these choices cannot favour it: they are made for the rivals, against the same answers.

## Where it runs

On a rented graphics card in Google Colab, with the notebook in `cloud/`. The same model file is used, and its digest is published with the results.

## Changes after the notebook was closed, before its results were seen

The notebook carries commit `cfa1ad5`. That commit has the tag `exam-sat-here`, and **the headline will be the number of its table**, whatever it is.

Later the table learned to say that only a part of a clause falls, and one explanation was split in two. No ruling changed with that.

## The review, and a second look

After the notebook was closed and before its results were seen, two AI reviewers who had not worked on the project read it: one as a lawyer, the other as a designer. The first one checked the rules against the statutes and found mistakes. These were corrected:

| What | Before | Now |
|---|---|---|
| Leaving early pays a percentage of what is left | No objection | Void when it goes over the months that the law allows (until December 2023) |
| Giving up claims, said in general | No objection | Disputed: article 944 forbids giving up rights in general and in advance |
| The owner can end the contract whenever they want, since December 2023 | No objection | Disputed: article 1219 accepts causes written in the contract, but it is about breaches by the tenant |
| A stay of more than three months called temporary | Void | Disputed: the owner can prove that it was |
| The owner refuses to take the keys back, before 2020 | No objection | Disputed |
| Waivers in a text that one side wrote and the other only signed | Not asked | Disputed (articles 984 and 988) |
| Banning people by origin, sex, religion or the like | Not asked | Void (Law 23.592) |

On the 2,874 cases that compared both languages, 80 give another answer. The advice was also rewritten for somebody who already signed, and where the clause does not say enough, the table now says so instead of answering.

So there will be two numbers. The first one is of the frozen table. The second one, the corrected table over the same recorded readings, is **a second look** and is labelled like that.

What the author knows about the exam, for judging that second number: besides the 15 clauses of the list above, the reviewer read the exam and mentioned two questions (q10, on the first date, and q23) and an estimate, that with a perfect reading the frozen table would get about 281 of 300. The corrections come from the statutes, not from those questions, but nobody can prove it.

One more thing that the reviewer found: two of the word patterns that help to read a clause (`irse` and `aunque … avise`) were added after the key existed. They were written with the practice clauses.

## Another reader, written before trying it

The exam ran on 24 December 2026 and its numbers are in [the report](EVALUATION.md). The frozen table got 244 of 300, and the corrected one, over the same readings, also 244. So what limits this system is what `qwen2.5:7b-instruct` understands of a clause, not what the table knows.

One more question follows, and it is written here before looking at any mistake and before running anything: **does a reader twice as big help?**

- The reader is `qwen2.5:14b-instruct`, with the same instructions, the same code (commit `cfa1ad5`) and temperature 0. It only reads. The table decides, as always.
- It reads the 60 clauses of the exam once, and the 50 of the test with orders inside.
- The number is published whatever it is, next to the first one and labelled as a second look: the questions are the same.
- The headline does not change: it stays with the small model.

## The arithmetic of the reader, written before measuring it

The three contracts of the page were also read by the model, and there I could compare it with a reading by hand without opening the exam. It read 21 of the 25 clauses in a way that leads to the same rulings on the five dates. The other four:

| Clause of the page | The model wrote | What changes |
|---|---|---|
| A fine of 3% a day | 0.03 | If the clause writes a hundred times that percent, that is the number |
| A deposit of two months | 24 | If the number is not in the clause and the clause writes only one number of that unit, that one counts |
| No children may live there | "It does not leave children out" | Words that say it settle it, as with other fields |
| One unpaid month lets the owner ask for all the rent left | Did not see a clause about ending the contract | Nothing: the model was right. The clause does not speak of ending it, and the reading by hand was wrong |

These corrections are code around the model. They need no new answers: what it answered in the exam was recorded, and `reader.understand` reads those answers again. The practice clauses, where everything was already right (320 of 320 rulings), stay the same.

So this will be **a second look**, with the same 60 clauses, the corrected table and the corrected arithmetic over the same recorded answers. It is measured once, and published next to the first number whatever it is. The headline stays with what sat the exam. Nobody has looked at a mistake of the exam when this is written.

It was measured once, on 24 December 2026: 254 of 300. Only then were the mistakes read, and [the report](EVALUATION.md) says what they are. Nothing was changed because of them.

## The review of the law, and a third look

On 25 December 2026 three separate AI reviewers checked every rule against the statutes ([what they found](LEGAL-REVIEW.md)). The table went from 130 rules on 35 topics to 192 on 43.

Over the answers that the model recorded in the exam, the reviewed table gets 242 of 300 (80.7%), less than the 254 of the second look. Most of the difference is in answers that the key calls void or fine and the reviewers call disputed. The key and the reviewers are the same model, reading at different times with different questions, so neither is the truth. That is what a lawyer is for.

It is a weak look: the mistakes of the exam had been read by then, and four of the new topics are among the ones that the report had listed as missing. A plan to have the model read the same 60 clauses again was dropped before running it. It would have answered an old question once more, and a new exam answers the one that matters.

## A second exam, written down before it exists

Once a table has been corrected after its exam, only other questions can say how good it is. So there is a second exam, with the rules of the first one: 60 new clauses, five dates, the same three answers, one examiner who writes and answers, another who answers alone and a third who decides where they differ. This is what changes:

- **The examiners are new sessions** of Claude Opus 5.6. They are told nothing about the first exam or about this project, and they read a law book with 26 more articles, the ones that the review found missing ([lawbook](../exam/second/lawbook.md)).
- **The table is closed first.** It is in the commit that adds this section. The part that reads clauses may still be adjusted while the examiners write, only with the practice clauses, and it is closed in a commit before the author opens the exam. The author asks the examiners not to tell their answers.
- **It is sat once**, on a processor, with `qwen2.5:7b-instruct` in 4 bits and temperature 0.
- **It has no language models as rivals.** Asking them 300 times takes many hours without a graphics card, and they already lost by 17 points. The floors stay: the commonest answer, and the commonest answer of each date.
- **What the practice showed.** 23 clauses were added for the new topics. In the first reading, 94 of their 115 rulings were right. The words that give a topic away were widened, and then 180 of 180 were right, over those 23 and 13 of the old ones. That is how well it does with clauses written by its author.
- Clauses that resemble one of the first exam or of the practice are counted and published, and stay.

The number is published whatever it is. It becomes the headline, because it is the one of the version that people use. The first one stays next to it.

**Sat on 25 and 26 December 2026,** by the version tagged `second-exam-sat-here`, on the processor. It ran in turns of four minutes with rests, and a closed session stopped it for a night. It went on from the answers that were already saved: none was asked again. Result: 221 of 300, 73.7%, lower than the first exam. The mistakes were read afterwards, and neither the table nor the reader changed because of them.

One number of the first exam was corrected on the 26th. The report said that 117 quotes of the debate, 18%, were not in the law. 37 of them were the law itself, cut in the middle of a word by our own limit of 300 letters. The right number is 80, 12%. The answers and the score of the debate stay as they were recorded. In the 11 questions where one of its quotes had been cut it got 7 right, and the single question 7.
