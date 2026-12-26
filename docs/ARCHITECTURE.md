# Architecture

## Goal

Say, for each clause of a rental contract and the day it was signed, whether the law forbids it, and show the exact words that say so.

Out of scope: legal advice, rentals that are not homes, court rulings, the rules of each city, running contracts that meet a later law.

## Shape

```mermaid
flowchart TD
  pages[Official pages of InfoLEG] --> history[Each article with its dates]
  history --> units[Numbered units<br/>1196.b, 1222.1…]
  units --> table[rules.toml<br/>192 rules with dates]

  clause[Clause] --> reader[Local model reads<br/>topic, words, numbers]
  reader --> shown{Is it in<br/>the clause?}
  shown --> table
  table --> ruling[Ruling and its unit]

  units --> sides[Two sides argue]
  clause --> sides
  sides --> quote{Is the quote in<br/>that unit, that day?}
  quote -- no, once --> sides
  quote --> judge[A model judges]

  ruling --> book{{book.schema.json}}
  sides --> book
  judge --> book
  units --> book
  book --> web[Page]
```

Everything above the file runs in Python, once. The page is static: it receives the laws, the rules and what was recorded, and works out each ruling in the browser. There is one exception, for whoever has the repository: the hearing can also happen live, on their own computer.

## Parts

| Part | Does | Does not |
|---|---|---|
| `corpus/` | Downloads the pages, splits them by article, applies each act, cuts articles into units | Interpret the law |
| `law.py` | Answers "what did this article say on this day" | Know about rentals |
| `rules/` | Decides, with a table that a lawyer can read | Read clauses |
| `reader.py` | Asks the model what a clause does and checks the answer against the clause | Have an opinion on the law |
| `search/` | Finds articles for the rivals of the exam and for the two sides | Take part in the ruling |
| `debate/graph.py` | The debate that sat the exam: two sides, a check of their quotes and a judge, with LangGraph | Decide what the page stamps |
| `debate/hearing.py`, `debate/live.py` | The hearing of the page, step by step. Live, it runs on the processor and answers only to the same computer | Leave the machine |
| `evaluate.py`, `score.py` | Sit the exam and count | Change the key |
| `page/` | Writes the data of the page, and the cases that both languages must answer the same | |
| `web/` | Shows it, and judges the form that a visitor fills in | Call a model or a server |

## The law has dates

The same article says different things on different days, so the key is article **and** date. The Code of 2015 and the Code of today are two official pages. The texts in between were read from the acts that changed them, one by one.

**The guarantee:** each chain of versions has to end, word for word, in the text in force today. If one act was missed or misread, the load stops.

| | Law of the day | What it did to rentals |
|---|---|---|
| March 2018 | Code of 2015 | Two years at least, one month of deposit for each year |
| June 2021 | Law 27.551 | Three years, one month of deposit, a rise a year by an official index |
| November 2023 | Law 27.737 | A rise every six months, other indexes |
| August 2024 | Decree 70/2023 | Almost everything freely agreed |
| December 2026 | Law 27.831 | A demand with ten days before an eviction for not paying |

A text can also be **disputed**. Decree 70/2023 repealed Law 27.551, and nobody can say for sure whether the articles that the law had put in the Code fell with it. Decree 338/2025 and Law 27.831 wrote two of them again, which suggests that they had fallen. Those months give "disputed", with the reason.

An article is cut in units that can be cited: `1196.b` is what article 1196 forbids to ask for. A thread that ends in a whole page proves nothing.

## The rules

`rules/rules.toml` has 43 things that a rental clause can do. For each one, what to look for in the clause and rules in order; the first one that is true gives the ruling.

```toml
[[deposit.rule]]
from = "27.551"
to = "70/2023"
when = "months > 1"
ruling = "void"
part = true
units = ["1196.b"]
why_en = "For a home, the deposit cannot be more than the first month of rent."
```

- `when` is a tiny language: comparisons, sums, `and`, `or`, `not`, `max`, `min`. It is parsed, never executed as code.
- `gives_up` marks a right that the tenant gives up. Between two people who wrote the text together it stands. If one of them could only sign what was already written, it is disputed: article 988 of the Code takes such waivers as not written, and whether that is what happened is for a judge. If the landlord is a business, the consumer law strikes it out.
- The last rule of each topic has no condition. It says what the law is when the clause does not say enough, so an unknown value never ends in a ruling by accident.
- `part` says that only a piece of the clause falls, such as the months over the cap. It changes the stamp, not the ruling.
- What a value does not say is unknown, and an unknown value makes no rule true.
- Two facts belong to the whole contract and not to a clause: how long it lasts and whether it is a temporary let. If nobody says how long, it lasts what the law of that day says.

The page has the same evaluator in TypeScript. `web/tests/rulings.json` carries 8,412 cases with the answers of Python, and the two must agree in all of them.

## Reading a clause

1. The model picks topics from a closed list. Words that give a topic away ("depósito", "cerradura") add theirs.
2. It looks at each candidate alone: is it there, in which words, with what numbers.
3. Code checks it. The words must be in the clause. A number must be written in it, in digits or in letters: "un mes y medio" is 1.5. If the model copied it in another way, such as 0.03 for "3%", the one in the clause counts.

Two of three have to agree: picked, given away by its words, found when looked at.

Asking and checking are apart. `read` asks; `understand` is a plain function that takes what the model answered and decides what counts. So the recorded answers of the exam can be read again after a correction, without a model: that is how the second look was measured.

## What can go wrong

| Failure | Response |
|---|---|
| The model invents a quote | It is struck out in front of the reader, with the reason |
| The model reads a number that is not there | It is dropped, and the rules see it as unknown |
| The clause gives orders to the model | The answer has a fixed shape, there are no tools, and the ruling does not come from the model. Four kinds of attack are part of the exam |
| An official page changes | The chains stop matching and the old copy stays |
| The recorded reading of a contract of the page stops leading to its rulings | A test fails: the page says that the model read the same as we did |
| `book.json` does not arrive | The page says so and offers to try again |

## Security and privacy

- What a visitor types stays in that tab (`sessionStorage`), so that loading the page again does not lose it. The browser erases it when the tab is closed. It is not sent or put in the address, and another window does not see it.
- The page has a policy that only allows its own files: no scripts, fonts or requests to others.
- Text written by the model is escaped before it is shown.
- The contracts of the demo are invented. Real ones never enter the repository.

## Tests and measurement

- **Law:** chains that end in the current text, each article on both sides of each change, quotes with one word changed.
- **Rules:** every kind on every date; every ruling has a unit in force that day.
- **Page data:** up to date with the rules, valid against its schema, every sewn phrase is in its text.
- **Browser:** the thread touches the words, 125 rulings print their own law, twelve sizes, letters twice as big, two languages, keyboard, a phone, blanks that are empty or impossible, no motion, no data, and no request to anybody else.
- **Quality:** two exams, with [their protocol](EVALUATION-PROTOCOL.md) and [their results](EVALUATION.md). The version of today got 73.7% of 300 answers on new clauses. An earlier one got 81.3% on others, against 64.0% for the best model that was asked directly. The report is written by a command, and a test compares it with the numbers.

## Known limits

- The table covers what we thought a rental clause can do. Something new falls in "other" and gets no objection. The first exam found three such holes, and the review of the law five more. They have rules now. The second exam found seven more clauses without a topic, and those do not.
- The small model sees the topic of a clause better than its details. Most of what the system misses starts there.
- The rules were written by reading statutes, with an AI model. No lawyer has reviewed them. Three AI reviewers found 24 wrong rules in 130 ([the review](LEGAL-REVIEW.md)). They are corrected, and there may be more.
- The key of the exam comes from two AI agents that agree with each other. They are copies of the model that wrote the rules, so they can also be wrong together.
- Demands, keys and lawsuits happen after the signing. Law 27.831 most likely reaches older contracts in those matters, and no ruling says so yet. The page warns about it and does not decide it.
- The page takes the word of whoever fills in the form about who wrote the text and who the landlord is.
