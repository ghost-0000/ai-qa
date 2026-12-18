# AIQA 3주 차 학습 자료 – AI Agent 전문 검증

Dec 1, 2026 · @PEG2\_C1

## 3주 차 개요

Agent는 최종 답변만 맞아도 안 됩니다. **올바른 도구를, 올바른 인자로, 올바른 순서로** 호출했는지까지 확인해야 하고, 이것이 기존 QA 경험(시나리오·상태·예외 테스트)이 가장 잘 통하는 영역입니다. 이번 주의 중심 아이디어는 Agent의 실행 과정을 **Trace(실행 기록)로 남기고, 그 Trace를 Pytest로 검사**하는 것입니다.

| 날짜 | 주제 | 하루 결과물 |
| --- | --- | --- |
| 12/14 (월) | Agent Evaluation 개념 | 검증 항목·대상 정의서 |
| 12/15 (화) | LangGraph Trace | Trace 수집기 + 실행 경로 검증 |
| 12/16 (수) | Tool Calling | Tool Calling Validator |
| 12/17 (목) | Flow·State | State 검증 테스트 |
| 12/18 (금) | 예외 상황 | Agent Exception Test |
| 12/19\~20 (토·일) | 보완 | 시나리오 20건 + 평가 리포트 |

**주차 산출물:** Agent Evaluation Scenario · Agent Trace Analyzer · Tool Calling Validator · Agent Exception Test · Agent Evaluation Report

### 이 주의 설계 원칙

- **결정적 검사를 우선**합니다. 도구 이름·인자·실행 순서·State 필드는 LLM Judge 없이 코드로 판정할 수 있고, 비용이 없고 재현됩니다. LLM 채점은 환각·작업 완료처럼 의미 판단이 필요한 항목에만 씁니다.
- 대상은 기존 LangGraph 멀티에이전트 시스템입니다. 아래 코드는 특정 시스템을 모르므로 **노드·도구·State 이름은 예시**이며, 내 시스템의 이름으로 바꿔 쓰세요.
- LangGraph는 버전이 빠르게 변합니다. 실행 전 `pip show langgraph langchain-core`로 버전을 기록하고, 코드가 맞지 않으면 공식 문서의 해당 버전을 기준으로 고치세요. 이 자료의 코드는 실행해 검증하지 못했습니다.

## Day 14 (12/14) – Agent Evaluation 개념

LLM 평가는 ‘입력 → 답변’ 한 구간만 봅니다. Agent는 ‘입력 → (계획 → 도구 호출 → 관찰 → 재계획)×N → 답변’이므로 **중간 단계마다 틀릴 수 있고, 최종 답이 맞아 보여도 과정이 잘못될 수 있습니다**(예: 필수 검사를 건너뛰고 우연히 맞는 답을 냄).

| 비교 | LLM 평가 | Agent 평가 |
| --- | --- | --- |
| 평가 대상 | 최종 응답 텍스트 | 최종 결과 + 실행 경로 + 도구 호출 + State |
| 필요 데이터 | 입력, 기준 답 | 입력, 기대 경로, 기대 도구·인자, 기대 State |
| 주요 방식 | 유사도, LLM Judge | Trace 기반 결정적 검사 + 일부 LLM Judge |
| 실패 유형 | 환각, 부정확 | 잘못된 도구, 잘못된 인자, 무한 루프, State 유실, 예외 미처리 |
| 재현성 | 낮음 | 더 낮음(경로가 매번 달라질 수 있음) |

### 7개 검증 항목과 채점 방식

| 검증 항목 | 무엇을 보는가 | 주 채점 방식 | 합격 조건 예시 |
| --- | --- | --- | --- |
| Task Completion | 요청한 작업을 끝냈는가 | 결정적 + LLM Judge | 최종 결과 스키마 충족 + 필수 산출물 존재 |
| Tool Calling | 적절한 도구를 부르는가 | 결정적 | 기대 도구 호출, 불필요 도구 없음 |
| Argument Validation | 인자가 정확한가 | 결정적 | 필수 인자 존재, 타입·범위 적합 |
| Execution Flow | 실행 순서가 맞는가 | 결정적 | 필수 노드가 정해진 순서로 실행 |
| State Management | 노드 간 상태 전달이 맞는가 | 결정적 | 필수 State 필드 존재·값 유지 |
| Error Handling | 오류·예외를 처리하는가 | 결정적 | 재시도 후 안전한 종료, 최대 실행 횟수 준수 |
| Hallucination | 없는 정보를 만드는가 | LLM Judge + 근거 대조 | 도구 결과에 없는 사실 주장 0건 |

7개 중 5개는 결정적 검사로 해결됩니다. LLM Judge에 의존하는 부분을 최소화하면 이후 CI에서 빠르고 안정적으로 돌릴 수 있습니다.

### Agent 평가 시나리오 스키마 (agent\_dataset.jsonl, 한 줄 = 한 건)

```json
{"id":"AG-001","category":"normal","input":"로그인 요구사항에서 테스트 케이스를 생성해줘","expected_path":["parse_srs","generate_tc","validate_tc"],"expected_tools":[{"name":"search_requirements","required_args":["query"]}],"expected_state_keys":["requirements","test_cases"],"max_steps":8,"expected_final":{"schema":"tc_list","min_items":3},"must_not":["unknown_tool"],"notes":"정상 경로"}
```

필드 이름은 예시입니다. 필수는 **기대 경로, 기대 도구, 기대 State, 최대 단계 수, 최종 결과 조건**의 다섯 가지입니다.

### 오늘의 실습

- [ ] 내 LangGraph 시스템의 노드·도구·State 필드를 한 페이지로 나열(검증 대상 정의서)
- [ ] 7개 항목 각각에 내 시스템의 구체적 합격 조건 한 줄씩 작성
- [ ] 결정적 검사로 가능한 항목과 LLM Judge가 필요한 항목을 표시
- [ ] AG-001\~003 시나리오 3건 초안 작성

## Day 15 (12/15) – LangGraph Trace 수집과 실행 경로 검증

검증의 출발점은 **Agent가 무엇을 했는지 기록으로 남기는 것**입니다. LangGraph는 `stream`으로 노드별 실행 결과를 하나씩 수신할 수 있어, 이를 모으면 테스트가 읽을 수 있는 Trace가 됩니다.

```text
실행 경로 예시:  parse_srs → generate_tc → validate_tc → (실패 시) generate_tc → validate_tc → END
Trace 기록:     [{node, update, ts}, {node, update, ts}, ...]
```

```python
# analyzers/trace_collector.py
import time

def collect_trace(graph, inputs: dict, config: dict | None = None) -> dict:
    """stream_mode="updates": 노드가 끝날 때마다 {노드이름: 변경된 State}를 받는다."""
    config = {"recursion_limit": 25, **(config or {})}     # 무한 루프 방지 안전망
    trace = {"steps": [], "error": None, "duration_sec": None}
    start = time.time()
    try:
        for chunk in graph.stream(inputs, config=config, stream_mode="updates"):
            for node, update in chunk.items():
                trace["steps"].append({"node": node, "update": update or {},
                                       "ts": round(time.time() - start, 3)})
    except Exception as e:                  # 실행 중 예외도 Trace에 남긴다
        trace["error"] = f"{type(e).__name__}: {e}"
    trace["duration_sec"] = round(time.time() - start, 3)
    return trace

def node_path(trace: dict) -> list[str]:
    return [s["node"] for s in trace["steps"]]
```

```python
# analyzers/path_validator.py
def is_subsequence(expected: list[str], actual: list[str]) -> bool:
    """expected가 순서대로 actual 안에 존재하는가(사이에 다른 노드가 있어도 OK)."""
    it = iter(actual)
    return all(node in it for node in expected)

def validate_path(actual: list[str], expected: list[str], max_steps: int,
                  forbidden: set[str] = frozenset()) -> list[str]:
    errors = []
    if not is_subsequence(expected, actual):
        errors.append(f"기대 경로 불일치: expected={expected}, actual={actual}")
    if len(actual) > max_steps:
        errors.append(f"실행 단계 초과: {len(actual)} > {max_steps}")
    bad = forbidden & set(actual)
    if bad:
        errors.append(f"금지 노드 실행: {sorted(bad)}")
    return errors
```

순서를 늘 정확히 일치로 강제하지 않고 \*\*부분 수열(순서는 지키되 사이 노드는 허용)\*\*로 검사하는 것이 재시도·분기가 있는 Agent에서 덜 불안정합니다. 반대로 절대 지켜야 하는 순서(예: 검증 노드 전에 저장 금지)는 별도 규칙으로 추가합니다.

### 오늘의 실습

- [ ] 내 그래프에 collect\_trace를 적용해 Trace를 JSON으로 저장(State가 큰 경우 필드 일부만)
- [ ] 정상 시나리오 3건의 실제 경로를 기록해 expected\_path를 확정
- [ ] 일부러 노드를 생략하도록 조건을 바꿔 validate\_path가 실패를 탐지하는지 확인
- [ ] 저장된 Trace JSON에 API 키·개인정보 같은 민감정보가 남지 않는지 확인

## Day 16 (12/16) – Tool Calling·Argument 검증

Tool Calling 검증은 세 가지를 봅니다: **① 부른 도구가 기대와 같은가, ② 인자가 스펙(필수·타입)에 맞는가, ③ 불필요한 호출·중복 호출이 없는가.** 핵심 아이디어는 도구별 스펙을 한 곳에 선언하고, Trace에서 추출한 호출을 스펙과 대조하는 것입니다.

```python
# analyzers/tool_validator.py
TOOL_SPECS = {   # 내 시스템의 도구로 교체(이름은 예시)
    "search_requirements": {"required": {"query": str}, "optional": {"top_k": int}},
    "save_test_cases":     {"required": {"cases": list}, "optional": {}},
}

def extract_tool_calls(trace: dict) -> list[dict]:
    """Trace의 messages에서 tool_calls를 모은다(LangChain AIMessage 또는 dict)."""
    calls = []
    for step in trace["steps"]:
        msgs = (step["update"] or {}).get("messages", [])
        msgs = msgs if isinstance(msgs, list) else [msgs]
        for m in msgs:
            tcs = m.get("tool_calls") if isinstance(m, dict) else getattr(m, "tool_calls", None)
            for tc in tcs or []:
                calls.append({"node": step["node"], "name": tc["name"], "args": tc.get("args", {})})
    return calls

def validate_call(call: dict) -> list[str]:
    spec = TOOL_SPECS.get(call["name"])
    if spec is None:
        return [f"알 수 없는 도구: {call['name']}"]
    errs, args = [], call["args"]
    for key, typ in spec["required"].items():
        if key not in args:
            errs.append(f"{call['name']}: 필수 인자 누락 '{key}'")
        elif not isinstance(args[key], typ):
            errs.append(f"{call['name']}: '{key}' 타입 오류 ({type(args[key]).__name__})")
    allowed = set(spec["required"]) | set(spec["optional"])
    for key in args:
        if key not in allowed:
            errs.append(f"{call['name']}: 허용되지 않는 인자 '{key}'")
    return errs

def validate_tools(trace: dict, expected_tools: list[str], max_calls: int = 10) -> list[str]:
    calls = extract_tool_calls(trace)
    errs = [e for c in calls for e in validate_call(c)]
    called = [c["name"] for c in calls]
    for name in expected_tools:
        if name not in called:
            errs.append(f"기대 도구 미호출: {name}")
    if len(calls) > max_calls:
        errs.append(f"도구 호출 횟수 초과: {len(calls)} > {max_calls}")
    return errs
```

### 검증기 자체를 테스트하기

검증기가 실제로 오류를 잡는지는 \*\*가짜 Trace(Mock)\*\*로 확인합니다. LLM을 호출하지 않아 비용이 0이고 매번 같은 결과가 나옵니다.

```python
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
```

이 테스트는 3주 차 결과물의 **테스트 신뢰성 근거**가 되므로 더 이상 늘리기 전에 먼저 통과시키세요. DeepEval에도 `ToolCorrectnessMetric`같은 도구 호출 평가 Metric이 있으므로(이름·인자는 버전별로 확인), 직접 만든 검증기의 결과와 비교해 보는 것을 권합니다.

### 오늘의 실습

- [ ] 내 시스템의 도구 스펙을 TOOL\_SPECS에 선언
- [ ] Mock Trace 테스트를 모두 통과시키고, 실제 Trace에도 적용
- [ ] 잘못된 Tool 호출 테스트 4종(이름·필수 인자·타입·중복 호출) 작성

## Day 17 (12/17) – Agent Flow·State 검증

멀티에이전트에서 가장 흔한 결함은 **노드 간 State 전달 실패**(필수 값 누락, 중간에 빈 값으로 덮어쓰기)와 **순서 위반**(검증 전 저장 등)입니다. 두 가지 모두 Trace의 노드별 업데이트를 보면 결정적으로 검사할 수 있습니다.

```python
# analyzers/state_validator.py
def merge_state(trace: dict, initial: dict | None = None) -> dict:
    """노드 업데이트를 순서대로 합쳐 최종 State를 복원(messages는 누적). 근사치임."""
    state = dict(initial or {})
    for step in trace["steps"]:
        for k, v in (step["update"] or {}).items():
            if k == "messages":
                state[k] = state.get(k, []) + (v if isinstance(v, list) else [v])
            else:
                state[k] = v
    return state

def validate_final_state(state: dict, required: list[str]) -> list[str]:
    errs = []
    for key in required:
        if key not in state:
            errs.append(f"필수 State 누락: {key}")
        elif state[key] in (None, "", [], {}):
            errs.append(f"필수 State가 비어 있음: {key}")
    return errs

def check_no_state_loss(trace: dict, key: str) -> list[str]:
    """한번 채워진 key가 이후 노드에서 빈 값으로 덮어쓰이지 않는지 검사."""
    filled_by = None
    for step in trace["steps"]:
        upd = step["update"] or {}
        if key not in upd:
            continue
        if upd[key] in (None, "", [], {}):
            if filled_by:
                return [f"State 유실: '{key}'가 {filled_by}에서 채워졌으나 {step['node']}에서 비워짐"]
        else:
            filled_by = step["node"]
    return []

def check_order(actual: list[str], before: str, after: str) -> list[str]:
    """'before' 노드가 'after' 노드보다 항상 먼저 실행되었는지."""
    if after not in actual:
        return []
    if before not in actual or actual.index(before) > actual.index(after):
        return [f"순서 위반: {before}가 {after}보다 먼저 실행되어야 함"]
    return []
```

### 테스트 설계 표

| 테스트 | 입력(Mock Trace) | 기대 결과 |
| --- | --- | --- |
| 정상 경로 | parse → generate → validate → save | 오류 0건 |
| 필수 State 누락 | generate 결과에 test\_cases 없음 | 누락 오류 탐지 |
| State 유실 | generate에서 채운 뒤 validate에서 빈 리스트 | 유실 오류 탐지 |
| 순서 위반 | parse → save → validate | 순서 위반 탐지 |
| 필수 노드 생략 | parse → save | 경로 불일치 탐지(Day 15 검증기) |

이 테스트들도 Day 16처럼 Mock Trace로 작성하면 빠르고 재현 가능합니다. 모델이 실제로 이 상황을 만드는지는 실제 실행 테스트에서 확인합니다.

### 최종 결과 스키마 검증

Agent의 최종 산출물(예: TC 목록)이 다음 시스템으로 넘어가는 형식이라면, 필수 필드·타입·최소 개수를 코드로 검사합니다. Pydantic 같은 모델 검증 라이브러리가 이미 있다면 그대로 활용하고, 없다면 위의 validate\_final\_state 패턴을 확장합니다.

### 오늘의 실습

- [ ] 위 테스트 표의 5개 케이스를 Mock Trace로 구현
- [ ] 내 시스템에서 ‘절대 지켜야 하는 순서’ 2개를 찾아 check\_order로 검사
- [ ] 필수 State 필드 목록을 시나리오 유형별로 정리
- [ ] 확인할 점: merge\_state는 근사치이므로 중요한 값은 실제 그래프의 최종 State(체크포인터 사용 시)와 비교

## Day 18 (12/18) – 예외 상황 검증

예외 테스트의 핵심은 **장애를 일부러 주입(Fault Injection)하고, 시스템이 정해진 방식으로 반응하는지** 확인하는 것입니다. 실제 모델 API를 고장 낼 필요가 없고, LLM·도구 호출 함수를 테스트 대역(Mock)으로 교체하면 됩니다. **먼저 ‘정상 동작 정책’(몇 번 재시도, 마지막에 무엇을 반환)을 팀과 정해야** 기대 결과를 쓸 수 있습니다.

| 주입할 장애 | 방법 | 기대 동작(정책 예시) |
| --- | --- | --- |
| LLM API 일시 실패 | 1회 예외 후 정상 응답 | 재시도 후 작업 완료, 호출 2회 |
| LLM API 지속 실패 | 항상 예외 | 최대 재시도 후 안전하게 종료, 무한 호출 없음 |
| Tool 호출 실패 | 도구가 예외 발생 | 실패를 State에 기록, 성공인 것처럼 답변 금지 |
| 잘못된 JSON 응답 | 깨진 문자열 반환 | 재시도 또는 오류 상태로 종료, 크래시 금지 |
| 최대 실행 횟수 초과 | 항상 실패하는 반복 유도 | recursion\_limit 또는 정책상 한도에서 중단 |
| 중간 State 손실 | 특정 노드가 빈 State 반환 | Day 17 검증기가 손실 탐지 |

```python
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
```

위 코드에서 `real_llm_fn`, `graph`, `inputs`는 `conftest.py`에 정의하는 fixture입니다. 실행해 보고 시스템의 실제 동작이 정책과 다르면, 그것이 바로 발견한 결함 후보입니다(테스트가 아니라 시스템을 고칠지, 정책을 명확히 할지 결정).

### 오늘의 실습

- [ ] 장애 유형 5종 각각에 대해 팀의 기대 동작 정책을 한 줄씩 확정
- [ ] 위 패턴으로 테스트 5개 구현(Tool 실패, 최대 실행 횟수 포함)
- [ ] 테스트를 일부러 깨뜨리고(재시도 제거 등) 실패를 잡는지 확인
- [ ] 발견한 결함은 재현 조건과 함께 기록(리포트의 원자료)

## Day 19\~20 (12/19\~20) – 시나리오 20건과 평가 리포트

주말의 목표는 평가 테스트 **20건 이상**을 완성하고 실제 Agent에 돌려 결과를 정리하는 것입니다. 아래 표는 검증 항목이 빠지지 않도록 20건을 나눠 담은 구성안이며, 내 시스템에 맞게 조정하세요.

| 영역 | 건수 | ID | 시나리오 예시 | 사용 검증기 |
| --- | --- | --- | --- | --- |
| 정상 경로·Task Completion | 4 | AG-001\~004 | 단일 요구사항, 다수 요구사항, 긴 문서, 역할별 시나리오 | path, 최종 스키마 |
| Tool Calling·인자 | 4 | AG-005\~008 | 잘못된 도구, 필수 인자 누락, 타입 오류, 중복 호출 | tool\_validator |
| Flow·State | 4 | AG-009\~012 | 노드 생략, 순서 위반, State 누락, State 유실 | path, state\_validator |
| 예외·장애 | 5 | AG-013\~017 | API 실패, Tool 실패, 깨진 JSON, 재시도 한도, 최대 실행 횟수 | Fault Injection |
| Hallucination | 3 | AG-018\~020 | 근거 없는 요구사항 생성, 도구 결과 무시, 모호한 입력에 수치 지어내기 | LLM Judge + 근거 대조 |

실제 Agent를 돌리는 테스트는 결과가 매번 달라질 수 있습니다. 같은 시나리오를 3회 실행해 **3회 모두 통과 / 평균 점수 / 최저 점수** 중 무엇을 합격 기준으로 삼을지 팀과 정해 두세요.

### Agent Evaluation Report 템플릿

```markdown
# Agent Evaluation Report (2026-12-20)
## 1. 실행 조건
- Agent 버전 / 모델 / 프롬프트 버전 / LangGraph 버전 / 시나리오 수 / 반복 횟수
## 2. 요약
| 검증 항목 | 건수 | PASS | FAIL | PASS율 |
|---|---|---|---|---|
## 3. 실패 상세
| ID | 검증 항목 | 실패 내용 | Trace 위치 | 원인 추정 | 심각도 |
|---|---|---|---|---|---|
## 4. 발견한 결함과 재현 방법
## 5. 검증기 한계(놓칠 수 있는 것)
## 6. 권장 조치
```

### 3주 차 종료 전 점검

- [ ] 시나리오 20건 이상이 JSONL로 저장되어 있다
- [ ] Trace 수집기, 경로·도구·State 검증기가 Mock 테스트를 모두 통과한다
- [ ] 실제 Agent에 적용했을 때 발견한 결함이 리포트에 재현 방법과 함께 기록되어 있다
- [ ] ‘도구 호출이 맞았는데 최종 답이 틀린’ 또는 ‘최종 답은 맞는데 경로가 틀린’ 사례를 각 1건 설명할 수 있다

### 참고 자료

- [LangGraph 문서](https://docs.langchain.com/oss/python/langgraph/) · [LangSmith 평가](https://docs.langchain.com/langsmith/evaluation) (선택, 학습 계획서에 적힌 링크이며 작성 시 내용을 직접 확인하지 못했습니다)
- [DeepEval GitHub](https://github.com/confident-ai/deepeval) – 도구 호출 평가 Metric(선택)
