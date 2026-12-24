# 0001. Verify quotes with code, letter by letter

**Status:** accepted, 2026-12-23

## Context

Language models produce citations that look right and do not exist. In a legal text that is the worst possible failure, because it is convincing.

## Decision

Every argument must carry an article number and a literal quote. A plain function checks that the quote is a substring of that article on that date, after normalising spaces. If it is not, the argument is discarded.

## Alternatives

- **Ask another model whether the citation is right:** it can be wrong in the same way, and costs more.
- **Accept similar text:** a single changed word, such as "not", reverses a rule.
- **Show a warning:** people do not read warnings.

## Consequences

The side that failed gets one more try, with the reason. Some good arguments are still lost because the model paraphrased. That is the right side to fail on. Relevance is not covered and is measured apart.
