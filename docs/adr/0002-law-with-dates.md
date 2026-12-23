# 0002. Store every article with the dates it was in force

**Status:** accepted, 2026-12-23

## Context

Rental law in Argentina changed in 2020, in December 2023 and again in December 2026. A contract is judged by the text in force on its own date. An index with a single "current" copy answers old cases with new law, and nobody notices.

## Decision

The unit of the corpus is a version of an article: text, start date, end date, act that changed it, source and hash. Every search receives a date.

## Alternatives

- **Only the current text:** simple, wrong for most signed contracts.
- **One index per law:** the same article would appear in several with no order between them.

## Consequences

Loading a change takes manual care, and periods that were not confirmed are marked as unknown. In exchange, comparing two dates becomes a feature of the product.
