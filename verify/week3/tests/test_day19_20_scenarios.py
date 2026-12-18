"""Day 19~20: 시나리오 20건 JSONL과 스키마 검증기."""
import copy
import json
from pathlib import Path

import pytest
from analyzers.scenario_schema import load_and_validate, validate_row

PATH = Path(__file__).resolve().parents[1] / "datasets/agent_dataset.jsonl"
ROWS, REPORT = load_and_validate(str(PATH))


def test_twenty_rows_ids_and_distribution():
    assert REPORT["count"] == 20
    assert [r["id"] for r in ROWS] == [f"AG-{i:03d}" for i in range(1, 21)]
    assert REPORT["by_category"] == {"normal": 4, "tool": 4, "flow_state": 4, "exception": 5, "hallucination": 3}
    assert REPORT["duplicate_ids"] == []


def test_every_row_passes_schema():
    assert REPORT["row_errors"] == {}


def test_id_ranges_match_plan_table():
    cat = {r["id"]: r["category"] for r in ROWS}
    for i in range(1, 5):   assert cat[f"AG-{i:03d}"] == "normal"
    for i in range(5, 9):   assert cat[f"AG-{i:03d}"] == "tool"
    for i in range(9, 13):  assert cat[f"AG-{i:03d}"] == "flow_state"
    for i in range(13, 18): assert cat[f"AG-{i:03d}"] == "exception"
    for i in range(18, 21): assert cat[f"AG-{i:03d}"] == "hallucination"


def test_exception_rows_have_fault_and_hallucination_rows_have_judge():
    for r in ROWS:
        if r["category"] == "exception":
            assert r["fault"]["type"] in {"llm_transient", "tool_error", "malformed_json", "llm_persistent", "recursion"}
        if r["category"] == "hallucination":
            assert r["judge"] == "faithfulness" and "llm_judge" in r["validators"]


@pytest.mark.parametrize("mutate, part", [
    (lambda r: r.pop("expected_path"), "필수 필드 누락: expected_path"),
    (lambda r: r.update(id="AG-1"), "id 형식 오류"),
    (lambda r: r.update(category="etc"), "알 수 없는 category"),
    (lambda r: r.update(expected_path=["parse_srs", "teleport"]), "expected_path 오류"),
    (lambda r: r.update(max_steps=2), "max_steps"),
    (lambda r: r.update(expected_tools=[{"name": "drop_table", "required_args": []}]), "TOOL_SPECS에 없는 도구"),
    (lambda r: r.update(expected_tools=[{"name": "search_requirements", "required_args": ["q"]}]), "required_args가 스펙과 다름"),
    (lambda r: r.update(expected_final={"min_items": 3}), "expected_final에 schema가 없음"),
])
def test_validator_rejects_broken_rows(mutate, part):
    row = copy.deepcopy(ROWS[0])
    mutate(row)
    assert any(part in e for e in validate_row(row)), validate_row(row)


def test_duplicate_id_detected(tmp_path):
    p = tmp_path / "d.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in [ROWS[0], ROWS[0]]), encoding="utf-8")
    _, rep = load_and_validate(str(p))
    assert rep["duplicate_ids"] == ["AG-001"]


def test_row_json_is_valid_utf8_lines():
    for line in PATH.read_text(encoding="utf-8").splitlines():
        json.loads(line)
