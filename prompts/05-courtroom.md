# 05. The courtroom

**Read first:** `docs/DESIGN.md`, `design/tokens.css`, `design/key-screen.html` (approved: it is the reference), and `contracts/trial.schema.json`.

**Build** in `web/`, with Vite, React and strict TypeScript:

1. A player for recorded trials: a pure state that receives time and actions, with types generated from the schema.
2. The approved screen: contract, hearing, law, thread and stamps, with the two dates.
3. Every state in `DESIGN.md`. A rejected quote is shown crossed out with its reason: it is the proof that the verifier works, so do not hide it.
4. Spanish and English. The law stays in Spanish, with an English explanation next to it.
5. A technical view, one click away: articles found, arguments discarded, tokens and time of each step.

**Do not:** redesign, call any model, or add another motion engine besides `anime.js`.

**Check with your own eyes:** 390, 768 and 1440 px, both languages, all clauses, both dates. The thread must never cross text. At least three rounds of corrections.

**Done when:** tests and build pass, everything works with the keyboard, axe reports no serious problems, and reduced motion was tried.
