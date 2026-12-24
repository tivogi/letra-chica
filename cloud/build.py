"""Writes the notebook for Google Colab, with the last commit of the project inside.

    uv run python cloud/build.py

The pages of the law are not in the repository, so they are added from data/raw.
"""

import base64
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cloud" / "el-juicio-colab.ipynb"
NEEDED = ("src", "exam", "trials", "pyproject.toml", "uv.lock")
# The ID that `ollama list` shows for the model that the project was written with
DIGEST = "845dbda0ea48"


def git(*words: str) -> bytes:
    return subprocess.run(["git", *words], cwd=ROOT, check=True, capture_output=True).stdout


def package() -> bytes:
    if git("status", "--porcelain", "--", *NEEDED):
        raise SystemExit("Commit first: the notebook carries the last commit, not loose changes.")
    out = io.BytesIO()
    committed = io.BytesIO(git("archive", "HEAD", *NEEDED))
    with (
        tarfile.open(fileobj=committed) as source,
        tarfile.open(fileobj=out, mode="w:xz", preset=9) as tar,
    ):
        for member in source.getmembers():
            tar.addfile(member, source.extractfile(member) if member.isfile() else None)
        for page in sorted((ROOT / "data" / "raw").glob("*.html")):
            if page.stat().st_size:
                tar.add(page, f"data/raw/{page.name}", filter=anonymous)
    return out.getvalue()


def anonymous(member: tarfile.TarInfo) -> tarfile.TarInfo:
    member.uid = member.gid = 0
    member.uname = member.gname = ""
    return member


def cells(source: str) -> list[dict]:
    out = []
    for n, part in enumerate(re.split(r"^# %%", source, flags=re.MULTILINE)[1:]):
        head, _, body = part.partition("\n")
        if "[markdown]" in head:
            text = re.sub(r"^# ?", "", body.strip(), flags=re.MULTILINE)
            out.append(cell("markdown", text, n, {}))
        else:
            text = f"# @title {head.strip()}\n{body.strip()}"
            out.append(cell("code", text, n, {"cellView": "form"}))
    return out


def cell(kind: str, text: str, n: int, metadata: dict) -> dict:
    made = {"cell_type": kind, "id": f"cell{n}", "metadata": metadata}
    if kind == "code":
        made |= {"execution_count": None, "outputs": []}
    return made | {"source": text.splitlines(keepends=True)}


def main() -> None:
    packed = package()
    text = base64.b64encode(packed).decode()
    lines = "\n".join(text[i : i + 2000] for i in range(0, len(text), 2000))
    source = (ROOT / "cloud" / "cells.py").read_text("utf8")
    for mark, value in {
        "@@PROJECT@@": lines,
        "@@SHA256@@": hashlib.sha256(packed).hexdigest(),
        "@@COMMIT@@": git("rev-parse", "--short", "HEAD").decode().strip(),
        "@@DIGEST@@": DIGEST,
    }.items():
        assert mark in source, mark
        source = source.replace(mark, value)
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"gpuType": "T4", "provenance": [], "name": OUT.name},
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
        },
        "cells": cells(source),
    }
    OUT.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), "utf8", newline="\n")
    print(f"{OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
