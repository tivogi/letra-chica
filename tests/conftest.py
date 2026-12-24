from pathlib import Path

import pytest

from juicio.corpus.history import build

RAW = Path(__file__).parents[1] / "data" / "raw"


@pytest.fixture(scope="session")
def law():
    if not (RAW / "ccc_vigente.html").exists():
        pytest.skip("run `juicio fetch` first: the law is downloaded, not committed")
    history, _ = build(RAW)
    return history
