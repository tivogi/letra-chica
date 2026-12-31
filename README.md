# Letra Chica

Understand a rental contract before you sign it. Pick a contract and the day it was signed: each clause gets a stamp, sewn with red thread to the exact words of the Argentine law of that day, and a reason in plain words.

**[Open it](https://tivogi.github.io/letra-chica/)** in your browser. There is nothing to install.

![A deposit clause gets its stamp, and a red thread runs from "two months of rent" to the words of article 1196. With another date the law changes, and so does the stamp](docs/img/law.gif)

The whole story, 34 seconds with sound.

https://github.com/user-attachments/assets/1b354eaf-9186-40b7-b468-7beb8d735bbf

*Letra chica* is Spanish for small print. Argentina has changed its rental rules four times since 2015: the same twelve-month contract was void in 2021 and is lawful today, so an answer without a date is wrong for somebody. Most clauses are fine, and the page says that too.

## Try it

```
cd web
npm ci
npm run dev
```

There are three invented contracts and one more tab, **Yours**: a printed form with its blanks. It is judged while you fill it in, inside the browser. Nothing is sent, and the page has no server to send it to. If an answer needs something that is still blank, it says what.

![The whole page: the contract on the left, the law of that day on the right, and the thread between them](docs/img/page.png)

## Who decides

Not a language model.

| | Does | Does not |
|---|---|---|
| **A local model** (`qwen2.5:7b`) | Reads a clause and says what it does: "asks for a deposit of 3 months", and in which words | Say whether that is legal |
| **A table of 192 dated rules** | Decides, and names the article behind each answer | Guess: what no rule forbids gets "no objection" |
| **A plain function** | Checks that every quote is in the law of that day, letter by letter | Accept something similar |

What the model reads is checked too: a number that is not written in the clause does not count, and words that are not there are not underlined.

## Watch the judges

Each clause has a hearing. One voice speaks for the tenant, another for the landlord, a function strikes out the quotes that do not exist, and an AI judge decides and explains why. Then the written rule has the last word, and the page says when the two disagree.

![Three columns: what the tenant's voice says, the text of the law and what the agency's voice says. Red threads join each quote to the law, and below the written rule decides](docs/img/sides.png)

On the public page the hearings are recordings of a 14B model. To see one happen, with nothing but the processor and 5 GB of memory:

```
ollama pull qwen2.5:7b-instruct
uv run python -m letra_chica.debate.live      # and open the page with ?live
```

## Is it right?

The answer is void, disputed or nothing against it. Each clause is signed on five dates.

**On 60 clauses that it had never seen, this version gave the answer of the key in 221 of 300 questions: 73.7% (95% interval: 64 to 83).** Always giving the commonest answer of each date gets 62.3%. It misses 27% of the void answers and strikes out 4% of the lawful ones.

That is the second exam. The first one was sat by an earlier version against other ways of answering, all on the same questions. It got 244 of 300, 81.3%:

| Who answers | Right |
|---|---|
| **This project, earlier version** | 81.3% |
| Always the commonest answer of that date | 65.7% |
| A 14B model that reads the law | 64.0% |
| A 7B model that reads the law | 59.7% |
| Two agents that argue and a judge | 53.7% |

Then three reviews found wrong rules in the table. We corrected them, and a corrected table needs new questions: that is why there are two exams. The second number is lower. The intervals overlap, so it does not show that the correction made it worse, or better.

Before trusting either number:

- **The keys were written by AI agents, not by lawyers.** Two of them answered each exam on their own, with only the laws in front, and agreed in 298 and 299 of 300.
- **The rivals are small models.** We do not know how the best one there is would do.

Every mistake, the debate that lost and what else was measured: [the report](docs/EVALUATION.md). The rules were fixed first, in [the protocol](docs/EVALUATION-PROTOCOL.md).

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

What tests check on every change:

- The official texts of 2015 and of today are joined by every act in between, and each chain has to end, word for word, in the text in force.
- The table answers the same in Python, where the exam runs, and in the browser: 8,412 cases.
- Every ruling of the page is sewn to words that exist in the official text of that date.

## Repeat it

```
uv sync
uv run pytest
uv run python -m letra_chica.corpus.fetch      # the official pages, 4 MB
uv run python -m letra_chica.page.build        # what the page shows
```

The laws that a rental touches come with the repository, so the tests run without downloading anything. The model runs in [Ollama](https://ollama.com): on the processor with `--processor`, or on a rented graphics card with the notebook that `cloud/build.py` writes.

## Limits

- **It does not replace a lawyer, and none has reviewed it yet.** Three AI reviewers did, and found 24 wrong rules in the first 130. [What was wrong and what is still open](docs/LEGAL-REVIEW.md).
- It reads statutes, not rulings of courts. "Disputed" means that the text leaves it to a judge or is itself argued about.
- Homes only, contracts from August 2015 on, national law. Cities have rules of their own.
- It looks at the law of the day of signing. Demands and lawsuits follow the law of their own day, and the page warns about it.
- The English texts are our translation. The Spanish one decides.

## Credits

Laws: [InfoLEG](https://www.infoleg.gob.ar), Ministry of Justice of Argentina. Model: [Qwen2.5](https://github.com/QwenLM/Qwen2.5) 7B (Apache 2.0). Debate: [LangGraph](https://github.com/langchain-ai/langgraph) (MIT). Type: Jost and Courier Prime (OFL).

## How it was built

With [Claude Code](https://claude.com/claude-code), one stage at a time. Every agent reads the same [instructions](AGENTS.md), each stage has its [prompt](prompts/README.md), and each decision is [written down](docs/adr/README.md) with what was discarded. One command, `node check.mjs`, runs every check here and in CI. The files with results are [closed](.claude/settings.json) to edits by hand, and [a reviewer](.claude/agents/reviewer.md) that did not write the change looks for the mistakes this project is prone to.

The history was rewritten once, just before it was published, to change the author's address and the licence file. Dates, code and messages are the originals, and the commit numbers that the documents quote were updated.

## License

Copyright © 2026 Tomás Vicente. You may read and run this code for noncommercial purposes. Changing it, copying it into another project or distributing it needs my written permission: [PolyForm Strict 1.0.0](LICENSE). The source is public, but this is not open source.

What comes from others keeps its own licence: [NOTICE.md](NOTICE.md).
