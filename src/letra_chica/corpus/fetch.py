"""Downloads the official pages into data/raw, one at a time and only the ones that are missing.

python -m letra_chica.corpus.fetch
"""

import time
import tomllib
import urllib.request
from importlib.resources import files
from pathlib import Path

from letra_chica.law import RAW

SITE = "https://servicios.infoleg.gob.ar/infolegInternet/anexos/"
AGENT = {"User-Agent": "letra-chica (research, a few pages once)"}
SMALLEST = 5_000  # bytes: anything shorter is a page that says there was an error


def pages() -> dict[str, str]:
    table = tomllib.loads((files("letra_chica.corpus") / "pages.toml").read_text("utf8"))
    return {name: SITE + path for name, path in table.items()}


def fetch(folder: Path = RAW) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    got = []
    for name, url in pages().items():
        to = folder / f"{name}.html"
        if to.exists() and to.stat().st_size:
            continue
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=90) as page:
            body = page.read()
        if len(body) < SMALLEST:
            raise SystemExit(f"{url} answered {len(body)} bytes: try again later")
        to.write_bytes(body)
        got.append(name)
        time.sleep(2)
    return got


if __name__ == "__main__":
    print("downloaded:", ", ".join(fetch()) or "nothing, it was all there")
