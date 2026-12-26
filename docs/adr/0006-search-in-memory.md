# 0006. Search in memory, by meaning only

**Status:** accepted, 2026-12-24. Replaces [0004](0004-postgres-for-search.md)

## Context

With the rules deciding, the search has one job left: to put articles in front of the rivals and of the two sides. On any day that is a law book of some 140 articles.

## Decision

An exact scan over the vectors, in memory, with `numpy`. Which question to ask is chosen in the exam with the practice clauses, by a rule written before seeing the numbers.

Word search was dropped. A contract and the Code use different words for the same thing: "multa" and "cláusula penal".

## What was checked

The same questions were asked to Postgres with pgvector, with 2,737 versions of 2,680 articles loaded: 61 practice clauses on five dates. **The six articles were the same in 305 of 305.** Each query took 3.7 ms there, on a processor.

## Alternatives

- **Keep Postgres:** the same answers, and whoever repeats the exam needs Docker.
- **An approximate index:** it exists for millions of rows.

## Consequences

The exam runs with Python and a model, nothing else. `search/store.py` and `compose.yaml` stay: they are the version for a corpus that does not fit in a hand. `python -m letra_chica.search.compare` repeats the check.
