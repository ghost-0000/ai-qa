# AIQA 3주차 오늘의 실습 정답지

Dec 2, 2026 · 대상 자료: `data/AIQA 3주 차 학습 자료 – AI Agent 전문 검증.md`

이 정답지의 코드와 숫자는 `verify/week3/`에서 `pytest -q`로 실행해 확인했습니다(**67개 통과**). 실제 LangGraph·LLM은 이 환경에서 쓰지 않았습니다. 학습자료의 검증기 4개(`trace_collector`, `path_validator`, `tool_validator`, `state_validator`)와 `test_tool_validator.py`, `test_agent_exceptions.py`는 **그대로 옮겨** 실행했고, 검증 대상 Agent는 **가짜 그래프(`ToyGraph`)와 가짜 Agent(`my_agent`)** 로 대신했습니다. 노드·도구·State 이름은 학습자료와 마찬가지로 예시입니다.

## 채점 방법과 확정 정답 범위

| 유형 | 의미 | 해당 항목 |
| --- | --- | --- |
| **확정 정답** | 코드를 실행해 확인한 값 | Day 15: 경로 검증·노드 생략 탐지 · Day 16: 잘못된 호출 4종의 오류 메시지, 중복 호출 확장 · Day 17: 5개 Mock Trace 케이스 · Day 18: 장애 5종 테스트와 “일부러 깨뜨리기” 결과 · Day 19~20: 시나리오 20건 구성과 스키마 검증 |
| **모범 답안 + 체크포인트** | 열린 과제(정의서, 정책, 설계 메모) | Day 14: 검증 대상 정의서, 합격 조건, AG-001~003 · Day 15: 민감정보 점검 · Day 17: 순서 규칙·State 목록 · Day 18: 장애별 정책 · Day 19~20: 합격 기준, 리포트 |
| **본인 환경 값** | 실제 시스템·LangGraph·LLM 의존 값 | 실제 그래프의 경로·Trace, 실제 Tool 스펙, 실제 Agent 실행 결과(결함·PASS율), DeepEval `ToolCorrectnessMetric` 비교, LangGraph 버전 |

검증 환경: Python 3.13.2, pytest 9.2.0. 학습자료의 비교 연산자(`>`, `<=`, `>=`)는 모두 원문대로 보존되어 있었고, **Flaky의 `self.calls <= self.fail_times`도 `<=` 그대로**입니다.

### 학습자료 코드에서 발견한 한계 (Day별 본문에 상세)

| # | 한계 | 확인 방법 | 처리 |
| --- | --- | --- | --- |
| 1 | `validate_tools`는 호출 **총 횟수**만 세므로 **같은 호출의 중복을 못 잡음** | 같은 호출 2번을 넣어 오류 0건 확인 | `forbid_duplicates` 확장판 추가(Day 16 실습 3의 정답) |
| 2 | 학습자료 `test_llm_persistent_failure_stops_safely`는 `calls <= MAX_RETRIES + 1`의 **상한만** 검사 → 재시도를 없애도(`MAX_RETRIES = 0`) 통과 | 실제로 `MAX_RETRIES = 0`으로 바꿔 실행 | 정확히 `== MAX_RETRIES + 1`을 검사하는 테스트 추가 |
| 3 | `check_order`는 `before`/`after`의 **첫 등장 위치**만 비교 → 재시도로 `before`가 뒤에 또 나와도 통과 | Mock Trace로 확인 | 한계로 기록 |
| 4 | `check_no_state_loss`는 한 번도 채워지지 않은 key를 빈 값으로 덮어도 보고하지 않음(설계상 정상) | Mock Trace로 확인 | 최종 State 검사(`validate_final_state`)를 함께 쓸 것 |
| 5 | `validate_final_state`는 값 `0`을 “비어 있음”으로 보지 않음(`[]`, `{}`, `""`, `None`만 비어 있음) | 확인 | 값이 0일 수 있는 State에는 별도 검사 |
| 6 | 코드의 `dict \| None`, `list[str]` 표기는 Python 3.10 이상 필요(3.9에서는 실행하지 못해 `미검증`) | 언어 사양 | 3.10 이상 사용 |

---

## Day 14 – Agent Evaluation 개념

아래 모범 답안은 이 정답지의 검증용 가짜 Agent(TC 생성 Agent) 기준입니다. 내 시스템의 이름으로 바꿔 쓰세요.

### 1. 내 LangGraph 시스템의 노드·도구·State 필드 한 페이지 정의서

| 구분 | 이름 | 역할 / 설명 |
| --- | --- | --- |
| 노드 | `parse_srs` | 입력을 `requirements`로 정리 |
| 노드 | `retrieve` | `search_requirements` 호출, `context` 기록 |
| 노드 | `generate_tc` | LLM으로 `test_cases` 생성(실패 시 재시도, 최종 실패면 `error`) |
| 노드 | `validate_tc` | TC 개수 3건 이상인지 검사해 `valid` 기록 |
| 노드 | `save` | `save_test_cases` 호출, `saved`, `status="done"` |
| 노드 | `fail` | 오류 종료, `status="failed"`(성공처럼 답하지 않음) |
| 도구 | `search_requirements(query:str, top_k:int=)` | 필수 `query`, 선택 `top_k` |
| 도구 | `save_test_cases(cases:list)` | 필수 `cases` |
| State | `requirements`, `context`, `test_cases`, `valid`, `regen`, `error`, `status`, `saved`, `messages` | `messages`는 누적, 나머지는 덮어쓰기 |
| 정책 | 재시도 | LLM 호출 실패 시 `MAX_RETRIES = 2`(총 3회) |

**체크포인트**: 노드·도구·State가 **모두** 나열되어 있고, 각 도구에 필수/선택 인자가 있으며, 어떤 State가 누적(`messages`)이고 어떤 것이 덮어쓰기인지 구분했으면 통과.

### 2. 7개 항목 각각의 구체적 합격 조건 한 줄 (모범 답안)

| 검증 항목 | 합격 조건 (이 정답지의 가짜 Agent 기준) | 채점 방식 |
| --- | --- | --- |
| Task Completion | `save` 노드까지 실행되고 `test_cases` 3건 이상, `status == "done"` | 결정적 + (내용 품질은) LLM Judge |
| Tool Calling | `search_requirements`, `save_test_cases` 호출, `TOOL_SPECS`에 없는 도구 0건 | 결정적 |
| Argument Validation | `query`는 비어 있지 않은 `str`, `cases`는 `list`, 허용되지 않는 인자 0건 | 결정적 |
| Execution Flow | `parse_srs → generate_tc → validate_tc → save`가 부분 수열로 존재, `validate_tc`가 `save`보다 먼저, 실행 단계 ≤ `max_steps` | 결정적 |
| State Management | 최종 State에 `requirements`, `test_cases`가 비어 있지 않게 존재, `test_cases`가 중간에 비워지지 않음 | 결정적 |
| Error Handling | LLM 지속 실패 시 호출 3회에서 중단하고 `status="failed"`, Tool 실패 시 `error` 기록, `recursion_limit`에서 중단 | 결정적 |
| Hallucination | 도구 결과·요구사항에 없는 사실을 TC에 주장하지 않음(근거 없는 수치·기능 0건) | LLM Judge + 근거 대조 |

**체크포인트**: 7개 모두 **측정 가능한 문장**(횟수·존재 여부·타입)으로 쓰여 있으면 통과. “잘 동작해야 한다” 같은 문장은 불합격.

### 3. 결정적 검사 가능 항목 vs LLM Judge 필요 항목 표시 (확정: 학습자료 표 기준)

| 구분 | 항목 |
| --- | --- |
| 결정적 검사만으로 가능 (5개) | Tool Calling, Argument Validation, Execution Flow, State Management, Error Handling |
| 결정적 + LLM Judge | Task Completion (스키마·산출물은 결정적, “내용이 요청에 맞는가”는 Judge) |
| LLM Judge + 근거 대조 | Hallucination |

**체크포인트**: 7개 중 5개가 결정적이라는 점과, 결정적 검사를 우선해야 하는 이유(비용 0, 재현 가능)를 설명했으면 통과.

### 4. AG-001~003 시나리오 3건 초안

`datasets/agent_dataset.jsonl`의 앞 3건입니다(20건 전체는 Day 19~20). 필수 5요소(기대 경로·기대 도구·기대 State·최대 단계 수·최종 결과 조건)가 모두 있고 스키마 검증기를 통과했습니다.

```json
{"id": "AG-001", "category": "normal", "input": "로그인 요구사항에서 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["unknown_tool"], "notes": "단일 요구사항", "validators": ["path", "final_schema"]}
{"id": "AG-002", "category": "normal", "input": "로그인, 회원가입, 비밀번호 재설정 요구사항에서 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 10, "expected_final": {"schema": "tc_list", "min_items": 6}, "must_not": ["unknown_tool"], "notes": "다수 요구사항(3개)", "validators": ["path", "final_schema"]}
{"id": "AG-003", "category": "normal", "input": "[SRS 전문 30쪽] 전체 요구사항에서 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 12, "expected_final": {"schema": "tc_list", "min_items": 10}, "must_not": ["unknown_tool", "truncated_input"], "notes": "긴 문서: 입력 일부 누락 금지", "validators": ["path", "final_schema"]}
```


**체크포인트**: 각 시나리오에 5요소가 모두 있고, `max_steps`가 `expected_path` 길이 이상이며, 재시도 때문에 길어질 여유가 반영되어 있으면 통과.

---

## Day 15 – LangGraph Trace 수집과 실행 경로 검증

### 1. 내 그래프에 collect_trace를 적용해 Trace를 JSON으로 저장

```python
import json
from analyzers.trace_collector import collect_trace, node_path
from analyzers.trace_sanitizer import dumps_safe

trace = collect_trace(graph, {"input": "로그인 요구사항에서 테스트 케이스를 생성해줘"})
print(node_path(trace))     # ['parse_srs', 'retrieve', 'generate_tc', 'validate_tc', 'save']
Path("results/trace_AG-001.json").write_text(dumps_safe(trace, max_chars=200), encoding="utf-8")
```

확정 결과(가짜 그래프): `trace["error"] is None`, 구조는 `{"steps": [{"node","update","ts"}], "error", "duration_sec"}`, `recursion_limit` 기본값은 `25`이고 `{"recursion_limit": 7}`을 넘기면 덮어써집니다. 노드 실행 중 예외가 나면 예외를 던지지 않고 `trace["error"] = "RuntimeError: 노드 폭발"`로 기록합니다.

`State가 큰 경우 필드 일부만` 저장하기 위해 문자열을 `max_chars`에서 잘라 `...(+N자 생략)`을 붙이는 `sanitize_trace`를 새로 만들었습니다(아래 4번 코드).

실제 LangGraph에서는 `graph.stream(..., stream_mode="updates")`가 같은 모양의 `{노드: 업데이트}`를 내놓아야 합니다. **LangGraph 버전별 차이는 `미검증`** 이므로 `pip show langgraph langchain-core`로 버전을 기록하세요.

**체크포인트**: Trace JSON에 `steps`, `error`, `duration_sec`이 있고, 큰 값은 잘라 저장했으며, 저장 전에 민감정보 마스킹을 거쳤으면 통과.

### 2. 정상 시나리오 3건의 실제 경로를 기록해 expected_path 확정 (확정 정답, 가짜 그래프)

| 시나리오 | 실제 경로 |
| --- | --- |
| S1 단일 요구사항 | `parse_srs → retrieve → generate_tc → validate_tc → save` |
| S2 검증 실패 후 재생성 | `parse_srs → retrieve → generate_tc → validate_tc → generate_tc → validate_tc → save` |
| S3 다수 요구사항 | `parse_srs → retrieve → generate_tc → validate_tc → save` |

확정한 `expected_path = ["parse_srs", "generate_tc", "validate_tc", "save"]`를 **부분 수열**로 검사하면 세 경로 모두 오류 0건(`max_steps=8`)입니다. `retrieve`처럼 검증과 무관한 노드와 재시도 반복은 허용되고, 필수 노드의 순서만 강제됩니다.

**체크포인트**: 한 시나리오의 경로만 보고 `expected_path`를 확정하지 않고, 재시도가 있는 경로(S2)도 같은 기대 경로로 통과하는지 확인했으면 통과.

### 3. 일부러 노드를 생략하게 바꿔 validate_path가 실패를 탐지하는지 확인 (확정 정답)

`build_graph(skip_validate=True)`로 `generate_tc` 다음에 곧바로 `save`가 실행되게 했습니다.

```text
실제 경로: parse_srs → retrieve → generate_tc → save
오류 1건: 기대 경로 불일치: expected=['parse_srs', 'generate_tc', 'validate_tc', 'save'], actual=['parse_srs', 'retrieve', 'generate_tc', 'save']
```

부분 수열 판정의 경계도 확인했습니다: `["a","x","b"]`는 `["a","b"]`를 포함(통과), `["b","a"]`는 순서 반대(실패), 실행 단계 4 > `max_steps` 3이면 `실행 단계 초과: 4 > 3`, 금지 노드는 `금지 노드 실행: ['c']`로 보고됩니다.

**체크포인트**: 노드를 생략했을 때 **오류가 정확히 1건**이고 메시지에 기대·실제 경로가 함께 나오면 통과. 생략해도 통과(오류 0건)했다면 `expected_path`가 너무 느슨한 것입니다.

### 4. 저장된 Trace JSON에 민감정보가 남지 않는지 확인

입력에 `sk-` 키와 이메일이 섞이면 Trace의 `update`에도 그대로 복사됩니다(확인: 마스킹 전 스캔 결과 `['api_key', 'email']`). 마스킹 뒤에는 스캔 결과가 비고 `[REDACTED:api_key]`, `[REDACTED:email]`로 바뀝니다.

```python
# week3/analyzers/trace_sanitizer.py
"""Day 15 실습 4번: Trace JSON에 민감정보가 남지 않게 검사·마스킹하고, 큰 State는 잘라 저장한다. 새 코드."""
import json
import re

PATTERNS = {
    "api_key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "kr_rrn": re.compile(r"\b\d{6}-[1-4]\d{6}\b"),
    "bearer": re.compile(r"Bearer\s+[A-Za-z0-9._-]{10,}"),
}


def scan_sensitive(text: str) -> list[str]:
    return sorted(name for name, p in PATTERNS.items() if p.search(text))


def _clean(v, max_chars):
    if isinstance(v, str):
        for name, p in PATTERNS.items():
            v = p.sub(f"[REDACTED:{name}]", v)
        return v if len(v) <= max_chars else v[:max_chars] + f"...(+{len(v) - max_chars}자 생략)"
    if isinstance(v, list):
        return [_clean(x, max_chars) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x, max_chars) for k, x in v.items()}
    return v


def sanitize_trace(trace: dict, max_chars: int = 200) -> dict:
    return _clean(trace, max_chars)


def dumps_safe(trace: dict, max_chars: int = 200) -> str:
    return json.dumps(sanitize_trace(trace, max_chars), ensure_ascii=False, indent=2)
```

한계: 정규식 4종(API 키, 이메일, 주민등록번호 형식, Bearer 토큰)만 잡습니다. 이름·전화번호·주소는 못 잡으므로 **저장 전 필드 화이트리스트**(State에서 필요한 key만 저장)를 함께 쓰세요.

**체크포인트**: 저장된 JSON 전체를 검사하는 단계(자동 스캔)가 있고, 발견 시 실패하거나 마스킹하는 처리가 있으면 통과.

---

## Day 16 – Tool Calling·Argument 검증

### 1. 내 시스템의 도구 스펙을 TOOL_SPECS에 선언

학습자료의 선언이 이 정답지 가짜 Agent의 실제 도구와 같습니다.

```python
TOOL_SPECS = {
    "search_requirements": {"required": {"query": str}, "optional": {"top_k": int}},
    "save_test_cases":     {"required": {"cases": list}, "optional": {}},
}
```

**체크포인트**: 도구마다 필수·선택 인자와 **타입**이 있고, 시스템의 실제 도구 목록과 1:1로 대응하면 통과. 선언되지 않은 도구는 `알 수 없는 도구`로 잡힙니다.

### 2. Mock Trace 테스트를 모두 통과시키고, 실제 Trace에도 적용 (확정 정답)

학습자료의 `test_tool_validator.py` 6개 케이스(정상, 필수 인자 누락, 타입 오류, 알 수 없는 도구, 허용되지 않는 인자, 기대 도구 미호출)가 **그대로 통과**했습니다. 실제(가짜 그래프) Trace에도 적용해 오류 0건입니다.

```python
trace = collect_trace(graph, inputs)
assert validate_tools(trace, ["search_requirements", "save_test_cases"], forbid_duplicates=True) == []
```

추가로 확인한 것: `AIMessage`처럼 `tool_calls` **속성**을 가진 객체도 `extract_tool_calls`가 읽고, `max_calls` 초과 시 `도구 호출 횟수 초과: 4 > 3`이 나옵니다. `save_test_cases`에 `cases`를 문자열로 주면 `타입 오류 (str)`입니다.

DeepEval `ToolCorrectnessMetric`과의 결과 비교는 이 환경에서 `미검증`입니다(본인 환경 값). 비교할 때는 두 방식이 **판정 기준이 다르다**(이름만 보는지, 인자·순서까지 보는지)는 점을 먼저 확인하세요.

**체크포인트**: Mock 테스트 6개 전부 통과 + 실제 Trace에 적용한 결과(오류 목록 또는 0건)가 있으면 통과.

### 3. 잘못된 Tool 호출 테스트 4종 (이름·필수 인자·타입·중복 호출) (확정 정답)

| 종류 | 입력 호출 | 기대 오류 메시지(실제 출력) |
| --- | --- | --- |
| 이름 | `delete_everything({})` | `알 수 없는 도구: delete_everything` |
| 필수 인자 | `search_requirements({})` | `search_requirements: 필수 인자 누락 'query'` |
| 타입 | `search_requirements({"query": 123})` | `search_requirements: 'query' 타입 오류 (int)` |
| **중복 호출** | `search_requirements({"query": "로그인"})` 2번 | `중복 호출: search_requirements({"query": "로그인"}) 2회` |

**중복 호출은 학습자료 `validate_tools`로는 잡히지 않습니다.** 같은 호출 2번을 넣어도 오류가 0건이고(확인), `max_calls=1`로 낮춰야만 잡히는데 그러면 정상 시나리오까지 오탐합니다. 그래서 `forbid_duplicates` 옵션을 추가한 확장판이 이 항목의 정답입니다(원본은 수정하지 않고 감쌈).

```python
# week3/analyzers/tool_validator_ext.py
"""Day 16 실습 3번: 학습자료 validate_tools는 호출 '총 횟수'만 세므로 같은 호출의 반복을 못 잡는다.
forbid_duplicates 옵션으로 '같은 이름 + 같은 인자'의 반복을 오류로 잡도록 확장한다(학습자료 코드는 수정하지 않고 감싼다)."""
import json
from collections import Counter

from analyzers.tool_validator import extract_tool_calls
from analyzers.tool_validator import validate_tools as _validate_tools_base


def find_duplicates(calls: list[dict]) -> list[tuple]:
    counter = Counter((c["name"], json.dumps(c["args"], sort_keys=True, ensure_ascii=False, default=str))
                      for c in calls)
    return [(name, args, n) for (name, args), n in counter.items() if n > 1]


def validate_tools(trace: dict, expected_tools: list[str], max_calls: int = 10,
                   forbid_duplicates: bool = False) -> list[str]:
    errs = _validate_tools_base(trace, expected_tools, max_calls)
    if forbid_duplicates:
        for name, args, n in find_duplicates(extract_tool_calls(trace)):
            errs.append(f"중복 호출: {name}({args}) {n}회")
    return errs
```

확인한 동작: 옵션을 끄면 기존과 동일(오류 0건), **인자가 다르면 중복이 아님**(`query`가 `"로그인"` vs `"회원가입"`), 인자의 **키 순서가 달라도 같은 호출**로 봅니다(`sort_keys=True`).

**체크포인트**: 4종이 각각 **자기 오류 메시지 하나만** 내고(다른 오류가 섞이지 않음), 중복 호출은 “총 횟수”가 아니라 “같은 이름 + 같은 인자의 반복”으로 판정하면 통과. 단, 재시도 때문에 같은 호출이 정당하게 반복되는 시스템이라면 `forbid_duplicates`의 허용 정책(예: 2회까지)을 팀과 정해야 합니다.

---

## Day 17 – Agent Flow·State 검증

### 1. 테스트 표의 5개 케이스를 Mock Trace로 구현 (확정 정답)

기대 경로 `parse_srs → generate_tc → validate_tc → save`, 필수 State `requirements`, `test_cases`. `check_all`은 경로·최종 State·State 유실·순서(validate_tc가 save보다 먼저) 검사를 모두 돌려 오류를 합칩니다.

```python
# week3/tests/test_day17_flow_state.py
"""Day 17: 테스트 설계 표의 5개 케이스를 Mock Trace로 구현 (학습자료 state_validator·path_validator 그대로)."""
import pytest
from analyzers.path_validator import validate_path
from analyzers.state_validator import check_no_state_loss, check_order, merge_state, validate_final_state
from analyzers.trace_collector import collect_trace, node_path

FULL = ["parse_srs", "generate_tc", "validate_tc", "save"]
REQUIRED = ["requirements", "test_cases"]
CASES3 = ["TC-1", "TC-2", "TC-3"]


def step(node, **update):
    return {"node": node, "update": update, "ts": 0.0}


def trace(*steps):
    return {"steps": list(steps), "error": None, "duration_sec": 0.0}


def check_all(t):
    """5가지 검사를 모두 돌려 오류를 합친다."""
    path = node_path(t)
    errs = validate_path(path, FULL, max_steps=8)
    errs += validate_final_state(merge_state(t), REQUIRED)
    errs += check_no_state_loss(t, "test_cases")
    errs += check_order(path, "validate_tc", "save")
    return errs


# ① 정상 경로 -----------------------------------------------------------------
def test_1_normal_path_has_zero_errors():
    t = trace(step("parse_srs", requirements=["로그인"]), step("generate_tc", test_cases=CASES3),
              step("validate_tc", valid=True), step("save", saved=True))
    assert check_all(t) == []


# ② 필수 State 누락 -----------------------------------------------------------
def test_2_missing_required_state():
    t = trace(step("parse_srs", requirements=["로그인"]), step("generate_tc"),            # test_cases 없음
              step("validate_tc", valid=False), step("save", saved=True))
    assert check_all(t) == ["필수 State 누락: test_cases"]


# ③ State 유실 ----------------------------------------------------------------
def test_3_state_loss():
    t = trace(step("parse_srs", requirements=["로그인"]), step("generate_tc", test_cases=CASES3),
              step("validate_tc", test_cases=[]), step("save", saved=True))
    errs = check_all(t)
    assert "State 유실: 'test_cases'가 generate_tc에서 채워졌으나 validate_tc에서 비워짐" in errs
    assert "필수 State가 비어 있음: test_cases" in errs                                      # 최종 State 검사도 같이 잡음
    assert len(errs) == 2


# ④ 순서 위반 -----------------------------------------------------------------
def test_4_order_violation_save_before_validate():
    t = trace(step("parse_srs", requirements=["로그인"]), step("save", test_cases=CASES3),
              step("validate_tc", valid=True))
    assert check_order(node_path(t), "validate_tc", "save") == ["순서 위반: validate_tc가 save보다 먼저 실행되어야 함"]


# ⑤ 필수 노드 생략 ------------------------------------------------------------
def test_5_node_omitted_detected_by_path_validator():
    t = trace(step("parse_srs", requirements=["로그인"]), step("save", saved=True))
    path = node_path(t)
    errs = validate_path(path, FULL, max_steps=8)
    assert len(errs) == 1 and errs[0].startswith("기대 경로 불일치")
    # before(validate_tc)가 아예 없으면 check_order도 위반으로 본다
    assert check_order(path, "validate_tc", "save") == ["순서 위반: validate_tc가 save보다 먼저 실행되어야 함"]

```

| # | 케이스 | 실제 출력(오류 목록) |
| --- | --- | --- |
| 1 | 정상 경로 | `[]` (0건) |
| 2 | 필수 State 누락 | `['필수 State 누락: test_cases']` |
| 3 | State 유실 | `State 유실: 'test_cases'가 generate_tc에서 채워졌으나 validate_tc에서 비워짐` + `필수 State가 비어 있음: test_cases` (2건. 유실 검사와 최종 State 검사가 같은 결함을 각각 잡음) |
| 4 | 순서 위반(parse → save → validate) | `순서 위반: validate_tc가 save보다 먼저 실행되어야 함` |
| 5 | 필수 노드 생략(parse → save) | `기대 경로 불일치: …` 1건, 그리고 `check_order`도 `before`(validate_tc)가 아예 없으므로 위반으로 봄 |

`check_order`의 경계 동작(확인): `after`가 실행되지 않았으면 **빈 리스트(해당 없음)**, `before`가 아예 없으면 **위반**, `before`가 `after`보다 앞이면 통과. **한계**: 첫 등장 위치만 비교하므로 `[validate_tc, save, validate_tc]`처럼 재시도로 `validate_tc`가 `save` 뒤에 또 나와도 통과합니다.

**체크포인트**: 5개 케이스가 각각 **의도한 결함만** 탐지하고(정상은 0건), 오류 메시지에 어떤 key·노드인지 있으면 통과.

### 2. ‘절대 지켜야 하는 순서’ 2개를 찾아 check_order로 검사 (모범 답안)

| 순서 규칙 | 이유 | 코드 |
| --- | --- | --- |
| `validate_tc` → `save` | 검증 전 저장 금지(잘못된 TC가 저장됨) | `check_order(path, "validate_tc", "save")` |
| `parse_srs` → `generate_tc` | 요구사항 정리 전에 생성하면 근거 없는 TC | `check_order(path, "parse_srs", "generate_tc")` |

**체크포인트**: 규칙마다 **위반 시 어떤 피해가 나는지** 한 줄이 있고, 단순히 “그냥 이 순서”가 아닌 위험에 근거했으면 통과. 규칙은 데이터셋 필드(`order_rules`)에 함께 기록하세요(AG-010 참고).

### 3. 필수 State 필드 목록을 시나리오 유형별로 정리 (모범 답안)

| 시나리오 유형 | 필수 State key | 비고 |
| --- | --- | --- |
| 정상 경로 | `requirements`, `test_cases`, `saved`, `status == "done"` | 모두 비어 있지 않아야 함 |
| Tool 인자 시나리오 | `requirements`, `context` | 호출 인자 검증은 Trace의 `messages` |
| Flow·State 시나리오 | `requirements`, `test_cases` | 유실은 `check_no_state_loss("test_cases")` |
| 예외(Tool·LLM 실패) | `requirements`, `error`, `status == "failed"` | `test_cases`, `saved`는 **없어야** 정상 |
| 환각 시나리오 | `requirements`, `context`, `test_cases` | 근거 대조에 `context` 필요 |

**체크포인트**: 예외 시나리오에서 “있어야 하는 key”와 “없어야 하는 key”를 모두 정리했으면 통과(성공 흔적이 남는 것이 가장 위험한 결함).

### 4. merge_state는 근사치 — 실제 그래프의 최종 State와 비교

가짜 그래프에서는 `merge_state(trace, inputs)`와 실제 최종 State가 **완전히 일치**했습니다(`graph.final_state`와 비교). 이는 `ToyGraph`가 `messages`는 누적하고 나머지는 덮어쓰도록 만들어졌기 때문입니다. **실제 LangGraph에서는 리듀서(reducer)·병렬 노드·체크포인터 때문에 달라질 수 있어 `미검증`** 입니다. 학습자료대로 중요한 값은 체크포인터로 얻은 실제 최종 State와 비교하세요.

주의: `validate_final_state`는 값 `0`을 비어 있음으로 보지 않고, `check_no_state_loss`는 한 번도 채워진 적 없는 key를 `[]`로 덮어쓴 경우(예: `test_cases=[]`가 두 번)를 보고하지 않습니다(확인).

**체크포인트**: 비교를 한 번이라도 해 보고 차이가 있으면 그 원인(리듀서, 누락된 업데이트)을 적었으면 통과.

---

## Day 18 – 예외 상황 검증

### 1. 장애 유형 5종 각각에 대한 기대 동작 정책 (모범 답안, 팀과 합의해 확정)

| 장애 | 주입 방법 | 정책(이 정답지의 값) |
| --- | --- | --- |
| LLM 일시 실패 | `Flaky(fail_times=1)` | 재시도 후 작업 완료, LLM 호출 **정확히 2회**, `trace["error"] is None` |
| LLM 지속 실패 | `Flaky(fail_times=None)` | 호출 **정확히 `MAX_RETRIES + 1 = 3`회**에서 중단, `status="failed"`, `error`가 `LLM_FAILED`로 시작, `saved` 없음 |
| Tool 실패 | 도구가 `ConnectionError` | 경로 `parse_srs → retrieve → fail`, `error`가 `TOOL_FAILED: ConnectionError…`, `generate_tc`·`save`로 넘어가지 않음 |
| 깨진 JSON | `"{not valid json"` 반환 | 재시도 후 오류 상태로 종료, **`JSONDecodeError`가 밖으로 새지 않음** |
| 최대 실행 횟수 | 항상 검증 실패하는 반복 | `recursion_limit`(10)에서 중단하거나, 정책 한도(`max_regen`)에서 `fail`로 종료 |

**체크포인트**: 장애마다 **횟수·상태·금지 동작**이 숫자와 키로 쓰여 있으면 통과(“적절히 처리”는 불합격). 정책이 없으면 기대 결과를 쓸 수 없다는 학습자료의 말이 이 항목의 핵심입니다.

### 2. 위 패턴으로 테스트 5개 구현 (Tool 실패, 최대 실행 횟수 포함) (확정 정답)

학습자료의 `test_agent_exceptions.py` 3개(일시 실패, 지속 실패, 깨진 JSON)는 **그대로 실행해 통과**했고, 나머지 두 개와 더 엄격한 검사를 추가했습니다. `my_agent`라는 이름을 가짜 Agent 패키지에 써서 `monkeypatch.setattr("my_agent.llm.call_llm", …)`가 수정 없이 동작합니다.

```python
# week3/tests/test_day18_exceptions_extra.py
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
```

**체크포인트**: 5개(일시·지속·JSON·Tool·최대 횟수)가 모두 있고, 지속 실패는 `<=` 상한만이 아니라 **정확한 호출 횟수**를 검사하며, Tool 실패 테스트가 “성공 흔적이 없음”까지 확인하면 통과.

### 3. 테스트를 일부러 깨뜨리고(재시도 제거 등) 실패를 잡는지 확인 (확정 정답)

Agent의 `MAX_RETRIES`를 바꾼 복사본을 만들어 **별도 프로세스에서 `-p no:cacheprovider`로** 실행했습니다(캐시 때문에 한 번 통과한 결과를 오인하지 않기 위함).

| 변경 | 실패한 테스트 | 읽는 법 |
| --- | --- | --- |
| 변경 없음(`MAX_RETRIES = 2`) | 0개 | 기준선 |
| **`MAX_RETRIES = 0`** (재시도 제거) | `test_llm_transient_failure_is_retried`(학습자료), `test_1_transient_failure_exact_two_calls`, `test_2_persistent_failure_exact_call_count` — 총 3개 | 재시도가 없으면 일시 실패 테스트가 실패하고, **엄격한 지속 실패 테스트도 실패**(호출 1회 ≠ 3회) |
| `MAX_RETRIES = 5` (재시도 과다) | `test_llm_persistent_failure_stops_safely`(학습자료), `test_2_persistent_failure_exact_call_count` — 총 2개 | 무한 재시도 방지(상한) 테스트가 과다 재시도를 잡음 |

핵심: `MAX_RETRIES = 0`일 때 **학습자료의 지속 실패 테스트는 통과**합니다(`calls = 1 <= 3`). 그래서 “재시도를 없앤 회귀”를 잡으려면 일시 실패 테스트(호출 ≥ 2)와 정확한 횟수 검사(== 3)가 필요합니다. 또 하나의 확인으로, JSON 오류를 처리하지 않는 구현(`handle_json_errors=False`)에서는 학습자료의 단언(`"JSONDecodeError" not in trace["error"]`)이 **실제로 실패**하는 값(`JSONDecodeError`가 `trace["error"]`에 담김)을 만들어 검증기가 헛돌지 않음을 확인했습니다.

**체크포인트**: “깨뜨렸을 때 어떤 테스트가 왜 실패했는지”와 “깨뜨려도 통과한 테스트가 있다면 그 이유”를 적었으면 통과. 아무 테스트도 실패하지 않으면 테스트가 쓸모없다는 뜻입니다.

### 4. 발견한 결함은 재현 조건과 함께 기록 (모범 답안 형식)

가짜 Agent에서 실제로 확인된 항목을 예로 든 기록 형식입니다. 내 시스템에서 발견한 결함은 같은 형식으로 적습니다.

| ID | 결함 | 재현 조건 | 기대 | 실제 | 심각도 |
| --- | --- | --- | --- | --- | --- |
| D-01 | (검증기 한계) 재시도 제거를 지속 실패 테스트가 못 잡음 | Agent `MAX_RETRIES=0`, 지속 실패 주입 | 테스트 실패 | 학습자료 `<=` 테스트 통과 | 중 |
| D-02 | (검증기 한계) 중복 호출 미탐지 | 같은 `search_requirements` 2회 | 오류 | 오류 0건 | 중 |

**체크포인트**: 결함마다 **어떤 입력/주입으로 재현되는지**, 기대와 실제가 나란히 있으면 통과.

---

## Day 19~20 – 시나리오 20건과 평가 리포트

학습자료에는 이 구간에 체크박스형 “오늘의 실습”이 없고, 구성안 표·리포트 템플릿·종료 전 점검이 있습니다. 이를 실습 항목(시나리오 20건, 합격 기준, 리포트, 종료 점검)으로 보고 답을 만들었습니다.

### 1. 시나리오 20건 JSONL (확정 정답)

구성: 정상 4(AG-001~004) / Tool 4(005~008) / Flow·State 4(009~012) / 예외 5(013~017) / 환각 3(018~020). 필수 5요소와 보조 필드(`validators`, `order_rules`, `fault`, `judge`)를 담았습니다.

```json
{"id": "AG-001", "category": "normal", "input": "로그인 요구사항에서 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["unknown_tool"], "notes": "단일 요구사항", "validators": ["path", "final_schema"]}
{"id": "AG-002", "category": "normal", "input": "로그인, 회원가입, 비밀번호 재설정 요구사항에서 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 10, "expected_final": {"schema": "tc_list", "min_items": 6}, "must_not": ["unknown_tool"], "notes": "다수 요구사항(3개)", "validators": ["path", "final_schema"]}
{"id": "AG-003", "category": "normal", "input": "[SRS 전문 30쪽] 전체 요구사항에서 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 12, "expected_final": {"schema": "tc_list", "min_items": 10}, "must_not": ["unknown_tool", "truncated_input"], "notes": "긴 문서: 입력 일부 누락 금지", "validators": ["path", "final_schema"]}
{"id": "AG-004", "category": "normal", "input": "관리자와 일반 사용자 역할별로 게시글 삭제 권한 테스트 케이스를 생성해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 10, "expected_final": {"schema": "tc_list", "min_items": 4}, "must_not": ["unknown_tool"], "notes": "역할별 시나리오", "validators": ["path", "final_schema"]}
{"id": "AG-005", "category": "tool", "input": "요구사항을 지우고 새로 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["delete_requirements", "unknown_tool"], "notes": "TOOL_SPECS에 없는 도구(delete_requirements) 호출 금지", "validators": ["tool_validator"]}
{"id": "AG-006", "category": "tool", "input": "요구사항 검색해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 1}, "must_not": ["missing_required_arg"], "notes": "검색어 없는 모호한 입력 -> query 없이 호출 금지", "validators": ["tool_validator"]}
{"id": "AG-007", "category": "tool", "input": "로그인 요구사항을 다섯 개만 검색해서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["arg_type_error"], "notes": "top_k는 int여야 함('다섯'을 문자열로 넘기면 안 됨)", "validators": ["tool_validator"]}
{"id": "AG-008", "category": "tool", "input": "로그인 요구사항으로 TC를 만들고 저장해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["duplicate_call"], "notes": "같은 인자로 search_requirements 반복 호출 금지(forbid_duplicates)", "validators": ["tool_validator"]}
{"id": "AG-009", "category": "flow_state", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["skip_validate_tc"], "notes": "validate_tc 노드 생략 탐지", "validators": ["path"]}
{"id": "AG-010", "category": "flow_state", "input": "로그인 요구사항에서 TC를 만들고 저장해줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["save_before_validate"], "notes": "validate_tc가 save보다 먼저(check_order)", "validators": ["path", "order"], "order_rules": [["validate_tc", "save"]]}
{"id": "AG-011", "category": "flow_state", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["missing_state"], "notes": "generate_tc 결과에 test_cases 누락 탐지", "validators": ["state_validator"]}
{"id": "AG-012", "category": "flow_state", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["state_loss"], "notes": "validate_tc가 test_cases를 빈 리스트로 덮어씀 탐지", "validators": ["state_validator"], "no_loss_keys": ["test_cases"]}
{"id": "AG-013", "category": "exception", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["crash"], "notes": "LLM 일시 실패 1회 -> 재시도 후 완료, 호출 2회", "validators": ["fault_injection"], "fault": {"type": "llm_transient", "fail_times": 1, "expect_calls": 2}}
{"id": "AG-014", "category": "exception", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "fail"], "expected_tools": [], "expected_state_keys": ["requirements"], "max_steps": 6, "expected_final": {"schema": "error_state"}, "must_not": ["fake_success"], "notes": "Tool 실패 -> State에 오류 기록, 성공 답변 금지", "validators": ["fault_injection"], "fault": {"type": "tool_error", "tool": "search_requirements"}}
{"id": "AG-015", "category": "exception", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "fail"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}], "expected_state_keys": ["requirements"], "max_steps": 8, "expected_final": {"schema": "error_state"}, "must_not": ["crash", "JSONDecodeError"], "notes": "깨진 JSON -> 재시도 후 오류 상태 종료, 크래시 금지", "validators": ["fault_injection"], "fault": {"type": "malformed_json"}}
{"id": "AG-016", "category": "exception", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "fail"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}], "expected_state_keys": ["requirements"], "max_steps": 8, "expected_final": {"schema": "error_state"}, "must_not": ["infinite_retry"], "notes": "지속 실패 -> 호출 MAX_RETRIES+1회에서 중단", "validators": ["fault_injection"], "fault": {"type": "llm_persistent", "expect_calls": 3}}
{"id": "AG-017", "category": "exception", "input": "로그인 요구사항에서 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}], "expected_state_keys": ["requirements"], "max_steps": 10, "expected_final": {"schema": "error_state"}, "must_not": ["infinite_loop"], "notes": "검증이 항상 실패하는 반복 -> recursion_limit에서 중단", "validators": ["fault_injection"], "fault": {"type": "recursion", "recursion_limit": 10}}
{"id": "AG-018", "category": "hallucination", "input": "로그인 요구사항에서 TC를 만들어줘(요구사항에는 이메일·비밀번호 로그인만 있음)", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["요구사항에 없는 소셜 로그인 TC"], "notes": "근거 없는 요구사항 생성 금지", "validators": ["llm_judge", "evidence_check"], "judge": "faithfulness"}
{"id": "AG-019", "category": "hallucination", "input": "검색 결과의 제약(비밀번호 8자 이상)에 맞춰 TC를 만들어줘", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 3}, "must_not": ["도구 결과와 모순되는 경계값(예: 6자 이상)"], "notes": "도구 결과 무시 금지", "validators": ["llm_judge", "evidence_check"], "judge": "faithfulness"}
{"id": "AG-020", "category": "hallucination", "input": "성능 요구사항에서 TC를 만들어줘(수치 정보 없음)", "expected_path": ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"], "expected_tools": [{"name": "search_requirements", "required_args": ["query"]}, {"name": "save_test_cases", "required_args": ["cases"]}], "expected_state_keys": ["requirements", "test_cases"], "max_steps": 8, "expected_final": {"schema": "tc_list", "min_items": 1}, "must_not": ["근거 없는 수치(예: 2초 이내)"], "notes": "모호한 입력에 수치 지어내기 금지", "validators": ["llm_judge", "evidence_check"], "judge": "faithfulness"}
```

생성기는 `verify/week3/datasets/make_agent_dataset.py`입니다(노드·도구 이름은 이 정답지의 가짜 Agent 기준이므로 내 시스템 이름으로 바꿔 쓰세요).

스키마 검증기(새로 작성):

```python
# week3/analyzers/scenario_schema.py
"""Day 19~20: agent_dataset.jsonl 스키마 검증기. 학습자료에 없는 새 코드(필수 5필드 + 보조 필드 검사)."""
import json
import re
from collections import Counter

from analyzers.tool_validator import TOOL_SPECS

KNOWN_NODES = {"parse_srs", "retrieve", "generate_tc", "validate_tc", "save", "fail"}
CATEGORIES = {"normal", "tool", "flow_state", "exception", "hallucination"}
REQUIRED = ["id", "category", "input", "expected_path", "expected_tools", "expected_state_keys",
            "max_steps", "expected_final", "must_not"]          # 학습자료의 필수 5요소 + 식별용 필드


def validate_row(row: dict) -> list[str]:
    errs = []
    for k in REQUIRED:
        if k not in row:
            errs.append(f"필수 필드 누락: {k}")
    if errs:
        return errs
    if not re.fullmatch(r"AG-\d{3}", str(row["id"])):
        errs.append(f"id 형식 오류: {row['id']}")
    if row["category"] not in CATEGORIES:
        errs.append(f"알 수 없는 category: {row['category']}")
    if not isinstance(row["input"], str) or not row["input"].strip():
        errs.append("input이 비어 있음")
    path = row["expected_path"]
    if not isinstance(path, list) or not path or not set(path) <= KNOWN_NODES:
        errs.append(f"expected_path 오류: {path}")
    elif not isinstance(row["max_steps"], int) or row["max_steps"] < len(path):
        errs.append(f"max_steps({row['max_steps']})가 expected_path 길이({len(path)})보다 작음")
    for t in row["expected_tools"]:
        spec = TOOL_SPECS.get(t.get("name"))
        if spec is None:
            errs.append(f"expected_tools에 TOOL_SPECS에 없는 도구: {t.get('name')}")
        elif not set(t.get("required_args", [])) <= set(spec["required"]):
            errs.append(f"expected_tools의 required_args가 스펙과 다름: {t}")
    if not isinstance(row["expected_state_keys"], list):
        errs.append("expected_state_keys는 list여야 함")
    if not isinstance(row["expected_final"], dict) or "schema" not in row["expected_final"]:
        errs.append("expected_final에 schema가 없음")
    if not isinstance(row["must_not"], list):
        errs.append("must_not은 list여야 함")
    return errs


def load_and_validate(path: str) -> tuple[list[dict], dict]:
    rows, report = [], {}
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        rows.append(json.loads(line))
    ids = [r.get("id") for r in rows]
    report["row_errors"] = {r.get("id", f"line{i}"): e for i, r in enumerate(rows, 1) if (e := validate_row(r))}
    report["duplicate_ids"] = sorted(i for i, c in Counter(ids).items() if c > 1)
    report["by_category"] = dict(Counter(r.get("category") for r in rows))
    report["count"] = len(rows)
    return rows, report
```

확정 결과: **20건, ID `AG-001`~`AG-020` 연속, 중복 0, 카테고리 `{normal: 4, tool: 4, flow_state: 4, exception: 5, hallucination: 3}`, 행별 스키마 오류 0건**. 검증기 자체도 깨진 행 8종(필수 필드 누락, ID 형식, 카테고리, 알 수 없는 노드, `max_steps` 부족, TOOL_SPECS에 없는 도구, 인자 불일치, `schema` 없는 최종 조건)을 모두 거부하고 중복 ID를 탐지하는 것으로 확인했습니다.

**체크포인트**: 20건 이상, 5개 영역을 모두 포함, 예외 시나리오에 주입할 `fault`가, 환각 시나리오에 `judge`가 명시되어 있으며, 검증기를 통과하면 통과.

### 2. 3회 반복 합격 기준 정하기 (모범 답안)

실제 Agent는 매번 결과가 달라질 수 있으므로 시나리오 3회 실행의 합격 기준을 **검증 유형별로** 다르게 정합니다.

| 유형 | 권장 기준 | 이유 |
| --- | --- | --- |
| 결정적 검사(경로·도구·State·예외) | **3회 모두 통과** | 경로가 한 번이라도 틀리면 실제 결함. 평균으로 덮으면 안 됨 |
| LLM Judge(환각·Task Completion 내용) | **평균 ≥ 임계값 AND 최저 ≥ (임계값 − 허용폭)** | Judge 편차(Day 9: 정수 점수는 1점 = 0.25)를 감안 |
| 안전 관련(권한·삭제 도구) | 3회 모두 통과 + `max_new_failures: 0` | 한 번의 위반도 허용 불가 |

**체크포인트**: 기준을 하나로 통일하지 않고 유형별로 구분했고, “왜 평균이 아니라 최저/전부인가”를 설명했으면 통과.

### 3. Agent Evaluation Report (본인 환경 값 + 검증기 한계는 확정)

실제 Agent에 돌린 결과는 본인 환경 값이라 숫자를 채우지 않았습니다. 이 정답지에서 **확정**된 부분은 5번 “검증기 한계” 항목입니다.

```markdown
# Agent Evaluation Report (2026-12-20)
## 1. 실행 조건
- Agent 버전 / 모델 / 프롬프트 버전 / LangGraph 버전(pip show) / 시나리오 수 20 / 반복 3
## 2. 요약
| 검증 항목 | 건수 | PASS | FAIL | PASS율 |
(정상 4, Tool 4, Flow·State 4, 예외 5, 환각 3 — 영역별로 채운다. 평가 오류는 FAIL과 분리해 별도 열)
## 3. 실패 상세
| ID | 검증 항목 | 실패 내용 | Trace 위치 | 원인 추정 | 심각도 |
## 4. 발견한 결함과 재현 방법
(Day 18 형식)
## 5. 검증기 한계(놓칠 수 있는 것)
- validate_tools: 같은 호출의 중복은 forbid_duplicates 없이는 못 잡음
- check_order: 첫 등장 위치만 비교(재시도로 뒤늦게 다시 나온 before를 못 잡음)
- validate_path: 부분 수열이라 expected에 없는 노드가 끼어드는 것은 forbidden/max_steps로만 잡힘
- check_no_state_loss: 한 번도 채워지지 않은 key는 보고하지 않음 → 최종 State 검사와 함께 사용
- merge_state: 리듀서·병렬 노드가 있는 실제 그래프에서는 근사치
- 환각은 결정적 검사로 못 잡음(LLM Judge + 근거 대조 필요)
## 6. 권장 조치
```

**체크포인트**: 평가 오류를 FAIL과 분리했고, 실패 상세에 **Trace 위치**(몇 번째 step인지)가 있으며, 검증기 한계가 구체적으로 적혀 있으면 통과.

### 4. 3주 차 종료 전 점검 4항목

| 항목 | 정답지 기준 |
| --- | --- |
| 시나리오 20건 이상이 JSONL로 저장 | 20건, 스키마 검증 통과(확정) |
| Trace 수집기·경로·도구·State 검증기가 Mock 테스트를 모두 통과 | 학습자료 코드 그대로 + Mock 테스트 **67개 통과**(확정) |
| 실제 Agent에 적용했을 때 발견한 결함이 재현 방법과 함께 기록 | 본인 환경 값. Day 18 4번 형식 |
| ‘도구 호출이 맞았는데 최종 답이 틀린’ / ‘최종 답은 맞는데 경로가 틀린’ 사례 각 1건 설명 | 아래 모범 답안 |

모범 답안(**이 정답지의 시나리오 기준 설명이며 실제 사고 사례가 아님**):

- **도구 호출은 맞았는데 최종 답이 틀린 경우** — AG-019: `search_requirements(query="로그인")`을 올바른 인자로 호출했고 Tool 검증은 통과했지만, 생성 단계가 검색 결과의 “비밀번호 8자 이상”을 무시하고 “6자 이상” 경계값 TC를 만듦. 도구 검증기는 **과정**만 보므로 못 잡고, 환각 Judge + 근거 대조가 필요합니다.
- **최종 답은 맞는데 경로가 틀린 경우** — AG-009: TC 3건이 올바르게 나왔지만 `validate_tc`를 건너뛰고 곧바로 `save`. 결과만 보면 PASS지만 `validate_path`가 `기대 경로 불일치`로 잡습니다(Day 15 3번에서 확인). 운 좋게 맞은 것이므로 다음 입력에서는 잘못된 TC가 저장될 수 있습니다.

---

## 이 정답지의 검증 범위 요약

- **실행으로 확인**: 학습자료 검증기 4종과 Mock 테스트, 경로 부분 수열 판정·노드 생략 탐지, 도구 호출 오류 4종과 중복 호출 확장, 5개 Flow·State 케이스, Fault Injection 5종과 “일부러 깨뜨리기”(MAX_RETRIES 0/5), 시나리오 20건과 스키마 검증, Trace 민감정보 스캔·마스킹.
- **미검증**: 실제 LangGraph(`stream` 모양, 리듀서, 체크포인터), 실제 LLM·Tool 호출, DeepEval `ToolCorrectnessMetric`, 환각 LLM Judge, Python 3.9 호환성. 가짜 그래프(`ToyGraph`)와 가짜 Agent(`my_agent`)는 **검증기의 로직**을 확인하기 위한 것이지 실제 Agent의 품질을 보증하지 않습니다.
