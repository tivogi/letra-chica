# 0003. The public site replays recorded trials

**Status:** accepted, 2026-12-23

## Context

A public page that calls a model can be abused to spend money, and it would receive real contracts with personal data.

## Decision

The site replays trials recorded with the real system over fictional contracts. Live mode exists only on the user's own machine, with the user's own key, and shows the cost.

## Alternatives

- **Live with a daily limit:** one visitor can use it up, and it still receives private documents.
- **Ask visitors for a key:** nobody should paste a key into a stranger's site.

## Consequences

Zero cost and no private data. Visitors cannot try their own contract online, and the page says clearly that the trials are recorded.
