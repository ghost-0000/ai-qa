# AIQA 2주 차 학습 자료 – LLM·RAG 평가 자동화

Dec 1, 2026 · @PEG2\_C1

## 2주 차 개요

이번 주에는 1주 차 Golden Dataset을 읽어 **모델 응답 생성 → Metric 채점 → Pass/Fail 판정 → JSON 저장**까지 자동으로 돌아가는 평가 프로그램을 만듭니다. DeepEval과 Ragas는 도구일 뿐이므로, 점수가 어떻게 나오는지 이해하는 것이 더 중요합니다.

| 날짜 | 주제 | 하루 결과물 |
| --- | --- | --- |
| 12/7 (월) | DeepEval 환경 구성 | 첫 평가 실행 성공 |
| 12/8 | LLM Metric | Metric 3종 평가 코드 |
| 12/9 | LLM-as-a-Judge 구현 | 직접 만든 Judge 모듈 |
| 12/10 | Ragas | Context Precision/Recall 결과 |
| 12/11 | Pytest 자동화 | parametrize 테스트 + 결과 JSON |
| 12/12\~13 | 보완 | 모듈 정리, 결과 비교 문서 |

**주차 산출물:** LLM Evaluation Module · RAG Evaluation Module · Pytest 자동화 코드 · 평가 결과 JSON · 평가 결과 분석 문서

### 사전 준비와 주의사항

- Python 3.9 이상 가상환경을 쓰고, 레포지토리는 4주 차 확장을 고려해 `AIQA_Platform/` 구조(학습 계획서 5장)로 시작합니다.
- DeepEval과 Ragas의 기본 채점 모델은 LLM API를 호출하므로 **API 키와 비용**이 필요합니다. 키는 코드에 넣지 말고 환경변수로 설정하세요. 학습용이라면 데이터셋 30건 중 5건으로 먼저 돌리면 비용을 아낄 수 있습니다.
- 두 라이브러리 모두 **버전별로 API가 자주 바뀝니다**. 설치 후 `pip show deepeval ragas`로 버전을 기록하고, 아래 코드가 오류를 내면 공식 문서의 해당 버전 페이지를 기준으로 수정하세요. 이 자료의 코드는 실행해 검증하지 못했습니다.

```text
AIQA_Platform/
├── datasets/llm_dataset.jsonl      # 1주 차 산출물
├── evaluators/                     # llm_evaluator.py, rag_evaluator.py
├── executor/model_runner.py        # 대상 AI 호출
├── tests/                          # test_llm.py, test_rag.py
└── results/                        # 평가 결과 JSON
```

## Day 7 (12/7) – DeepEval 환경 구성

DeepEval은 Pytest 스타일로 LLM 응답을 테스트하는 프레임워크입니다. 핵심 구조는 세 가지만 알면 됩니다: **LLMTestCase**(입력·실제 응답·기대 응답을 담는 그릇) → **Metric**(채점 기준, threshold 포함) → **assert\_test / evaluate**(실행과 판정).

### 환경 구성

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -U deepeval pytest
export OPENAI_API_KEY="..."        # 기본 Judge 모델이 OpenAI일 때. Windows: set / $env:
deepeval --version
```

`deepeval --version`이 버전을 출력하면 설치 완료입니다.

### 첫 평가 실행

```python
# tests/test_first.py
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase

def test_answer_relevancy():
    metric = AnswerRelevancyMetric(threshold=0.5, include_reason=True)
    case = LLMTestCase(
        input="비밀번호 재설정 방법을 알려줘",
        actual_output="로그인 화면에서 '비밀번호 찾기'를 누른 뒤 가입 이메일로 받은 링크로 재설정합니다.",
    )
    assert_test(case, [metric])
```

```bash
deepeval test run tests/test_first.py      # DeepEval 전용 실행(요약 출력)
pytest tests/test_first.py -s              # 일반 pytest로도 실행 가능
```

노트북 같은 환경에서는 pytest 없이 `metric.measure(case)` 후 `metric.score`, `metric.reason`을 출력해 점수와 사유를 확인할 수도 있습니다.

### 오늘의 실습

- [ ] 가상환경과 설치 완료, 버전 기록
- [ ] 위 테스트를 실행하고, actual\_output을 질문과 무관한 문장으로 바꿔 실패하는지 확인
- [ ] threshold를 0.9로 올려 결과가 어떻게 달라지는지 기록
- [ ] 비용 확인: 한 번 실행에 LLM이 몇 번 호출되는지 대략 세어 보기

## Day 8 (12/8) – LLM 평가 Metric

Metric마다 **필요한 입력이 다릅니다**. 어떤 Metric이 어떤 필드를 필요로 하는지 알아 두면 데이터셋을 설계할 때 도움이 됩니다.

| Metric | 무엇을 보는가 | 필요 입력 | DeepEval 구현 |
| --- | --- | --- | --- |
| Answer Relevancy | 답변이 질문에 맞는가 | input, actual\_output | AnswerRelevancyMetric |
| Answer Correctness | 기대 답과 사실적으로 일치하는가 | input, actual\_output, expected\_output | GEval(기준 직접 정의) |
| Faithfulness | 답변이 근거 문서와 모순·지어냄 없이 일치하는가 | input, actual\_output, retrieval\_context | FaithfulnessMetric |

이 중 Correctness는 이름이 같은 전용 Metric이 없는 경우가 많아, 자연어 기준을 주고 채점시키는 **GEval**로 만드는 방식이 일반적입니다. 1주 차에 정한 평가 기준이 그대로 지시문이 됩니다.

```python
# evaluators/llm_evaluator.py
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

def build_metrics(threshold_map: dict):
    correctness = GEval(
        name="Correctness",
        criteria="actual_output이 expected_output과 사실적으로 일치하는지 평가한다. "
                 "핵심 요소가 빠지거나 사실과 다른 내용이 있으면 감점한다.",
        evaluation_params=[LLMTestCaseParams.INPUT,
                           LLMTestCaseParams.ACTUAL_OUTPUT,
                           LLMTestCaseParams.EXPECTED_OUTPUT],
        threshold=threshold_map.get("correctness", 0.7),
    )
    relevancy = AnswerRelevancyMetric(threshold=threshold_map.get("relevancy", 0.7),
                                      include_reason=True)
    faithfulness = FaithfulnessMetric(threshold=threshold_map.get("faithfulness", 0.8),
                                      include_reason=True)
    completeness = GEval(
        name="Completeness",
        criteria="expected_output의 핵심 요소가 actual_output에 빠짐없이 포함되었는지 평가한다.",
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT,
                           LLMTestCaseParams.EXPECTED_OUTPUT],
        threshold=threshold_map.get("completeness", 0.7),
    )
    # 1주 차 데이터셋의 metrics 이름(relevance)과 일치시키기 위해 별칭을 함께 등록
    return {"correctness": correctness, "completeness": completeness,
            "relevance": relevancy, "relevancy": relevancy,
            "faithfulness": faithfulness}

def to_test_case(row: dict, actual_output: str) -> LLMTestCase:
    ctx = [row["context"]] if row.get("context") else None
    return LLMTestCase(
        input=row["input"],
        actual_output=actual_output,
        expected_output=row["expected_output"],
        retrieval_context=ctx,          # Faithfulness에 필요(없으면 해당 Metric 생략)
    )
```

버전이 높은 DeepEval에서는 `LLMTestCaseParams` 이름이 바뀔 수 있습니다(일부 최신 문서에는 `SingleTurnParams`로 소개됨). import 오류가 나면 설치한 버전의 공식 예제를 확인하세요.

### 해석 연습: 낮은 점수가 나왔을 때

| 증상 | 유력한 원인 | 점검 방법 |
| --- | --- | --- |
| Correctness만 낮음 | 핵심 요소 누락 또는 기준 답안 자체의 문제 | reason과 expected\_output 비교 |
| Relevancy만 낮음 | 질문 의도와 다른 답, 군더더기 설명 | 답변의 문장별 관련성 확인 |
| Faithfulness만 낮음 | 근거에 없는 주장(환각) 또는 context 구성 오류 | reason의 근거 없는 주장 확인 |

### 오늘의 실습

- [ ] 1주 차 데이터 5건(유형별 혼합)에 위 함수를 적용해 점수와 reason을 출력
- [ ] 점수가 예상과 다른 건 2개를 골라, 다른 이유를 한 줄씩 분석(Metric 문제 / 데이터 문제 / 모델 문제)
- [ ] threshold\_map을 설정 파일(`config/evaluation_config.yaml`)로 분리할 설계 메모 작성

## Day 9 (12/9) – LLM-as-a-Judge 직접 구현

프레임워크 없이 Judge를 직접 만들면 DeepEval이 내부에서 하는 일(프롬프트 조립 → 호출 → JSON 파싱 → 재시도)을 이해할 수 있고, 프레임워크가 지원하지 않는 맞춤 기준도 추가할 수 있습니다. 아래 코드의 `call_llm`만 사용하는 제공자(OpenAI, Anthropic 등)에 맞게 바꾸면 나머지는 그대로 쓸 수 있습니다.

```python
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

### 설계 포인트

- Judge 실패(파싱 오류·API 오류)는 점수 0이 아니라 \*\*별도 상태(None)\*\*로 기록해야 품질 저하와 평가 실패를 구분할 수 있습니다.
- 1\~5 점수를 0\~1로 정규화해 두면 DeepEval·Ragas 점수와 한 표에서 비교할 수 있습니다.
- 평가 대상 모델과 Judge 모델이 같으면 자기 선호가 생길 수 있으므로 가능하면 다른 모델을 쓰고, 실험 기록에 Judge 모델명을 남깁니다.
- 사유(reason)를 저장해 두면 이후 회귀 분석 때 ‘왜 점수가 내려갔는지’를 추적할 수 있습니다.

### 오늘의 실습

- [ ] call\_llm을 구현해 데이터 5건을 채점하고 results/judge\_results.json에 저장
- [ ] 동일 입력을 3회 채점해 점수 편차 측정(Consistency 지표의 시초)
- [ ] DeepEval GEval 결과와 직접 만든 Judge 결과를 비교하고 차이의 원인 기록

## Day 10 (12/10) – Ragas로 RAG 평가

RAG는 ‘검색(Retriever) → 생성(Generator)’ 두 단계라, 품질 문제가 어느 단계에서 생겼는지 나눠 봐야 합니다. 검색이 틀리면 생성은 아무리 좋은 모델도 살릴 수 없습니다.

| 단계 | Metric | 질문 | 낮을 때 의심할 것 |
| --- | --- | --- | --- |
| 검색 | Context Precision | 가져온 문서 중 관련 있는 문서가 상위에 있는가 | 검색 잡음, 랭킹, top-k 설정 |
| 검색 | Context Recall | 정답에 필요한 근거를 빠짐없이 가져왔는가 | 청킹 전략, 임베딩, 인덱싱 누락 |
| 생성 | Faithfulness | 답변이 가져온 근거에만 기대는가 | 환각, 프롬프트가 근거 사용을 강제하지 않음 |
| 생성 | Answer Relevancy | 답변이 질문에 맞는가 | 질문 이해 실패, 과도한 부연 설명 |

해석 패턴: **Recall이 낮으면 검색 문제, Recall은 높은데 Faithfulness가 낮으면 생성 문제**로 좋히는 것이 기본 출발점입니다.

### Ragas 실습 (v0.2 계열 API 스타일)

```python
# evaluators/rag_evaluator.py
# pip install ragas langchain-openai
from ragas import EvaluationDataset, SingleTurnSample, evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import (LLMContextPrecisionWithReference, LLMContextRecall,
                           Faithfulness)
from langchain_openai import ChatOpenAI

def run_rag_eval(rows: list[dict]):
    """rows: question, answer, contexts(list[str]), reference(기준 답안)"""
    samples = [SingleTurnSample(
        user_input=r["question"],
        response=r["answer"],
        retrieved_contexts=r["contexts"],
        reference=r["reference"],
    ) for r in rows]
    llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o-mini", temperature=0))
    result = evaluate(
        dataset=EvaluationDataset(samples=samples),
        metrics=[LLMContextPrecisionWithReference(), LLMContextRecall(), Faithfulness()],
        llm=llm,
    )
    return result.to_pandas()      # 행별 점수 DataFrame
```

이 코드는 v0.2 계열 기준이고, 최신 문서에는 `evaluate()`에 대한 deprecated 경고가 있습니다. 경고는 기능이 깨졌다는 뜻이 아니지만, 정확한 이름과 인자는 설치한 버전의 [evaluate() 공식 문서](https://docs.ragas.io/en/stable/references/evaluate/)를 따르세요. 예전 버전(v0.1)은 학습 자료에 흔히 보이는 `question/answer/contexts/ground_truth` 컬럼의 `datasets.Dataset`을 쓰므로 두 방식을 섞어 쓰지 마세요.

### LLM 없이 돌리는 검색 테스트 (결정적, 비용 0)

Golden Dataset에 정답 문서 ID를 기록해 두면 검색 품질은 LLM 없이도 측정할 수 있습니다. 비용이 없고 재현이 가능해 CI에 매우 적합합니다.

```python
def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int = 5) -> float:
    if not relevant_ids:
        return 1.0
    return len(set(retrieved_ids[:k]) & relevant_ids) / len(relevant_ids)

def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int = 5) -> float:
    top = retrieved_ids[:k]
    return len([d for d in top if d in relevant_ids]) / max(len(top), 1)
```

### 오늘의 실습

- [ ] RAG 평가용 데이터 10건 구성(question / answer / contexts / reference, 가능하면 정답 문서 ID 포함)
- [ ] Ragas 3개 Metric 실행 후 ‘검색 문제’와 ‘생성 문제’로 실패 건을 분류
- [ ] recall\_at\_k를 k=1, 3, 5로 바꿔 결과 차이 기록
- [ ] 주의: 데이터 10건만으로는 수치의 미세한 차이를 해석하지 말고 큰 경향만 보기

## Day 11 (12/11) – Pytest 자동화

지금까지의 평가 함수를 Pytest로 묶으면 **데이터 1건 = 테스트 1개**가 되어 Pass/Fail이 자동 판정되고, 실패한 케이스만 골라 재실행할 수 있습니다. 점수는 테스트 실패 여부와 관계없이 항상 JSON에 기록해 야 4주 차 이력 관리에 쓸 수 있습니다.

```python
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
```

```python
# tests/test_llm.py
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
    metrics = build_metrics({})                       # threshold는 설정 파일에서 주입 예정

    scores, failed = {}, []
    for name in row["metrics"]:
        if name == "faithfulness" and not case.retrieval_context:
            continue                       # 근거 문서가 없는 건은 Faithfulness 생략
        m = metrics[name]
        m.measure(case)
        scores[name] = m.score
        if m.score is None or m.score < row["threshold"]:
            failed.append(f"{name}={m.score}")

    results_sink.append({"id": row["id"], "category": row["category"],
                         "scores": scores, "threshold": row["threshold"],
                         "passed": not failed, "actual_output": actual})
    assert not failed, f"{row['id']} FAIL: {', '.join(failed)}"
```

실행과 활용:

```bash
pytest tests/test_llm.py -v                    # 전체 실행
pytest tests/test_llm.py -k "TC-N"             # 정상 데이터만
pytest tests/test_llm.py --lf                  # 직전 실패 건만 재실행
```

주의: Golden Dataset의 `metrics` 이름은 `build_metrics`가 돌려주는 키(`correctness`, `completeness`, `relevance`, `faithfulness`)와 같아야 합니다. 이름이 다르면 KeyError가 나므로, 4주 차 확장 전에 데이터와 코드의 이름을 한 곳(설정 파일)에서 관리하는 것이 좋습니다. LLM 호출이 느리므로 학습 중에는 `-k`로 범위를 줄이고, 최종 실행에만 전체를 돌리세요.

### 오늘의 실습

- [ ] executor/model\_runner.py의 run\_model 구현(대상 AI 시스템 호출)
- [ ] 데이터 30건 전체를 parametrize로 실행하고 results/에 JSON이 생성되는지 확인
- [ ] 일부러 기준 답안을 바꿔 FAIL이 나오는 것과 JSON에 기록되는 것 확인
- [ ] 실패 시 메시지가 원인을 바로 알 수 있는지 점검

## Day 12\~13 (12/12\~13) – 보완, 비교, 정리

주말에는 새 기능 추가보다 **신뢰할 수 있는 수치인지 확인하고 결과를 문서화**하는 데 시간을 씁니다.

### 평가기 신뢰도 점검

| 점검 | 방법 | 기준(시작값) |
| --- | --- | --- |
| 재현성 | 같은 데이터를 3회 실행해 점수 편차 측정 | 편차 0.1 이하 |
| 사람-Judge 일치 | 표본 10건을 사람이 직접 채점해 비교 | Pass/Fail 일치 80% 이상 |
| 민감도 | 정답을 일부러 틀리게 바꿔 FAIL이 나오는지 확인 | 의도한 FAIL은 100% 탐지 |
| 비용·시간 | 한 번 전체 실행의 소요 시간과 호출 비용 기록 | 회귀 평가 주기 결정에 사용 |

기준값은 이 학습용 시작점이며 정해진 표준이 아닙니다. 내 프로젝트의 위험도에 맞게 조정하세요.

### 자주 만나는 문제

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| import 오류 (LLMTestCaseParams 등) | 라이브러리 버전 차이 | `pip show`로 버전 확인 후 해당 버전 문서의 예제와 비교 |
| 점수가 실행마다 달라짐 | Judge의 확률성 | temperature 0, 기준 구체화, 3회 평균 |
| score가 None | Judge 호출 실패 또는 필수 입력 누락 | 필수 필드(context, expected) 확인, 재시도 |
| 실행이 너무 느림 | 일반 순차 호출 | 학습 중 데이터 축소, 병렬 실행 옵션 검토 |

### 평가 결과 분석 문서 템플릿 (주차 산출물)

```markdown
# 2주 차 평가 결과 분석
## 1. 실행 조건
- 대상 모델 / 프롬프트 버전 / Judge 모델 / 라이브러리 버전 / 실행일
## 2. 전체 결과
- 총 건수, PASS 건수, FAIL 건수, Metric별 평균 점수
## 3. 유형별 결과
- normal / boundary / invalid 별 PASS율
## 4. 실패 분석
- 실패 케이스 ID, 점수, 원인 분류(모델 / 검색 / 데이터 / Judge)
## 5. 평가기 신뢰도
- 재현성 편차, 사람-Judge 일치율
## 6. 개선 과제
```

### 2주 차 종료 전 점검

- [ ] 30건이 pytest로 자동 실행되고 결과 JSON이 저장된다
- [ ] 검색 문제와 생성 문제를 구분해 설명할 수 있다
- [ ] 같은 데이터를 3회 실행해 점수 편차를 설명할 수 있다
- [ ] 평가 결과 분석 문서 1페이지를 작성했다

### 참고 자료

- [DeepEval 시작 가이드](https://docs.confident-ai.com/docs/getting-started) · [DeepEval GitHub](https://github.com/confident-ai/deepeval)
- [Ragas evaluate() 참조](https://docs.ragas.io/en/stable/references/evaluate/)
- [Pytest 문서](https://docs.pytest.org/)
