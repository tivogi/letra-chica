"""What each text means, as numbers. A local model: building the index costs nothing."""

import hashlib
import json
import urllib.request
from pathlib import Path

from letra_chica.model import CACHE, HOST

NAME = "bge-m3"
MEMORY = CACHE / "vectors.jsonl"
BATCH = 16
LONGEST = 6000  # letters: the longest articles are cut, their title is not


def key_of(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def embed(texts: list[str]) -> list[list[float]]:
    body = {"model": NAME, "input": texts, "truncate": True, "keep_alive": "20m"}
    request = urllib.request.Request(
        f"{HOST}/api/embed", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=600) as reply:
        return json.load(reply)["embeddings"]


def remembered(memory: Path = MEMORY) -> dict[str, list[float]]:
    if not memory.exists():
        return {}
    known = {}
    for line in memory.read_text("utf8").splitlines():
        try:
            key, vector = json.loads(line)
        except ValueError:  # cut by a power failure: it will be asked again
            continue
        known[key] = vector
    return known


def of_texts(texts: dict[str, str], memory: Path = MEMORY, tell=lambda done, of: None) -> dict:
    """Vectors by key. What was embedded once is not embedded again."""
    known = remembered(memory)
    missing = [key for key in texts if key not in known]
    memory.parent.mkdir(parents=True, exist_ok=True)
    with memory.open("a", encoding="utf8", newline="\n") as file:
        for i in range(0, len(missing), BATCH):
            keys = missing[i : i + BATCH]
            for key, vector in zip(keys, embed([texts[k][:LONGEST] for k in keys]), strict=True):
                known[key] = [round(x, 5) for x in vector]
                file.write(json.dumps([key, known[key]]) + "\n")
            tell(i + len(keys), len(missing))
    return {key: known[key] for key in texts}
