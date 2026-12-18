"""Day 15: collect_trace / node_path / validate_path (학습자료 코드 그대로) + ToyGraph."""
import json

import pytest
from analyzers.path_validator import is_subsequence, validate_path
from analyzers.trace_collector import collect_trace, node_path
from analyzers.trace_sanitizer import dumps_safe, sanitize_trace, scan_sensitive
from my_agent import llm
from my_agent.agent import build_graph
from my_agent.toy_graph import ToyGraph

EXPECTED = ["parse_srs", "generate_tc", "validate_tc", "save"]


def test_collect_trace_structure_and_path(graph, inputs):
    trace = collect_trace(graph, inputs)
    assert trace["error"] is None and isinstance(trace["duration_sec"], float)
    assert node_path(trace) == ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"]
    assert set(trace["steps"][0]) == {"node", "update", "ts"}


def test_recursion_limit_default_is_25_and_overridable(graph, inputs):
    collect_trace(graph, inputs)
    assert graph.last_config == {"recursion_limit": 25}
    collect_trace(graph, inputs, {"recursion_limit": 7})
    assert graph.last_config == {"recursion_limit": 7}


def test_three_normal_scenarios_record_actual_paths(monkeypatch):
    """정상 시나리오 3건의 실제 경로를 기록해 expected_path를 확정한다."""
    paths = {}
    paths["S1 단일"] = node_path(collect_trace(build_graph(), {"input": "로그인"}))
    paths["S3 다수"] = node_path(collect_trace(build_graph(), {"input": "로그인, 회원가입"}))
    seq = iter([json.dumps({"test_cases": ["TC-1"]}),                       # 1회차: 1건뿐 -> 검증 실패
                json.dumps({"test_cases": ["TC-1", "TC-2", "TC-3"]})])      # 2회차: 3건 -> 통과
    monkeypatch.setattr(llm, "call_llm", lambda p: next(seq))
    paths["S2 재생성"] = node_path(collect_trace(build_graph(), {"input": "회원가입"}))
    assert paths["S1 단일"] == paths["S3 다수"] == ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"]
    assert paths["S2 재생성"] == ["parse_srs", "retrieve", "generate_tc", "validate_tc",
                                  "generate_tc", "validate_tc", "save"]
    for p in paths.values():                      # 확정한 expected_path(부분 수열)로 3건 모두 통과
        assert validate_path(p, EXPECTED, max_steps=8) == []


def test_omitted_node_is_detected():
    trace = collect_trace(build_graph(skip_validate=True), {"input": "로그인"})
    path = node_path(trace)
    assert "validate_tc" not in path
    errs = validate_path(path, EXPECTED, max_steps=8)
    assert len(errs) == 1 and "기대 경로 불일치" in errs[0]


@pytest.mark.parametrize("actual, expected, ok", [
    (["a", "x", "b"], ["a", "b"], True),          # 사이 노드 허용
    (["b", "a"], ["a", "b"], False),              # 순서 반대
    ([], [], True),
    (["a"], ["a", "b"], False),
])
def test_is_subsequence(actual, expected, ok):
    assert is_subsequence(expected, actual) is ok


def test_validate_path_steps_and_forbidden():
    errs = validate_path(["a", "b", "c", "d"], ["a", "d"], max_steps=3, forbidden={"c", "z"})
    assert any("실행 단계 초과: 4 > 3" in e for e in errs)
    assert any("금지 노드 실행: ['c']" in e for e in errs)


def test_exception_during_stream_is_recorded_not_raised():
    def boom(state):
        raise RuntimeError("노드 폭발")
    g = ToyGraph({"a": boom}, lambda s, n: None, "a")
    trace = collect_trace(g, {})
    assert trace["error"] == "RuntimeError: 노드 폭발" and trace["steps"] == []


def test_sensitive_data_scan_and_redaction():
    secret_in = {"input": "내 키는 sk-ABCDEFGHIJKLMNOPQRSTUV 이고 메일은 kim@example.com 입니다"}
    trace = collect_trace(build_graph(), secret_in)
    raw = json.dumps(trace, ensure_ascii=False)
    assert scan_sensitive(raw) == ["api_key", "email"]            # 원본 Trace에는 남아 있다(상태 requirements에 복사됨)
    safe = dumps_safe(trace)
    assert scan_sensitive(safe) == []                            # 마스킹 후에는 없다
    assert "[REDACTED:api_key]" in safe and "[REDACTED:email]" in safe


def test_large_state_is_truncated():
    big = {"steps": [{"node": "n", "update": {"doc": "가" * 1000}, "ts": 0.0}]}
    out = sanitize_trace(big, max_chars=50)
    assert out["steps"][0]["update"]["doc"].startswith("가" * 50) and "생략" in out["steps"][0]["update"]["doc"]
