"""Day 18: 학습자료 패턴(test_agent_exceptions.py, 그대로)에 없는 나머지 + 더 엄격한 검사.
my_agent는 검증용 가짜 Agent다. 정책: MAX_RETRIES=2 (LLM 호출 최대 3회)."""
import json

import pytest
from analyzers.state_validator import merge_state
from analyzers.trace_collector import collect_trace, node_path
from my_agent.agent import build_graph
from test_agent_exceptions import Flaky      # 학습자료 클래스를 그대로 재사용

MAX_RETRIES = 2


# 1) 일시 실패: 호출 정확히 2회, 작업 완료
def test_1_transient_failure_exact_two_calls(monkeypatch, real_llm_fn, graph, inputs):
    flaky = Flaky(real_llm_fn, fail_times=1)
    monkeypatch.setattr("my_agent.llm.call_llm", flaky)
    trace = collect_trace(graph, inputs)
    assert trace["error"] is None and flaky.calls == 2
    assert node_path(trace)[-1] == "save"


# 2) 지속 실패: 호출 정확히 MAX_RETRIES+1 (<= 만으로는 '재시도 제거'를 못 잡는다)
def test_2_persistent_failure_exact_call_count(monkeypatch, real_llm_fn, graph, inputs):
    flaky = Flaky(real_llm_fn, fail_times=None)
    monkeypatch.setattr("my_agent.llm.call_llm", flaky)
    trace = collect_trace(graph, inputs)
    assert flaky.calls == MAX_RETRIES + 1
    state = merge_state(trace, inputs)
    assert state["status"] == "failed" and state["error"].startswith("LLM_FAILED")
    assert "saved" not in state                                  # 실패했는데 성공 처리 금지


# 3) 깨진 JSON: 크래시 금지 + 오류 상태로 종료
def test_3_malformed_json_ends_in_error_state(monkeypatch, graph, inputs):
    monkeypatch.setattr("my_agent.llm.call_llm", lambda *a, **k: "{not valid json")
    trace = collect_trace(graph, inputs)
    assert trace["error"] is None                                # 예외가 밖으로 새지 않음
    assert merge_state(trace, inputs)["status"] == "failed"


def test_3b_naive_implementation_is_caught_by_the_same_assertion(monkeypatch, inputs):
    """검증기 자체 테스트: JSON 오류를 처리하지 않는 구현은 학습자료의 단언이 실제로 잡아낸다."""
    monkeypatch.setattr("my_agent.llm.call_llm", lambda *a, **k: "{not valid json")
    trace = collect_trace(build_graph(handle_json_errors=False), inputs)
    assert "JSONDecodeError" in (trace["error"] or "")


# 4) Tool 실패: State에 기록, 성공인 것처럼 답변 금지
def test_4_tool_failure_is_recorded_and_not_reported_as_success(monkeypatch, graph, inputs):
    def broken(query, top_k=3):
        raise ConnectionError("search backend down")
    monkeypatch.setattr("my_agent.tools.search_requirements", broken)
    trace = collect_trace(graph, inputs)
    path = node_path(trace)
    state = merge_state(trace, inputs)
    assert trace["error"] is None
    assert path == ["parse_srs", "retrieve", "fail"]             # generate/save로 넘어가지 않음
    assert state["error"].startswith("TOOL_FAILED: ConnectionError")
    assert state["status"] == "failed" and "saved" not in state and "test_cases" not in state


# 5) 최대 실행 횟수: 항상 검증 실패 -> recursion_limit에서 중단
def test_5_recursion_limit_stops_endless_loop(monkeypatch, inputs):
    monkeypatch.setattr("my_agent.llm.call_llm", lambda *a, **k: json.dumps({"test_cases": ["TC-1"]}))
    g = build_graph(max_regen=None)                              # 정책상 한도 없음 -> recursion_limit이 안전망
    trace = collect_trace(g, inputs, {"recursion_limit": 10})
    assert "GraphRecursionError" in trace["error"]
    assert len(trace["steps"]) == 10                             # 한도에서 정확히 멈춤
    assert node_path(trace)[-2:] == ["generate_tc", "validate_tc"]


def test_5b_policy_limit_ends_gracefully_before_recursion_limit(monkeypatch, inputs):
    monkeypatch.setattr("my_agent.llm.call_llm", lambda *a, **k: json.dumps({"test_cases": ["TC-1"]}))
    trace = collect_trace(build_graph(max_regen=2), inputs)      # 재생성 2회까지만 허용
    assert trace["error"] is None
    assert node_path(trace).count("generate_tc") == 3 and node_path(trace)[-1] == "fail"
    assert merge_state(trace, inputs)["error"] == "VALIDATION_FAILED"
