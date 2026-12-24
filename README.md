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

**In the page of today no model has read anything yet.** The three contracts were read by hand, and the page says so. In "Yours" the visitor does the reading, by filling in the blanks.

Two sides and a judge, played by the same model, still argue about each clause. Their debate can be read in the page once it is recorded, and it decides nothing.

## Is it right?

**Not measured yet, and the page says that no lawyer has reviewed it.** The exam is ready: 60 clauses on five dates, answered by [two examiners](docs/EVALUATION-PROTOCOL.md) who never saw the rules, committed before anything sat it. The numbers will be here whatever they say.

What that exam can and cannot show, before anybody sees its result:

- The examiners are AI agents, not lawyers, and they are the same model that wrote the rules, Claude Opus 5.6. They agreed in 298 of 300 answers, but two copies of one model can share a mistake.
- The rivals are small local models. If this system wins, it will show that a written table beats asking them, not that it beats the best model there is.
- Two reviewers then read the rules against the statutes and found mistakes. They are corrected here, and [the protocol](docs/EVALUATION-PROTOCOL.md) lists them. The first number of the exam will be the one of the table as it was, mistakes included.

What is checked today, by tests:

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
