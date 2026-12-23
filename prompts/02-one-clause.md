# 02. One clause, from end to end

**Read first:** `CLAUDE.md`, `docs/ARCHITECTURE.md` ("Trial, step by step"), and the code in `corpus/` and `quotes.py`. Then load the `claude-api` skill.

**Build** the shortest path that works for a single clause, the deposit:

1. `search/`: words and vectors in one query, filtered by date, merged by rank. The embedding model runs locally.
2. `client.py`: the only place that calls Claude. Typed answers, timeouts, two retries, and token counting with a ceiling.
3. `agents/`: prosecution, defence and judge. Each prompt in its own file, with a version. The contract goes in a delimited block described as data.
4. `graph.py` with LangGraph: search, argue, verify, retry once, judge.
5. `contracts/trial.schema.json` and a command that judges the clause and writes the JSON.

**Tests, all without network:** a fake client that invents a quote, one that corrects it on the second try, one that never does, one that exceeds the budget, and one that times out.

**Do not:** give tools to the agents, store the contract, or print it in logs.

**Done when:** tests pass offline, and one real run with my key judges the deposit clause for 2022 and for today with different results. Show me both files, the tokens and the cost. Ask me before the real run.
