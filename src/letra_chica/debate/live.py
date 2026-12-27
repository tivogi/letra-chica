"""The hearing while it happens, on this computer only: python -m letra_chica.debate.live

The page, opened on localhost with `?live`, listens here. The public one has no server and plays the
recordings. It answers only to this machine and only about the clauses of the three contracts.
"""

import json
import re
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse

from letra_chica.debate.hearing import MEMORY, hear, names, trial
from letra_chica.model import Model
from letra_chica.rules.table import days

PORT = 8765
HOME = re.compile(r"^http://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$")
ONE = Lock()  # one hearing at a time: the model takes the whole processor


class Hearing(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        name = f"{query.get('contract')}/{query.get('clause')}"
        try:
            day = date.fromisoformat(query.get("day", ""))
        except ValueError:
            day = None
        if url.path != "/hear" or name not in names() or not day or day < days()["code"]:
            return self.send_error(404)
        origin = self.headers.get("Origin", "")
        if origin and not HOME.match(origin):
            return self.send_error(403)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.end_headers()
        try:
            with ONE:
                for step, data in hear(self.server.model, **trial(name, day)):
                    self.tell(step, data)
        except (URLError, TimeoutError):
            self.tell("error", {"why": "ollama"})
        except (BrokenPipeError, ConnectionError):  # the page was closed
            return None

    def tell(self, step: str, data: dict) -> None:
        self.wfile.write(
            f"event: {step}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()
        )
        self.wfile.flush()

    def log_message(self, *_) -> None:
        pass


def serve(model: Model, port: int = PORT) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), Hearing)
    server.model = model
    return server


if __name__ == "__main__":
    print(f"Listening on http://localhost:{PORT}. Open the page with ?live")
    serve(Model(MEMORY)).serve_forever()
