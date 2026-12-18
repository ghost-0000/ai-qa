"""Day 16: tool_validator (학습자료 코드 그대로). 6건 parametrize는 test_tool_validator.py(학습자료 그대로)에 있다.
여기서는 '잘못된 Tool 호출 테스트 4종(이름·필수 인자·타입·중복 호출)'과 실제(Toy) Trace 적용을 추가한다."""
import pytest
from analyzers.tool_validator import TOOL_SPECS, extract_tool_calls, validate_call
from analyzers.tool_validator import validate_tools as validate_base
from analyzers.tool_validator_ext import find_duplicates, validate_tools
from analyzers.trace_collector import collect_trace


def trace_with(*calls):
    return {"steps": [{"node": "agent", "update": {"messages": [{"tool_calls": list(calls)}]}}]}


GOOD = {"name": "search_requirements", "args": {"query": "로그인"}}
EXPECTED = ["search_requirements"]


def test_1_wrong_tool_name():
    errs = validate_tools(trace_with(GOOD, {"name": "delete_everything", "args": {}}), EXPECTED)
    assert errs == ["알 수 없는 도구: delete_everything"]


def test_2_missing_required_arg():
    errs = validate_tools(trace_with({"name": "search_requirements", "args": {}}), EXPECTED)
    assert errs == ["search_requirements: 필수 인자 누락 'query'"]


def test_3_wrong_type():
    errs = validate_tools(trace_with({"name": "search_requirements", "args": {"query": 123}}), EXPECTED)
    assert errs == ["search_requirements: 'query' 타입 오류 (int)"]


def test_4_duplicate_call_original_validator_misses_it():
    """학습자료 validate_tools는 총 횟수(max_calls)만 센다 -> 같은 호출 2번은 통과해 버린다(한계)."""
    t = trace_with(GOOD, GOOD)
    assert validate_base(t, EXPECTED) == []                                   # 못 잡음
    assert validate_base(t, EXPECTED, max_calls=1) != []                      # 횟수 한도를 1로 낮춰야만 잡힘(오탐 위험)


def test_4_duplicate_call_detected_by_extension():
    t = trace_with(GOOD, GOOD)
    assert validate_tools(t, EXPECTED) == []                                  # 옵션 끄면 기존과 동일
    errs = validate_tools(t, EXPECTED, forbid_duplicates=True)
    assert errs == ['중복 호출: search_requirements({"query": "로그인"}) 2회']


def test_duplicate_requires_same_args_and_ignores_key_order():
    different = trace_with(GOOD, {"name": "search_requirements", "args": {"query": "회원가입"}})
    assert validate_tools(different, EXPECTED, forbid_duplicates=True) == []   # 인자가 다르면 중복 아님
    a = {"name": "search_requirements", "args": {"query": "x", "top_k": 3}}
    b = {"name": "search_requirements", "args": {"top_k": 3, "query": "x"}}
    assert len(find_duplicates([{**a, "node": "n"}, {**b, "node": "n"}])) == 1  # 키 순서 달라도 중복


def test_extract_supports_object_style_messages():
    class Msg:                                    # LangChain AIMessage 흉내
        tool_calls = [{"name": "search_requirements", "args": {"query": "q"}}]
    t = {"steps": [{"node": "agent", "update": {"messages": Msg()}}]}
    assert [c["name"] for c in extract_tool_calls(t)] == ["search_requirements"]


def test_max_calls_limit():
    t = trace_with(*[{"name": "search_requirements", "args": {"query": str(i)}} for i in range(4)])
    assert any("도구 호출 횟수 초과: 4 > 3" in e for e in validate_base(t, EXPECTED, max_calls=3))


def test_tool_specs_declare_both_tools():
    assert set(TOOL_SPECS) == {"search_requirements", "save_test_cases"}
    assert validate_call({"name": "save_test_cases", "args": {"cases": ["a"]}}) == []
    assert validate_call({"name": "save_test_cases", "args": {"cases": "a"}}) == ["save_test_cases: 'cases' 타입 오류 (str)"]


def test_apply_to_real_toy_trace(graph, inputs):
    trace = collect_trace(graph, inputs)
    assert validate_tools(trace, ["search_requirements", "save_test_cases"], forbid_duplicates=True) == []
