# tests/test_agent_exceptions.py — 패턴 예시 (my_agent.* 이름은 내 시스템에 맞게 변경)
import pytest
from analyzers.trace_collector import collect_trace, node_path

class Flaky:
    """처음 fail_times번만 실패하고 이후 정상 동작하는 함수 래퍼. fail_times=None이면 항상 실패."""
    def __init__(self, fn, fail_times=1, exc=TimeoutError("simulated")):
        self.fn, self.fail_times, self.exc, self.calls = fn, fail_times, exc, 0
    def __call__(self, *a, **kw):
        self.calls += 1
        if self.fail_times is None or self.calls <= self.fail_times:
            raise self.exc
        return self.fn(*a, **kw)

MAX_RETRIES = 2     # 팀이 정한 정책에 맞춤 값

def test_llm_transient_failure_is_retried(monkeypatch, real_llm_fn, graph, inputs):
    flaky = Flaky(real_llm_fn, fail_times=1)
    monkeypatch.setattr("my_agent.llm.call_llm", flaky)
    trace = collect_trace(graph, inputs)
    assert trace["error"] is None
    assert flaky.calls >= 2                        # 재시도가 실제로 일어남

def test_llm_persistent_failure_stops_safely(monkeypatch, real_llm_fn, graph, inputs):
    flaky = Flaky(real_llm_fn, fail_times=None)
    monkeypatch.setattr("my_agent.llm.call_llm", flaky)
    trace = collect_trace(graph, inputs)
    assert flaky.calls <= MAX_RETRIES + 1          # 무한 재시도 없음
    # 정책에 따라 오류 상태로 기록되거나 예외가 한정된 유형으로 나와야 함
    assert trace["error"] is not None or any("error" in (s["update"] or {}) for s in trace["steps"])

def test_malformed_json_does_not_crash(monkeypatch, graph, inputs):
    monkeypatch.setattr("my_agent.llm.call_llm", lambda *a, **k: "{not valid json")
    trace = collect_trace(graph, inputs)
    assert "JSONDecodeError" not in (trace["error"] or "")   # 처리되지 않은 파싱 오류 금지
