# What is not mine

The code, the texts and the design of this repository are under the [LICENSE](LICENSE). This page lists what comes from others, each with its own licence.

| What | From | Licence |
|---|---|---|
| Laws | [InfoLEG](https://www.infoleg.gob.ar), Ministry of Justice of Argentina: official texts, published as [open data](https://datos.jus.gob.ar/dataset/base-de-datos-legislativos-infoleg) | CC BY 4.0 |
| What the models read and argued, in `exam/results` and `trials` | [Qwen2.5](https://github.com/QwenLM/Qwen2.5) 7B and 14B, by Alibaba Cloud | Apache 2.0 |
| Search by meaning | [bge-m3](https://huggingface.co/BAAI/bge-m3), by BAAI. Not included | MIT |
| Debate | [LangGraph](https://github.com/langchain-ai/langgraph) | MIT |
| Type | Jost and Courier Prime | OFL 1.1 |
| First sketch, in `design/vendor` | [anime.js](https://github.com/juliangarnier/anime) | MIT |
| Guidance for agents, in `.claude/skills` | [ECC](https://github.com/affaan-m/ECC), by Affaan Mustafa | MIT, in `.claude/ECC-LICENSE` |

**The words of the law belong to everybody, and the licence of this repository does not cover them.** They were changed in form only: split into numbered units and joined by the dates in which each version was in force (`src/letra_chica/corpus/shelf.jsonl`, `exam/lawbook.md`, `web/public/book.json`). The English versions are a translation made here. The contracts and clauses are invented.

Building the page writes `licenses.txt` next to it, with the full licence of each library and typeface that it carries. The libraries of Python are not included: `uv` downloads them, each with its licence.
