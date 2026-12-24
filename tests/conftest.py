from pathlib import Path

import pytest

from juicio.corpus.history import build

RAW = Path(__file__).parents[1] / "data" / "raw"


@pytest.fixture(scope="session")
def law():
    if not (RAW / "ccc_vigente.html").exists():
        pytest.skip("needs the official pages: python -m juicio.corpus.fetch")
    history, _ = build(RAW)
    return history
