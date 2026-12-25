"""The local model, through Ollama. Nothing leaves this machine."""

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

HOST = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
CACHE = Path(os.environ.get("JUICIO_CACHE", Path(__file__).parents[2] / "data" / "cache"))
NAME = "qwen2.5:7b-instruct"
PROCESSOR = {"num_gpu": 0, "num_thread": 4}  # leaves the graphics card alone, and two cores free
WRITING = threading.Lock()  # two models can share a memory


@dataclass(frozen=True)
class Answer:
    text: str
    read: int  # tokens
    written: int
    seconds: float

    @property
    def data(self) -> dict:
        return json.loads(self.text)


class Model:
    """Remembers what it already answered: the same question is not paid for twice."""

    def __init__(self, memory: Path | None = None, name: str = NAME, host: str = HOST, place=None):
        """`place` says where it runs: which processor, how many threads."""
        self.name, self.host, self.memory, self.place = name, host, memory, place or {}
        self.answers: dict[str, list] = {}
        if memory and memory.exists():
            for line in memory.read_text("utf8").splitlines():
                try:
                    key, answer = json.loads(line)
                except ValueError:  # cut by a power failure: it will be asked again
                    continue
                self.answers[key] = answer

    def ask(
        self, system: str, user: str, shape: dict, *, limit=300, heat=0.0, seed=7, place=None
    ) -> Answer:
        body = {
            "model": self.name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "format": shape,
            "stream": False,
            "keep_alive": "20m",
            "options": {
                "temperature": heat, "seed": seed, "num_ctx": 6144, "num_predict": limit,
            } | (self.place if place is None else place),
        }  # fmt: skip
        key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]
        if key not in self.answers:
            answer = self._patient(body)
            with WRITING:
                self.answers[key] = answer
                if self.memory:
                    self.memory.parent.mkdir(parents=True, exist_ok=True)
                    with self.memory.open("a", encoding="utf8", newline="\n") as file:
                        file.write(json.dumps([key, answer], ensure_ascii=False) + "\n")
        return Answer(*self.answers[key])

    def _patient(self, body: dict) -> list:
        """A server that is loading a model can fail once or twice."""
        for wait in (5, 20, None):
            try:
                return self._call(body)
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if wait is None:
                    raise
                time.sleep(wait)
        raise AssertionError

    def _call(self, body: dict) -> list:
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            json.dumps(body).encode(),
            {"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=600) as reply:
            done = json.load(reply)
        return [
            done["message"]["content"],
            done.get("prompt_eval_count", 0),
            done.get("eval_count", 0),
            round(done.get("total_duration", 0) / 1e9, 2),
        ]

    def digest(self) -> str:
        with urllib.request.urlopen(f"{self.host}/api/tags", timeout=30) as reply:
            models = json.load(reply)["models"]
        return next(m["digest"] for m in models if m["name"] == self.name)
