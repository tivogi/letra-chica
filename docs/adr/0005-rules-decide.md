# 0005. Written rules decide, not the model

**Status:** accepted, 2026-12-23

## Context

The first design let two agents argue and a third one rule, with a check that every quote was literal. The check proves that a text exists. It does not prove that the ruling follows from it, and the same question could get another answer the next day.

The law of rentals is a short list of dated prohibitions with numbers in them: so many months, so many days, such an index. That is a table.

## Decision

The model only reads: what the clause does, with which numbers, in which words. `rules/rules.toml` decides. Each rule has its dates, its condition, the unit of the law behind it and the sentence that explains it, in two languages.

The debate stays as a rival in the exam and as something to read in the page. It decides nothing.

## Alternatives

- **The model rules, with the articles in front:** simpler, and measured in the exam as a rival.
- **The debate rules:** the original idea. It costs several times more, and the exam says whether it is worth it.
- **Train a model:** there is no public set of clauses with their rulings.

## Consequences

The same clause always gets the same ruling, a lawyer can review 109 rules in an afternoon, and an answer is explained by the rule that gave it. In exchange, the table only knows what somebody wrote in it, and a new law means new rules.
