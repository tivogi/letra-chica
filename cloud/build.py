"""Writes the notebooks for Google Colab, with one commit of the project inside.

    uv run python cloud/build.py            the exam, with the last commit
    uv run python cloud/build.py reader     only the reading, by a bigger model, with the code of
                                            the commit that sat the exam

The pages of the law are not in the repository, so they are added from data/raw.
"""

import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAT = "exam-sat-here"  # the tag of the version whose numbers are published
NEEDED = ("src", "exam", "trials", "pyproject.toml", "uv.lock")
# The ID that `ollama list` shows for the model that the project was written with
DIGEST = "845dbda0ea48"


def git(*words: str) -> bytes:
    return subprocess.run(["git", *words], cwd=ROOT, check=True, capture_output=True).stdout


def package(version: str) -> bytes:
    if version == "HEAD" and git("status", "--porcelain", "--", *NEEDED):
        raise SystemExit("Commit first: the notebook carries the last commit, not loose changes.")
    out = io.BytesIO()
    committed = io.BytesIO(git("archive", version, *NEEDED))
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
    only_reads = sys.argv[1:] == ["reader"]
    version, cells_from = (SAT, "cells_reader.py") if only_reads else ("HEAD", "cells.py")
    out = ROOT / "cloud" / ("letra-chica-lector.ipynb" if only_reads else "letra-chica-colab.ipynb")
    packed = package(version)
    text = base64.b64encode(packed).decode()
    lines = "\n".join(text[i : i + 2000] for i in range(0, len(text), 2000))
    source = (ROOT / "cloud" / cells_from).read_text("utf8")
    marks = {
        "@@PROJECT@@": lines,
        "@@SHA256@@": hashlib.sha256(packed).hexdigest(),
        "@@COMMIT@@": git("rev-parse", "--short", f"{version}^{{commit}}").decode().strip(),
    } | ({} if only_reads else {"@@DIGEST@@": DIGEST})
    for mark, value in marks.items():
        if mark not in source:
            raise ValueError(f"{cells_from} has no place for {mark}")
        source = source.replace(mark, value)
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"gpuType": "T4", "provenance": [], "name": out.name},
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
        },
        "cells": cells(source),
    }
    out.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), "utf8", newline="\n")
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
