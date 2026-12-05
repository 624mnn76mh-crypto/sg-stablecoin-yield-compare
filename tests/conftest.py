from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURE_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def defillama_payload() -> dict:
    return json.loads((FIXTURE_DIR / "pools.json").read_text(encoding="utf-8"))


@pytest.fixture
def defillama_pools(defillama_payload: dict) -> list[dict]:
    return defillama_payload["data"]
