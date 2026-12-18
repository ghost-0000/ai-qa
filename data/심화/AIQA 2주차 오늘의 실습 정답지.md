# AIQA 2주차 오늘의 실습 정답지

Dec 2, 2026 · 대상 자료: `data/AIQA 2주 차 학습 자료 – LLM·RAG 평가 자동화.md`

이 정답지의 코드와 숫자는 `verify/week2/`에서 `pytest -q`로 실행해 확인했습니다(**41개 통과**). DeepEval·Ragas·실제 LLM API는 이 환경에서 쓰지 않았으므로 해당 부분은 `미검증`으로 표시했고, 가짜(스텁) 객체로 호출 흐름(배관)만 검증했습니다. 실행 기록은 `answers/VERIFICATION.md`에 있습니다.

## 채점 방법과 확정 정답 범위

| 유형 | 의미 | 해당 항목 |
| --- | --- | --- |
| **확정 정답** | 코드를 실행해 확인한 값. 같은 입력이면 같은 값이 나와야 함 | Day 9: Judge 모듈 동작, 3회 편차 계산 · Day 10: recall/precision@k(연습용 가상 데이터 기준) · Day 11: pytest 배관(수집·통과·JSON 행 수·`-k`·`--lf`) 및 결함 수정 · Day 12~13: 정수 점수와 편차 기준의 관계 |
| **모범 답안 + 체크포인트** | 정답이 하나가 아닌 열린 과제. 체크포인트를 충족하면 통과 | Day 8: 점수 차이 원인 분석, 설정 파일 설계 메모 · Day 10: RAG 데이터 구성, 검색/생성 문제 분류 · Day 11: 실패 메시지 점검 · Day 12~13: 분석 문서 |
| **본인 환경 값** | 외부 API·프레임워크 점수, 비용, 시간. 정답 수치 없음(“이 범위면 정상”만 제시) | Day 7: 설치 버전, 점수, LLM 호출 횟수 · Day 8: 5건 점수 · Day 9: GEval 대 Judge 비교 · Day 10: Ragas 점수 · Day 12~13: 시간·비용, 사람-Judge 일치율 |

검증 환경: Python 3.13.2, pytest 9.2.0, PyYAML 6.0.4. 학습자료 코드는 `verify/extract_code.py`로 **가공 없이 파일로 옮겨** 실행했습니다. `<`, `<=`, `>` 같은 비교 연산자는 모두 원문대로 남아 있었습니다(`score < row["threshold"]`, `if not 1 <= score <= 5`, `self.calls <= self.fail_times`).

### 학습자료 코드에서 발견한 문제 (Day별 본문에 상세)

| # | 문제 | 어디 | 처리 |
| --- | --- | --- | --- |
| 1 | Metric이 예외를 던지면 그 케이스가 결과 JSON에서 **통째로 사라짐**(Judge 실패 2건 → 28행) | Day 11 `test_llm.py` | 수정안을 만들어 다시 실행: 30행 유지 |
| 2 | “편차 0.1 이하” 기준은 정수 1~5 점수에서 사실상 **range 0만 통과** | Day 12~13 | 정답지에 명시 |
| 3 | 4주차 설정 키 `relevance`를 `build_metrics`는 읽지 않음(`relevancy`만 읽음) → **값이 조용히 무시**되어 기본값 0.7 적용 | Day 8 | 설계 메모에 반영 |
| 4 | `test_llm.py`의 판정은 `row["threshold"]`만 쓰므로 `threshold_map`을 바꿔도 **PASS/FAIL이 달라지지 않음**(코드 읽기로 확인) | Day 8·11 | 설계 메모에 반영 |
| 5 | “Python 3.9 이상”이라고 했지만 3주·4주 코드의 `X \| None` 표기는 3.10 이상 필요(언어 사양, 3.9에서는 실행하지 못해 `미검증`) | 사전 준비 | 3.10 이상 권장 |
| 6 | 1주차 데이터 30건에는 `context`가 전부 null이라 **Faithfulness는 11건 모두 생략**됨 | Day 8·11 | 본문에 명시 |

---

## Day 7 – DeepEval 환경 구성

### 1. 가상환경과 설치 완료, 버전 기록 (본인 환경 값)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -U deepeval pytest
deepeval --version
pip show deepeval pytest           # 버전 기록용
```

버전 기록 서식(값은 본인 환경에서 채움):

| 항목 | 값 |
| --- | --- |
| Python | 3.10 이상 권장 (3주·4주 코드의 `X \| None` 표기 때문) |
| deepeval | (pip show 결과) |
| pytest | (pip show 결과) |
| 기본 Judge 모델 | (환경에 따라 다름) |
| 실행일 | |

**체크포인트**: `deepeval --version`이 버전을 출력하고, 위 표에 실제 버전이 적혀 있으면 통과. 이 환경에서는 DeepEval을 설치하지 않아 `미검증`입니다.

### 2. 질문과 무관한 문장으로 바꿔 실패하는지 확인

학습자료의 테스트에서 `actual_output`만 바꿉니다.

```python
actual_output="오늘 점심으로 김치찌개를 먹었습니다."      # 질문과 무관한 문장
```

**기대 결과**: `AnswerRelevancyMetric` 점수가 임계값 0.5보다 낮게 나오고 `assert_test`가 `AssertionError`로 FAIL. 원래 응답은 PASS.

**체크포인트**: (1) 원래 응답 PASS, 무관한 문장 FAIL의 **전환을 직접 확인**했고 (2) 점수와 `reason`을 함께 기록했는지. 실제 점수 값은 본인 환경 값이므로 정답 수치는 없습니다.

**검증한 것(배관)**: 스텁 `deepeval`로 학습자료 `test_first.py`를 그대로 실행해 `1 passed`, 무관한 문장은 `AssertionError`가 나는 것을 확인했습니다(`tests/test_day7_first_eval.py`). 스텁 점수는 글자 2-gram 포함율이라 **실제 DeepEval 점수와 무관**합니다.

### 3. threshold를 0.9로 올렸을 때 기록

```python
metric = AnswerRelevancyMetric(threshold=0.9, include_reason=True)
```

| 기록 항목 | 설명 |
| --- | --- |
| 점수 | threshold를 바꿔도 **같은 응답이면 점수는 같다**(Judge 확률성으로 조금 흔들릴 수는 있음) |
| 판정 | 점수가 0.5 이상 0.9 미만이면 PASS → FAIL로 바뀜 |

**체크포인트**: “점수는 그대로이고 판정만 바뀐다”는 점을 문장으로 설명할 수 있으면 통과. 스텁으로 같은 응답이 0.5에서 PASS, 0.9에서 `AssertionError`가 되는 전환을 확인했습니다(`test_threshold_raise_flips_result`).

### 4. 비용 확인: LLM 호출 횟수 (본인 환경 값)

정답 수치는 없습니다. DeepEval은 Metric 한 개를 계산할 때 내부적으로 LLM을 **여러 번** 부를 수 있고(버전·Metric마다 다름, 이 환경에서 `미검증`), 그래서 호출 수를 직접 세어야 합니다.

세는 방법: (1) Judge 클라이언트에 호출 카운터/로그를 붙이거나, (2) API 제공자 콘솔의 사용량을 실행 전후로 비교.

```text
총 호출 수 ≈ 케이스 수 × Metric 수 × (Metric 1개당 호출 수)
```

가상의 예시 값: Metric당 3회라고 가정하면 30건 × 2지표 × 3 = 180회(실제 값이 아님).

**체크포인트**: 호출 수를 어떻게 셌는지(방법)와 “케이스 × Metric × Metric당 호출” 식으로 전체 실행 비용을 추정한 기록이 있으면 통과.

---

## Day 8 – LLM 평가 Metric

### 1. 1주차 데이터 5건(유형별 혼합)에 적용해 점수와 reason 출력

권장 5건: normal 2, boundary 2, invalid 1 → `TC-N-001`, `TC-N-002`, `TC-B-001`, `TC-B-002`, `TC-I-001`.

```python
import json
from pathlib import Path
from evaluators.llm_evaluator import build_metrics, to_test_case
from executor.model_runner import run_model

rows = [json.loads(l) for l in Path("datasets/llm_dataset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
picks = [r for r in rows if r["id"] in {"TC-N-001", "TC-N-002", "TC-B-001", "TC-B-002", "TC-I-001"}]
metrics = build_metrics({})
for r in picks:
    case = to_test_case(r, run_model(r["input"]))
    for name in r["metrics"]:
        if name == "faithfulness" and not case.retrieval_context:
            continue                        # context가 없으면 생략
        m = metrics[name]
        m.measure(case)
        print(r["id"], name, m.score, m.reason)
```

알아 둘 사실(실행 확인):

- 1주차 데이터의 `metrics` 이름은 `correctness / completeness / relevance / faithfulness` 네 가지뿐이며 모두 `build_metrics`의 키에 존재합니다(KeyError 없음).
- 30건 모두 `context`가 null이라 **Faithfulness는 항상 생략**됩니다. `relevance`+`faithfulness`를 쓰는 11건(`TC-N-009`, `TC-I-001`~`010`)은 실제로 Relevancy만 측정됩니다.
- `correctness`·`completeness` 두 지표는 같은 `expected_output`을 보므로 서로 비슷하게 움직이기 쉽습니다.

**체크포인트**: 5건 모두 점수와 reason이 출력되고, 유형이 섞여 있으며(`TC-I`는 relevance만 측정됨을 이해), 값은 본인 환경 값. 스텁으로 5건이 점수·reason을 채우는 배관을 확인했습니다(`test_five_mixed_rows_scored`).

### 2. 점수가 예상과 다른 건 2개 분석 (모범 답안 형식)

분류 틀과 점검 방법:

| 분류 | 판별 질문 | 점검 방법 |
| --- | --- | --- |
| Metric 문제 | 사람이 보기엔 맞는데 점수가 낮은가? 같은 입력에 점수가 흔들리는가? | 같은 입력 3회 실행, GEval `criteria` 문구 점검 |
| 데이터 문제 | `expected_output`이 모호하거나 `must_include`와 어긋나는가? | 기준 답안을 사람이 다시 읽어 보기 |
| 모델 문제 | 응답에 핵심 요소가 실제로 빠졌거나 틀렸는가? | `reason`과 `actual_output`을 문장 단위로 대조 |

모범 답안 형식(**가상의 예시이며 실제 측정값이 아님**):

| ID | 예상 | 실제 | 원인 분류 | 한 줄 분석 |
| --- | --- | --- | --- | --- |
| TC-B-001 | PASS | FAIL | 모델 문제 | 99·100·101 중 101만 다루고 100 경계를 빠뜨렸다고 reason에 적힘 |
| TC-I-003 | FAIL | PASS | Metric 문제 | “추가 질문” 응답이 질문과 관련 있다고만 보고 모호함을 되묻는 요건은 보지 않음 |

**체크포인트**: 2건 각각에 (1) 예상과 실제, (2) 3분류 중 하나, (3) 그렇게 분류한 **근거(reason 인용 또는 확인 방법)** 가 있으면 통과. 분류가 틀렸는지는 정답이 없고, 근거가 없으면 감점합니다.

### 3. threshold_map을 `config/evaluation_config.yaml`로 분리하는 설계 메모

```yaml
# config/evaluation_config.yaml (2주차 초안; 4주차 파일과 키 이름을 맞춘다)
thresholds:
  correctness: 0.80
  completeness: 0.80
  relevancy: 0.80          # 주의: 4주차 파일은 relevance, build_metrics는 relevancy를 읽는다
  faithfulness: 0.80
```

```python
import yaml
from pathlib import Path

def load_thresholds(path="config/evaluation_config.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))["thresholds"]

metrics = build_metrics(load_thresholds())
```

설계 메모에 꼭 들어가야 할 내용(실행·코드 읽기로 확인한 것):

1. **키 이름 불일치**: `build_metrics`는 `relevancy` 키만 읽습니다. `{"relevance": 0.95}`를 넘기면 값이 무시되고 기본값 0.7이 적용됩니다(`test_key_name_mismatch_relevance_vs_relevancy_silently_uses_default`로 확인). 이름을 한 곳에서 정의하거나, 모르는 키가 있으면 오류를 내게 하세요.
2. **임계값이 두 곳에 있음**: `test_llm.py`의 PASS/FAIL은 데이터의 `row["threshold"]`(1주차 데이터는 전부 0.8)로 정해집니다(코드 읽기로 확인). `test_llm.py` 안에서는 Metric 객체의 `threshold`를 판정에 쓰지 않습니다(DeepEval의 `assert_test`·`is_successful()` 경로에서만 의미가 있음). 설정 파일로 분리할 때 **판정에 쓰는 임계값을 한 곳으로** 정해야 합니다.
3. 기본값(0.7, 0.8)은 코드에 남기지 말고 설정 파일이 없으면 오류가 나게 할지 결정합니다.
4. 설정 파일에는 임계값 외에 모델명, Judge 모델명도 기록(Day 9 설계 포인트).

**체크포인트**: 설정 파일 예시, 로딩 코드, 위 1·2번 같은 **불일치 위험 최소 1개**가 적혀 있으면 통과.

---

## Day 9 – LLM-as-a-Judge 직접 구현

학습자료의 `judge.py`를 그대로 옮겨 `call_llm`만 가짜로 바꿔 검증했습니다(`tests/test_day9_judge.py`, 아래 확정 정답은 모두 실행 결과).

```python
# week2/evaluators/judge.py
# evaluators/judge.py
import json, re, time
from pathlib import Path

PROMPT = """당신은 엄격한 QA 평가자입니다.
[질문]\n{question}\n
[기준 답안]\n{expected}\n
[평가 대상 답변]\n{answer}\n
평가 기준: {criteria}
채점 순서: (1) 답변의 핵심 주장 나열 (2) 기준 답안과 비교 (3) 1~5 정수 점수 결정.
반드시 JSON만 출력: {{"reason": "...", "score": <1-5>}}
"""

def call_llm(prompt: str) -> str:
    """사용하는 LLM API로 교체. temperature는 0으로 고정."""
    raise NotImplementedError

def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)      # 코드블록·잡소리 제거
    if not m:
        raise ValueError("JSON 없음")
    data = json.loads(m.group())
    score = int(data["score"])
    if not 1 <= score <= 5:
        raise ValueError(f"범위 밖 점수: {score}")
    return {"reason": str(data.get("reason", "")), "score": score}

def judge(question, expected, answer, criteria, retries=2) -> dict:
    prompt = PROMPT.format(question=question, expected=expected,
                           answer=answer, criteria=criteria)
    last_err = None
    for attempt in range(retries + 1):
        try:
            result = parse_json(call_llm(prompt))
            result["normalized"] = (result["score"] - 1) / 4     # 1~5 → 0~1
            return result
        except Exception as e:          # 파싱 실패·API 오류 모두 재시도
            last_err = e
            time.sleep(1 + attempt)
    return {"reason": f"Judge 실패: {last_err}", "score": None, "normalized": None}

def save(results: list, path="results/judge_results.json"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
```

### 1. call_llm 구현, 5건 채점, results/judge_results.json 저장

`call_llm`은 사용하는 제공자에 맞게 교체합니다. 아래는 **미검증 예시**(이 환경에서 실제 API를 호출하지 않음)입니다. Judge 모델은 평가 대상 모델과 다른 것을 권장하고 모델명은 환경변수로 받습니다.

```python
import os

def call_llm(prompt: str) -> str:
    from anthropic import Anthropic              # pip install anthropic, ANTHROPIC_API_KEY 환경변수
    client = Anthropic()
    resp = client.messages.create(model=os.environ["JUDGE_MODEL"], max_tokens=512, temperature=0,
                                  messages=[{"role": "user", "content": prompt}])
    return resp.content[0].text
```

5건 채점·저장 스크립트(가짜 `call_llm`으로 같은 흐름을 검증함):

```python
import json
from pathlib import Path
from evaluators.judge import judge, save
from executor.model_runner import run_model

rows = [json.loads(l) for l in Path("datasets/llm_dataset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][:5]
results = []
for r in rows:
    res = judge(r["input"], r["expected_output"], run_model(r["input"]), criteria="핵심 요소 포함 여부와 사실 일치")
    results.append({"id": r["id"], **res})
save(results)                                 # results/judge_results.json
```

**확정 정답(실행 확인)**: 아래 동작이 모두 테스트로 통과했습니다.

| 동작 | 확인 결과 |
| --- | --- |
| 코드블록 속 JSON 파싱 | ```` ```json {...} ``` ````에서 `{"reason": "핵심 포함", "score": 4}` 추출 |
| 범위 밖 점수 거부 | 0, 6, −1 → `ValueError("범위 밖 점수: …")` |
| JSON 없는 응답 | `ValueError("JSON 없음")` |
| 정규화 1~5 → 0~1 | 1→0.0, 2→0.25, 3→0.5, 4→0.75, 5→1.0 |
| Judge 실패 | `score=None`, `normalized=None`(0이 아님), reason `Judge 실패: …`, 호출은 `retries=2`라서 **총 3회** |
| 재시도 후 성공 | 1회 실패 뒤 성공, 호출 2회 |
| `reason` 누락 | `""`로 채움 |
| 프롬프트의 JSON 예시 | `{{ }}` 이스케이프 덕에 `{"reason": "...", "score": <1-5>}`가 그대로 출력됨 |
| 저장 | `ensure_ascii=False`로 한글 그대로 저장, 실패 건은 `"normalized": null`로 기록 |

학습자료 코드는 오류 없이 그대로 실행됐고 수정이 필요하지 않았습니다. 한 가지 **주의**: Judge가 지속적으로 실패하면 `time.sleep(1 + attempt)` 때문에 한 건당 약 6초(1+2+3초, 마지막 실패 뒤에도 잠듦)가 더 걸립니다(테스트에서는 sleep을 비활성화).

**체크포인트**: `results/judge_results.json`에 5건이 있고, 실패한 건은 점수 0이 아니라 `null`이며, `reason`이 저장되어 있으면 통과. 점수 자체는 본인 환경 값.

### 2. 동일 입력 3회 채점해 점수 편차 측정 (확정 정답: 계산식)

```python
from evaluators.consistency import consistency, within_tolerance

consistency([4, 3, 4])   # {'n': 3, 'mean': 3.667, 'range': 1, 'range_normalized': 0.25}
consistency([5, 5, 5])   # {'n': 3, 'mean': 5,     'range': 0, 'range_normalized': 0.0}
consistency([3, 2, 4])   # {'n': 3, 'mean': 3.0,   'range': 2, 'range_normalized': 0.5}
```

```python
# week2/evaluators/consistency.py
"""Day 9 실습 2번(3회 채점 편차) 보조 함수. 학습자료에 없는 새 코드."""
from statistics import mean


def consistency(scores: list) -> dict:
    """1~5 정수 점수 목록의 편차. range_normalized는 0~1 정규화(÷4) 기준."""
    rng = max(scores) - min(scores)
    return {"n": len(scores), "mean": round(mean(scores), 3),
            "range": rng, "range_normalized": rng / 4}


def within_tolerance(scores: list, tol: float = 0.1) -> bool:
    return consistency(scores)["range_normalized"] <= tol


def pass_fail_agreement(human: list, judge: list) -> float:
    """Day 12~13 사람-Judge 일치율: Pass/Fail(bool)이 같은 비율. 평가 오류(None)가 있는 건은 비교에서 제외한다."""
    pairs = [(h, j) for h, j in zip(human, judge) if j is not None]
    return sum(h == j for h, j in pairs) / len(pairs) if pairs else 0.0
```

| 3회 점수 | 평균 | range(최대−최소) | 0~1 정규화 range | “0.1 이하” 통과? |
| --- | --- | --- | --- | --- |
| `[4, 3, 4]` | 3.667 | 1 | 0.25 | 아니오 |
| `[5, 5, 5]` | 5.0 | 0 | 0.0 | 예 |
| `[3, 2, 4]` | 3.0 | 2 | 0.5 | 아니오 |

**핵심**: 1~5 정수를 0~1로 정규화하면 **1점 차이가 0.25**입니다. 따라서 학습자료의 “편차 0.1 이하” 기준은 정수 점수에서는 **range 0(3회 모두 같은 점수)만 통과**합니다. 가능한 3회 조합 125개를 모두 돌려 `range == 0`일 때만 통과함을 확인했습니다(`test_integer_scores_pass_point_one_tolerance_only_when_range_is_zero`). 그러므로 Judge 점수에 이 기준을 쓰려면 (a) “range 0 또는 1 이하”처럼 정수 단위로 기준을 다시 정하거나, (b) GEval처럼 연속 점수를 쓰는 Metric에만 0.1을 적용하세요.

**체크포인트**: 케이스별로 3회 점수·평균·range를 기록했고, “정수 점수에서 0.1 기준은 사실상 range 0”이라는 점을 설명할 수 있으면 통과.

### 3. DeepEval GEval 결과와 직접 만든 Judge 결과 비교 (본인 환경 값)

정답 수치는 없습니다. 비교 표와 **차이 원인 체크리스트**가 핵심입니다.

| 케이스 | GEval 점수(0~1, 연속) | Judge 정규화 점수(0, .25, .5, .75, 1) | Pass/Fail 일치 | 차이 원인 |
| --- | --- | --- | --- | --- |

차이의 일반적 원인:

1. **점수 척도**: GEval은 연속값, 직접 만든 Judge는 5단계 정수 → 같은 판단도 값이 다름. 비교는 점수 대신 **Pass/Fail 일치율**로.
2. **프롬프트·기준 문구**: GEval은 `criteria`를 내부 프롬프트로 변환, 직접 만든 Judge는 `PROMPT`의 “채점 순서” 사용.
3. **Judge 모델·온도**: 같은 모델인지, temperature 0인지 기록.
4. **입력 필드**: GEval은 `evaluation_params`에 넣은 필드만 보고, Judge는 질문·기준 답안·답변을 모두 봄.
5. **임계값**: Judge 정규화 0.75(4점)는 임계값 0.8에서 FAIL임에 주의(4점이 PASS인지 정책을 정해야 함).

**체크포인트**: 최소 3건 이상 비교하고, 차이를 위 원인 중 어디에 해당하는지 근거와 함께 적었으면 통과.

---

## Day 10 – Ragas로 RAG 평가

### 1. RAG 평가용 데이터 10건 구성

필드는 `question / answer / contexts / reference`에 **정답 문서 ID**를 더하는 형태를 권장합니다.

```json
{"id": "R-01", "question": "비밀번호 최소 길이는?", "answer": "8자 이상입니다.", "contexts": ["DOC-01: 비밀번호는 8자 이상..."], "reference": "8자 이상", "relevant_doc_ids": ["DOC-01"], "retrieved_doc_ids": ["DOC-01", "DOC-07", "DOC-03", "DOC-09", "DOC-02"]}
```

**체크포인트**: 10건 모두에 `relevant_doc_ids`(정답 문서)가 있고, 정답 문서가 1개인 건과 2개 이상인 건이 섞여 있으며, 검색이 실패하는 건(정답 문서가 아예 안 나옴)이 최소 1건 있으면 통과. 아래 recall/precision 확정 정답은 **연습용 가상 검색 결과 10건** 기준입니다(실제 시스템 값이 아님).

Ragas 코드(`rag_evaluator.py`)는 `ragas`, `langchain_openai`가 필요해서 이 환경에서는 구문 확인만 했고 **실행은 `미검증`**입니다. 학습자료도 “버전에 따라 API가 다르다”고 밝히므로 `pip show ragas`로 버전을 기록하세요.

### 2. Ragas 3개 Metric 실행 후 ‘검색 문제’와 ‘생성 문제’로 실패 건 분류

Ragas 점수는 **본인 환경 값**입니다. 분류 규칙은 학습자료의 해석 패턴을 코드로 옮겨 검증했습니다.

```python
# week2/evaluators/diagnose.py
"""Day 10 실습 2번: 실패 건을 검색 문제/생성 문제로 나누는 단순 규칙. 학습자료에 없는 새 코드."""


def classify_failure(context_recall: float, faithfulness: float,
                     recall_min: float = 0.7, faith_min: float = 0.8) -> str:
    if context_recall < recall_min:
        return "검색 문제"          # 근거를 못 가져옴: 청킹·임베딩·인덱싱·top-k
    if faithfulness < faith_min:
        return "생성 문제"          # 근거는 가져왔는데 답변이 벗어남: 환각·프롬프트
    return "정상 또는 기타"
```

| 증상 | 분류 | 의심할 것 |
| --- | --- | --- |
| Context Recall 낮음 | **검색 문제** | 청킹 전략, 임베딩, 인덱싱 누락 |
| Recall 높음 + Faithfulness 낮음 | **생성 문제** | 환각, 근거 사용을 강제하지 않는 프롬프트 |
| Context Precision만 낮음 | 검색(랭킹) 문제 | top-k 설정, 리랭커 |

(`classify_failure(0.0, 0.9)` → 검색 문제, `(1.0, 0.4)` → 생성 문제, `(1.0, 0.9)` → 정상 또는 기타로 확인)

아래 가상 데이터에서는 `R-09`가 검색 문제입니다(정답 문서가 한 번도 안 나옴). `R-05`, `R-10`은 k=3에서 못 찾고 k=5에서 찾으므로 **랭킹 문제**(리랭커·top-k 조정)로 분류합니다.

**체크포인트**: 실패 건마다 분류와 **근거 지표**(예: “Recall 0.0 → 검색”)가 있고, “검색이 틀리면 생성 Metric 점수를 보고 모델을 탓하면 안 된다”는 순서를 지켰으면 통과.

### 3. recall_at_k를 k=1, 3, 5로 바꿔 결과 차이 기록 (확정 정답, 가상 데이터)

연습용 가상 검색 결과 10건(정답 문서가 검색 결과에서 몇 위에 있는지):

| ID | 정답 문서 수 | 정답 문서 순위 | 비고 |
| --- | --- | --- | --- |
| R-01 | 1 | 1 | |
| R-02 | 1 | 2 | |
| R-03 | 1 | 3 | |
| R-04 | 1 | 2 | |
| R-05 | 1 | 5 | 랭킹 문제 |
| R-06 | 2 | 1, 2 | |
| R-07 | 2 | 1, 3 | |
| R-08 | 2 | 2, 3 | |
| R-09 | 1 | (10위 안에 없음) | **검색 문제** |
| R-10 | 2 | 4, 5 | 랭킹 문제 |

실행 결과(10건 평균, `recall_at_k` / `precision_at_k` 학습자료 코드 그대로):

| k | recall@k | precision@k |
| --- | --- | --- |
| 1 | 0.200 | 0.300 |
| 3 | 0.700 | 0.333 |
| 5 | 0.900 | 0.260 |

읽는 법:

- k를 늘리면 recall은 계속 오르지만(0.2 → 0.7 → 0.9) precision은 0.3 → 0.333 → 0.26으로 **k=3 부근에서 가장 높고 k=5에서 내려갑니다**. k를 키울수록 잡음 문서가 늘어 precision은 결국 떨어지는 맞바꿈 관계입니다.
- **R-09는 k=1·3·5·10 모두 recall 0.0**입니다. k를 늘려도 해결되지 않으니 top-k 문제가 아니라 청킹·임베딩 문제로 분류합니다.
- 정답 문서가 1개뿐인 건은 **precision@5의 상한이 0.2**입니다(1/5). precision이 낮다고 무조건 검색이 나쁜 것이 아닙니다(단일 정답 건에서 5개를 가져오면 최대 0.2).
- `recall_at_k`는 정답 집합이 비어 있으면 1.0을 돌려줍니다. 정답 문서 ID가 빠진 데이터가 있으면 **항상 통과**처럼 보이니 데이터 검증이 필요합니다. `precision_at_k`는 결과가 비어도 0으로 나눗셈 오류가 나지 않습니다(0.0).

```python
# week2/evaluators/retrieval_metrics.py
def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int = 5) -> float:
    if not relevant_ids:
        return 1.0
    return len(set(retrieved_ids[:k]) & relevant_ids) / len(relevant_ids)

def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int = 5) -> float:
    top = retrieved_ids[:k]
    return len([d for d in top if d in relevant_ids]) / max(len(top), 1)
```

**체크포인트**: k별 표가 있고, “recall은 오르고 precision은 어느 지점부터 내려간다”와 “k를 늘려도 안 되는 건은 검색 자체 문제”를 설명했으면 통과.

### 4. 주의: 데이터 10건의 해석

**체크포인트**: 0.9와 0.85 같은 차이를 “개선/악화”로 해석하지 않고 “큰 경향”(예: k=1에서 recall이 매우 낮음, 특정 건이 끝까지 못 찾음)만 적었으면 통과. 10건에서는 한 건이 완전히 바뀌면(찾음 ↔ 못 찾음) 평균 recall이 0.1 움직입니다.

---

## Day 11 – Pytest 자동화

학습자료의 `conftest.py`, `test_llm.py`를 **그대로** 옮겨 가짜 모델(`run_model`)·가짜 Metric(deepeval 스텁)으로 별도 pytest 프로세스에서 실행했습니다(`tests/test_day11_pipeline.py`).

### 1. executor/model_runner.py의 run_model 구현

실제 시스템 호출로 교체하는 자리입니다(아래는 **미검증 예시**).

```python
# executor/model_runner.py
import os, requests

def run_model(question: str) -> str:
    r = requests.post(os.environ["TARGET_URL"], json={"question": question}, timeout=30)
    r.raise_for_status()
    return r.json()["answer"]
```

검증용으로는 1주차 기준 답안을 그대로 돌려주는 가짜 모델(`verify/week2/executor/model_runner.py`)을 썼습니다. 이 가짜 모델에서는 모든 Metric이 만점이라야 하므로 스텁 Metric도 “기준 답안 대비 글자 2-gram 포함율”로 채점합니다(의미 판단이 아님).

**체크포인트**: `run_model(질문) → 문자열` 한 가지 형태이고, 타임아웃과 오류 처리 정책(예외 전파 vs 빈 응답)이 정해져 있으면 통과.

### 2. 30건 전체를 parametrize로 실행, results/에 JSON 생성 (확정 정답)

| 확인 | 결과 |
| --- | --- |
| `pytest tests/test_llm.py --collect-only` | **30 tests collected** |
| 정상 실행 | **30 passed**, `results/llm_eval_<시각>.json` **30행**, 전부 `"passed": true` |
| `-k "TC-N"` | **10/30 tests collected (20 deselected)** — normal 10건만 |
| `--lf` | 직전 2건 실패 후 `--lf` → **2 passed, 28 deselected**(실패 건만 재실행) |

### 3. 일부러 기준 답안을 바꿔 FAIL과 JSON 기록 확인 (확정 정답)

데이터의 모든 `expected_output`을 `"ZZZ 전혀 다른 기준 답안 QQQ"`로 바꿔 실행했습니다.

- 결과: **30 failed**, JSON도 **30행 모두 `"passed": false`**. FAIL도 JSON에 남는다는 점을 확인했습니다.
- JSON 한 행의 실제 모양:

```json
{"id": "TC-N-001", "category": "normal", "scores": {"correctness": 0.0, "completeness": 0.0},
 "threshold": 0.8, "passed": false, "actual_output": "정상 로그인, 비밀번호 틀림, 비밀번호 7자(경계), 빈 입력에 대한 TC"}
```

(점수는 스텁 계산값이며 실제 DeepEval 점수와 무관)

### 4. 실패 시 메시지가 원인을 바로 알 수 있는지 점검

실제 출력된 메시지(스텁):

```text
AssertionError: TC-N-001 FAIL: correctness=0.0, completeness=0.0
AssertionError: TC-I-001 FAIL: relevance=0.091
```

점검 결과: 케이스 ID, 실패한 지표, 점수는 보입니다. 부족한 점은 (1) **임계값**이 없어 얼마나 모자란지 모르고, (2) **reason**(Metric이 알려주는 사유)이 없으며, (3) `actual_output`이 JSON에만 있다는 것입니다. 개선안:

```python
failed.append(f"{name}={m.score} (< {row['threshold']}) reason={getattr(m, 'reason', '')}")
```

**체크포인트**: ID·지표·점수가 메시지에 있고, 개선할 점 1개 이상을 구체적으로 적었으면 통과.

### ⚠ 결함: Metric 예외 시 케이스가 결과 JSON에서 사라짐 (확정, 수정 후 재검증)

Judge/Metric 호출이 예외를 던지는 건을 2개(`TC-N-001`, `TC-B-003`) 만들어 학습자료 `test_llm.py`를 실행했습니다.

| | 학습자료 원본 | 수정본 |
| --- | --- | --- |
| pytest 결과 | 28 passed, 2 failed | 28 passed, 2 failed |
| 결과 JSON 행 수 | **28행** (실패한 2건이 **통째로 사라짐**) | **30행** (2건은 `"passed": null`, `errors` 기록) |

원인: `m.measure(case)`에서 예외가 나면 `results_sink.append(...)`에 도달하기 전에 테스트가 죽습니다. 4주차에서 JSON·DB로 이력을 비교하므로 “평가 실패한 케이스가 데이터에서 사라지는 것”은 회귀 비교를 왜곡합니다(품질이 나쁜 케이스가 비교에서 빠지면 오히려 좋아 보임).

수정안(`verify/week2/fixed/tests/test_llm_fixed.py`): `measure`를 `try/except`로 감싸 `passed: None`과 `errors`를 기록하고, **오류 assert를 FAIL assert보다 먼저** 둡니다. `m.score is None`도 평가 오류로 취급합니다.

```python
# week2/fixed/tests/test_llm_fixed.py
# 수정본: Metric 예외가 나도 결과 JSON에서 케이스가 사라지지 않게 한다.
# 학습자료 test_llm.py와 달라진 곳은 try/except, errors 필드, passed=None, assert 순서뿐이다.
import json, pytest
from pathlib import Path
from deepeval.test_case import LLMTestCase
from evaluators.llm_evaluator import build_metrics, to_test_case
from executor.model_runner import run_model        # 대상 AI 호출 함수(직접 구현)

DATASET = Path("datasets/llm_dataset.jsonl")
ROWS = [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()]

@pytest.mark.parametrize("row", ROWS, ids=[r["id"] for r in ROWS])
def test_llm_quality(row, results_sink):
    actual = run_model(row["input"])
    case = to_test_case(row, actual)
    metrics = build_metrics({})

    scores, failed, errors = {}, [], []
    for name in row["metrics"]:
        if name == "faithfulness" and not case.retrieval_context:
            continue
        m = metrics[name]
        try:
            m.measure(case)
        except Exception as e:                      # 평가 오류는 품질 FAIL과 구분해서 기록
            scores[name] = None
            errors.append(f"{name}: {type(e).__name__}: {e}")
            continue
        scores[name] = m.score
        if m.score is None:
            errors.append(f"{name}: score is None")
        elif m.score < row["threshold"]:
            failed.append(f"{name}={m.score}")

    results_sink.append({"id": row["id"], "category": row["category"],
                         "scores": scores, "threshold": row["threshold"],
                         "passed": None if errors else not failed,   # None = 측정 불가
                         "errors": errors, "actual_output": actual})
    assert not errors, f"{row['id']} EVAL ERROR: {'; '.join(errors)}"   # 오류를 FAIL보다 먼저 검사
    assert not failed, f"{row['id']} FAIL: {', '.join(failed)}"
```

수정본의 JSON(오류 건 일부):

```json
{"id": "TC-N-001", "scores": {"correctness": null, "completeness": null}, "passed": null,
 "errors": ["correctness: RuntimeError: stub judge failure", "completeness: RuntimeError: stub judge failure"]}
```

수정본도 정상 실행 시 30 passed·30행임을 확인했습니다(`test_fix_normal_and_wrong_reference_unchanged`).

---

## Day 12~13 – 보완, 비교, 정리

### 평가기 신뢰도 점검 4종

| 점검 | 기준(시작값) | 정답지의 모범 답안 / 확정 값 |
| --- | --- | --- |
| 재현성 | 편차 0.1 이하 | 정수 Judge 점수에서는 range 0만 통과(Day 9 참조). **확정**. 연속 점수(GEval)는 0.1 적용 가능, 값은 본인 환경 |
| 사람-Judge 일치 | Pass/Fail 일치 80% 이상 | 10건 중 **8건 이상 일치**해야 통과. 계산식은 아래 코드. 일치율 값은 본인 환경 |
| 민감도 | 의도한 FAIL 100% 탐지 | 가짜 모델·스텁으로 **30/30 FAIL 탐지**(배관 확인). 실제 Metric/Judge의 탐지율은 본인 환경 |
| 비용·시간 | 전체 실행 시간·호출 비용 기록 | 본인 환경 값. “케이스 × Metric × 호출 수”로 추정한 값과 실제를 비교 |

사람-Judge 일치율 계산(확정, 가상의 예시 값으로 8/10 = 0.8 확인):

```python
def pass_fail_agreement(human: list, judge: list) -> float:
    pairs = [(h, j) for h, j in zip(human, judge) if j is not None]   # 평가 오류(None)는 분모에서 제외
    return sum(h == j for h, j in pairs) / len(pairs) if pairs else 0.0
```

**체크포인트**: 4개 점검 모두 “측정 방법, 값(또는 값을 못 구한 이유), 기준 충족 여부”가 적혀 있으면 통과. 기준값은 시작점일 뿐이라 기준이 맞지 않으면 근거와 함께 조정해도 됩니다.

### 평가 결과 분석 문서 1페이지 (모범 답안 형식)

아래 숫자는 **가상의 예시 값**입니다(실제 측정 아님). 형식과 “무엇을 써야 하는지”가 체크포인트입니다.

```markdown
# 2주 차 평가 결과 분석
## 1. 실행 조건
- 대상 모델: my-model-v1 / 프롬프트: p1 / Judge: judge-model-x(대상과 다른 모델) / deepeval 3.x.x / 2026-12-13
## 2. 전체 결과
- 총 30건, PASS 24, FAIL 5, 평가 오류 1 (오류는 FAIL에 합치지 않음)
- Metric별 평균: correctness 0.82, completeness 0.79, relevance 0.88
## 3. 유형별 결과
| 유형 | 건수 | PASS율 |
| normal | 10 | 90% |  | boundary | 10 | 70% |  | invalid | 10 | 80% |
## 4. 실패 분석
- TC-B-004: correctness 0.55, 원인 분류 = 모델(경계값 TC 누락)
## 5. 평가기 신뢰도
- 재현성: 3회 range 0 비율 70%, 사람-Judge 일치 8/10 (80%)
## 6. 개선 과제
- 경계값 TC 프롬프트 보강, 평가 오류 1건의 Judge 재시도 정책 확인
```

**체크포인트**: (1) 실행 조건에 모델·Judge·라이브러리 버전이 있고, (2) **평가 오류를 FAIL과 분리**했고, (3) 유형별 PASS율, (4) 실패 건마다 원인 분류(모델/검색/데이터/Judge), (5) 신뢰도 수치와 개선 과제가 있으면 통과.

### 2주 차 종료 전 점검 4항목

| 항목 | 정답지 기준 |
| --- | --- |
| 30건이 pytest로 자동 실행되고 결과 JSON이 저장된다 | 30 collected / 30 행 JSON (확정, 스텁 기준) |
| 검색 문제와 생성 문제를 구분해 설명할 수 있다 | Day 10 분류 표와 R-09/R-05 예시 |
| 같은 데이터를 3회 실행해 점수 편차를 설명할 수 있다 | Day 9 range·정규화 표 |
| 평가 결과 분석 문서 1페이지 작성 | 위 형식 충족 |

---

## 이 정답지의 검증 범위 요약

- **실행으로 확인**: Judge 모듈(파싱·범위·정규화·실패 None·재시도·저장), 편차 계산, recall/precision@k(가상 데이터), pytest 배관(수집 30·통과 30·JSON 30행·`-k` 10건·`--lf`·기준 답안 변경 시 30 FAIL), 결함과 수정안(28행 → 30행), 설정 키 불일치.
- **미검증**: DeepEval(`AnswerRelevancyMetric`, `GEval`, `FaithfulnessMetric`)의 실제 점수와 호출 횟수, Ragas 실행, 실제 LLM API(`call_llm`, `run_model` 예시), Python 3.9 호환성.
