# 01. The law, with dates

**Read first:** `CLAUDE.md`, `docs/ARCHITECTURE.md` ("The law has dates"), ADR 0001, 0002 and 0004.

**Build**, with Python 3.12, uv and Postgres with pgvector in Docker:

1. `corpus/fetch.py`: downloads the pages named in the architecture, saves the original bytes with their hash and date, and waits between requests. The pages may use an old encoding: detect it, do not guess.
2. `corpus/split.py`: splits by article. Keep the literal text, the number and any note about the act that changed it.
3. `corpus/versions.toml`: written by hand, with start date, end date, act and source of each version of articles 794, 1196 and 1222. Unknown periods are declared as such.
4. `quotes.py`: `verify_quote(article, quote, date)`. It normalises spaces and line breaks, and nothing else.
5. The database schema and an idempotent load.

**Write the tests first:** article 1196 on both sides of December 2023, article 1222 before and after 15 December 2026, an unknown period, a quote with one changed word, a quote from another article, and a quote that spans a line break.

**Do not:** call a model, add vectors yet, or complete a missing date from memory. If a date cannot be confirmed in an official source, mark it unknown and tell me.

**Done when:** loading twice leaves the same rows, tests pass, and you print the three articles on both sides of each change so that I can compare them with the official page.
