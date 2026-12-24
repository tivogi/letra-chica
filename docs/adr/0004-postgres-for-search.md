# 0004. One Postgres for words, vectors and dates

**Status:** replaced by [0006](0006-search-in-memory.md), 2026-12-24

## Context

Each search needs three things at once: exact legal words, similar meaning, and the date. The corpus is small, a few thousand articles.

## Decision

Postgres with pgvector, in Docker. Word search and vector search run in the same query, already filtered by date, and are merged by rank. The vectors come from an open multilingual model that runs locally, so building the corpus costs nothing.

## Alternatives

- **A dedicated vector database:** another service for a problem this size does not have.
- **Vectors only:** they miss exact terms such as "article 1222".
- **SQLite:** enough for the size. Postgres was preferred because it is what this pattern looks like at work.

## Consequences

A search needs Docker. The public site does not. If the evaluation shows that one of the two halves adds nothing, it must go.
