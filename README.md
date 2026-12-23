# El Juicio

Does your rental contract hold up? Two AI agents argue about each clause and a third one decides. A quote that is not in the law, word for word, does not count.

![A deposit clause stamped as void, with a red thread that joins it to article 1196](docs/img/key-screen.png)

> **Status:** architecture, decisions and the design of the main screen are finished. The system is not built yet; the screen shows a fictional contract with real legal texts.

## Why it is different

- **Invented citations cannot get through.** A plain function checks each quote, letter by letter, against the article. The model has no say in it.
- **The law has dates.** In Argentina a deposit of several months was void until December 2023, and today it is freely agreed. Change the date and watch the verdict change.
- **No quote, no ruling.** When nothing verified supports an answer, the system says it has none.

## How it works

See the diagram in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), the visual decisions in [docs/DESIGN.md](docs/DESIGN.md) and the reasons in [docs/adr](docs/adr/README.md).

Planned stack: Python, LangGraph, Postgres with pgvector, Claude, and a static site in React. The public site replays recorded trials, so it costs nothing to run and never receives a real contract.

## See it now

Open `design/key-screen.html` in a browser.

## Limits

It reads statutes, not case law. A real quote can still be a poor argument. **This does not replace a lawyer.**

## Credits

Legal texts: [InfoLEG](https://www.infoleg.gob.ar). Motion: [anime.js](https://github.com/juliangarnier/anime) (MIT). Type: Bricolage Grotesque and Courier Prime (OFL).

Built with [Claude Code](https://claude.com/claude-code). The prompts for each stage are in [prompts](prompts/README.md).
