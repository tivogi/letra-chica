# 04. Does the debate earn its cost?

**Read first:** `docs/ARCHITECTURE.md` ("Tests and measurement"), `.claude/skills/eval-harness`, `.claude/skills/cost-aware-llm-pipeline` (its price table may be old), and load the `claude-api` skill.

**Build:**

1. A set of at least forty clauses with the expected verdict, the article and the date, split into one part for improving prompts and another that is opened once. I review the expected answers before you measure.
2. Three systems over the same set: a single call, a single call with articles, and the full debate.
3. For each one: correct verdicts, abusive clauses missed, invented quotes before and after the verifier, "no ruling" answers, tokens, cost and time.
4. A saved cache of answers, so that repeating the report costs nothing.
5. `docs/EVALUATION.md`, written by a command.

**Do not:** let a system that sits the exam write or change its answers, or change the expected answers after seeing results.

**What happened:** the plan was that a person would review the expected answers. No lawyer was available, so two AI examiners wrote them, each one alone. That is weaker, and the protocol says so next to the result. The debate lost, and [ADR 0009](../docs/adr/0009-the-debate-lost.md) records what follows.

**Done when:** I approved the budget, the report was generated, and there is a decision record: keep the debate, simplify it, or change the size of the model. If a single call does as well, say it in the first line.
