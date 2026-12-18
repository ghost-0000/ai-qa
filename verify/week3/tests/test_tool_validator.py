# tests/test_tool_validator.py
import pytest
from analyzers.tool_validator import validate_tools

def trace_with(*calls):
    return {"steps": [{"node": "agent", "update": {"messages": [{"tool_calls": list(calls)}]}}]}

GOOD = {"name": "search_requirements", "args": {"query": "로그인"}}

@pytest.mark.parametrize("calls, expect_error_part", [
    ([GOOD], None),
    ([{"name": "search_requirements", "args": {}}], "필수 인자 누락"),
    ([{"name": "search_requirements", "args": {"query": 123}}], "타입 오류"),
    ([{"name": "delete_everything", "args": {}}], "알 수 없는 도구"),
    ([{"name": "search_requirements", "args": {"query": "a", "x": 1}}], "허용되지 않는 인자"),
    ([], "기대 도구 미호출"),
])
def test_validator_detects(calls, expect_error_part):
    errs = validate_tools(trace_with(*calls), expected_tools=["search_requirements"])
    if expect_error_part is None:
        assert errs == []
    else:
        assert any(expect_error_part in e for e in errs), errs
