"""The local model, through Ollama. Nothing leaves this machine."""

import hashlib
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path

HOST = "http://127.0.0.1:11434"
NAME = "qwen2.5:7b-instruct"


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

    def __init__(self, memory: Path | None = None, name: str = NAME, host: str = HOST):
        self.name, self.host, self.memory = name, host, memory
        self.answers: dict[str, list] = {}
        if memory and memory.exists():
            for line in memory.read_text("utf8").splitlines():
                key, answer = json.loads(line)
                self.answers[key] = answer

    def ask(
        self, system: str, user: str, shape: dict, *, limit: int = 300, heat=0.0, seed: int = 7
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
            },
        }  # fmt: skip
        key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]
        if key not in self.answers:
            answer = self._call(body)
            self.answers[key] = answer
            if self.memory:
                self.memory.parent.mkdir(parents=True, exist_ok=True)
                with self.memory.open("a", encoding="utf8", newline="\n") as file:
                    file.write(json.dumps([key, answer], ensure_ascii=False) + "\n")
        return Answer(*self.answers[key])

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
