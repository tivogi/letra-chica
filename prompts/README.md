# Prompts

One prompt per stage. Each one works in a new Claude Code session opened in this folder. Finish and commit a stage before starting the next.

| Stage | Result | Status |
|---|---|---|
| [01](01-dated-law.md) | The law by article and date, with tests | Done |
| [02](02-one-clause.md) | One clause judged from end to end | Done, with a local model instead of a paid one |
| [03](03-full-trial.md) | A whole contract, with hostile inputs | Done in part: contracts come cut in clauses, no files are read |
| [04](04-evaluation.md) | Does the debate earn its cost? | Done: it does not, and the table decides |
| [05](05-courtroom.md) | The screen | Done, without React or `anime.js` |
| [06](06-ship.md) | Security pass and ready to publish | In progress |

The prompts stay as they were written, and the project moved on from them: in stage 03 it became clear that a table of rules had to decide, not the model ([ADR 0005](../docs/adr/0005-rules-decide.md)).
