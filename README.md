# El Juicio

Would your rental contract hold up? Pick a contract and the day it was signed. Each clause gets a stamp, sewn with red thread to the exact words of the Argentine law of that day.

![A deposit clause stamped "void in part". A red thread goes from "three months of rent" to "more than the first month of rent" in article 1196](docs/img/page.png)

Argentina has changed its rental rules four times since 2015. The same twelve-month contract was void in 2021 and is lawful today, so an answer without a date is wrong for somebody.

## Try it

```
cd web
npm ci
npm run dev
```

There are three invented contracts and one more tab, **Yours**: a printed form with 17 clauses and their blanks. It is judged while you fill it in, inside the browser. Nothing is sent, and the page has no server to send it to. If an answer needs something that is still blank, it says what.

## Who decides

Not a language model.

| | Does | Does not |
|---|---|---|
| **A local model** (`qwen2.5:7b`) | Reads a clause and says what it does: "asks for a deposit of 3 months", and in which words | Say whether that is legal |
| **A table of 130 dated rules** | Decides, and names the article behind each answer. Six of the 130 have none: they say that the law of that day is silent | Guess: what no rule forbids gets "no objection" |
| **A plain function** | Checks that every quote is in the law of that day, letter by letter | Accept something similar |

What the model reads is checked too: a number that is not written in the clause does not count, and words that are not there are not underlined.

The three contracts of the page were read by that model once, on a rented graphics card, and its answers are in the repository. They lead to the same rulings as our own reading, on every date; a test compares them. The underlined words were chosen by hand. In "Yours" the visitor does the reading, by filling in the blanks.

Two sides and a judge, played by a model twice as big, also argued about each clause. That can be opened in the page, with the quotes that do not exist struck out. It decides nothing, for the reason below.

## Is it right?

**It gave the answer of the key in 244 of 300 questions: 81.3% (95% interval: 72 to 89).** 60 new clauses on five dates, sat once, by a version that was closed before.

| Who answers | Right |
|---|---|
| **This project** | 81.3% |
| Always the commonest answer of each date | 65.7% |
| A model twice as big, with the law found by search | 64.0% |
| The same model, with the law found by search | 59.7% |
| Two sides and a judge | 53.7% |

- **The debate was the first idea of this project, and it lost.** It costs 3.4 times what one question costs and gets no more right, so a table decides. [Why](docs/adr/0009-the-debate-lost.md).
- **The key was written by AI agents, not lawyers.** [Two examiners](docs/EVALUATION-PROTOCOL.md) who never saw the rules agreed in 298 of 300 answers, but they are the same model that helped to write the rules, Claude Opus 5.6, and can share a mistake. No lawyer has reviewed it, and the page says so.
- **The rivals are small local models.** This shows that a written table beats asking them, not that it beats the best model there is.
- Later corrections take it to 254 of 300 (84.7%) on the same questions. That is a second look, and it does not replace the first number.
- It misses 25% of the void answers. It strikes out 4% of the lawful ones.

![Ten ways of answering and their 95% intervals. This system is at 81.3%, apart from the rest, which go from 48.7% to 65.7%](docs/img/exam.png)

Every system, the attacks hidden in clauses and the 18 clauses where it still fails: [the full report](docs/EVALUATION.md).

What tests check on every change:

- The official texts of 2015 and of today are joined by every act in between, and each chain has to end, word for word, in the text in force.
- The table answers the same in Python, where the exam runs, and in the browser: 4,710 cases.
- Every ruling of the page is sewn to words that exist in the official text of that date.

## How it works

```mermaid
flowchart LR
  I[InfoLEG<br/>official pages] --> L[Law by article<br/>and date]
  L --> R[Rules with dates]
  C[Clause] --> M[Local model reads:<br/>topic, numbers, words]
  M --> K{Is it written<br/>in the clause?}
  K --> R
  R --> S[Ruling and article]
  L --> D[Two sides argue] --> Q{Is the quote<br/>in the law?}
  S --> B{{book.schema.json}}
  Q --> B
  B --> W[Page]
```

Details in [the architecture](docs/ARCHITECTURE.md), [the design](docs/DESIGN.md) and [the decisions](docs/adr/README.md).

## Repeat it

```
uv sync
uv run pytest
uv run python -m juicio.corpus.fetch      # the official pages, 4 MB
uv run python -m juicio.page.build        # what the page shows
```

The laws that a rental touches come with the repository, so the tests run without downloading anything. The model runs in [Ollama](https://ollama.com), or on a rented graphics card with the notebook that `cloud/build.py` writes.

## Limits

- **It does not replace a lawyer, and none has reviewed it yet.**
- It reads statutes, not rulings of courts. "Disputed" means that the text leaves it to a judge or is itself argued about.
- Homes only, contracts from August 2015 on, national law. Cities have rules of their own.
- It looks at the law of the day of signing. What a later law does to a running contract is another question.
- The English texts are our translation. The Spanish one decides.

## Credits

Laws: [InfoLEG](https://www.infoleg.gob.ar), Ministry of Justice of Argentina. Model: [Qwen2.5](https://github.com/QwenLM/Qwen2.5) 7B (Apache 2.0). Debate: [LangGraph](https://github.com/langchain-ai/langgraph) (MIT). Type: Jost and Courier Prime (OFL).

Built with [Claude Code](https://claude.com/claude-code). The prompts for each stage are in [prompts](prompts/README.md).
