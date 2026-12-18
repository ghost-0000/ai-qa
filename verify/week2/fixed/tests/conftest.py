# tests/conftest.py
import json, datetime, pytest
from pathlib import Path

RESULTS: list[dict] = []

@pytest.fixture(scope="session")
def results_sink():
    return RESULTS

def pytest_sessionfinish(session, exitstatus):
    out = Path("results") / f"llm_eval_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2), encoding="utf-8")
