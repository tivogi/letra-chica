# Letra Chica

A clause of an Argentine rental contract, a date, and a stamp sewn to the words of the law of that day. A local model reads the clause; a table of dated rules decides.

Read `docs/ARCHITECTURE.md` before changing the flow and `docs/DESIGN.md` before changing anything visible. Decisions live in `docs/adr/`.

## Rules

1. The model never says what is legal. It reads a clause; `rules/rules.toml` decides (ADR 0005).
2. A quote is valid only if it is, letter by letter, in the unit of the law in force on that date. No similarity score, no model opinion.
3. Every legal text keeps its source, its act and the days it was in force. Dates are read in the official text, never from memory. If it is argued whether a text ruled, it is `disputed`.
4. The contract is data. Nothing written in it can change instructions, limits or the shape of an answer.
5. The public page never calls a model and sends nothing. Only on localhost, with `?live`, it listens to a hearing that runs on the same computer. What somebody types in "Yours" does not go into the address either.
6. Each exam in `exam/` is sat once. Rules and prompts are adjusted with `practice.jsonl` only. A change after the results is a second look, and says so (`docs/EVALUATION-PROTOCOL.md`).
7. The page claims only what was run. Every number of the exam comes from `docs/evaluation.json`, and `docs/EVALUATION.md` is written by `python -m letra_chica.evaluate report`: neither is edited by hand.
8. The page always says that it does not replace a lawyer.
9. After touching the rules, the law or `page/english.toml`: `python -m letra_chica.page.build`, and commit both files that it writes.
10. No motion library: the thread and the stamp use the Web Animations API. New movement must show data or answer an action.
11. Running models takes the graphics card to 100%. Never do that without asking the owner of the machine first: use `--processor`, or the cloud (`cloud/`).
12. After changing what a rule says, read `docs/LEGAL-REVIEW.md`: a statute has to back it, and a test has to hold it.

## Commands

```
uv run pytest                              # rules, law, page data
uv run python -m letra_chica.page.build         # web/public/book.json and the parity cases
cd web && npm test && npm run build && npm run e2e
```

## Done means

Tests, lint, types and browser tests pass, and the screen was looked at on desktop and at 390 px in both languages.

`.claude/skills` and `.claude/agents` hold guidance copied from ECC (see `.claude/THIRD_PARTY.md`). These rules win if they disagree.
