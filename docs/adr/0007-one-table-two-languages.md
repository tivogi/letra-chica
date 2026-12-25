# 0007. One table of rules, two evaluators

**Status:** accepted, 2026-12-24

## Context

The exam measures the rules in Python. The page has to apply them in a browser, to a form that a visitor is filling in. If the two differ, the page shows something that nobody measured.

## Decision

The table is written once. The build parses each condition into a small tree and puts it in `book.json`; the page only walks trees. The build also writes 8,412 cases with the answers of Python: every kind, date and landlord, and whether the text was already written, with values on both sides of each limit. The page has to give the same ruling, the same rule and the same cap in all of them.

A short copy of the law, the 166 articles that a rental touches, is committed. A test compares it with the official pages when they are there.

## Alternatives

- **Python in the browser:** more than 10 MB to compare a few numbers.
- **Every answer computed in advance:** the form has too many combinations.
- **Write the rules in TypeScript:** two tables would drift apart.

## Consequences

About a hundred lines are written twice, and tested against each other. Changing a rule means running the build, and a test fails if somebody forgets.
