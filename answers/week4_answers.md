# AIQA 4주차 오늘의 실습 정답지

Dec 2, 2026 · 대상 자료: `data/AIQA 4주 차 학습 자료 – AIQA 통합 시스템 구현.md`

이 정답지의 코드와 숫자는 `verify/week4/`에서 `pytest -q`로 실행해 확인했습니다(**68개 통과**). 학습자료의 `records.py`, `test_executor.py`, `main.py`, `result_store.py`, `result_analyzer.py`, `compare.py`, `report_generator.py`, 설정 YAML, `Jenkinsfile`은 **그대로 옮겨** 실행(또는 정적 확인)했습니다. 실제 LLM·RAG·Agent 평가기와 Jenkins는 이 환경에서 쓸 수 없어서, 케이스에 점수를 미리 적어 두는 **스텁 평가기**로 “평가 시스템 자체”(실행기·종료 코드·DB·비교·리포트)만 검증했습니다.

## 채점 방법과 확정 정답 범위

| 유형 | 의미 | 해당 항목 |
| --- | --- | --- |
| **확정 정답** | 스텁 평가기로 코드를 실행해 확인한 값 | Day 21: 레코드 필드 · Day 22: 종료 코드 0/1/2 · Day 23: 저장·조회·SQL · Day 24~25: `compare_runs` 판정, `max_drop` 관계 · Day 28~29: `compare.py` 종료 코드, 기준 관리 · Day 30: 통합 검증 시나리오 7개 · Day 31: HTML 이스케이프 |
| **모범 답안 + 체크포인트** | 설계·정책·문서 | Day 21: 다이어그램, 변경 항목 메모 · Day 25: 임계값 근거 · Day 28: Jenkins 설정 · Day 31: README, 발표 구성, 최종 체크리스트 |
| **본인 환경 값** | 실제 평가기·모델·Jenkins 의존 값 | 실제 점수·PASS율, 프롬프트 변경 전후 점수, 재현성 측정값, Jenkins 빌드 상태(UNSTABLE/FAILURE 표시), 실행 시간·비용 |

검증 환경: Python 3.13.2, pytest 9.2.0, PyYAML 6.0.4. 학습자료 코드의 비교 연산자(`d < -max_drop`, `len(new_failures) > max_new_failures`, `score >= th` 계열)는 원문대로 남아 있었습니다.

### 학습자료 코드에서 발견한 결함·함정 (확인 후 수정안 제시)

| # | 결함 | 확인 결과 | 수정 여부 |
| --- | --- | --- | --- |
| 함정 1 | 새 run에서 평가 오류(`passed IS NULL`)가 난 케이스는 비교에서 빠져 **verdict가 OK** | 기준 5건 vs 신규 4건+오류 1건 → `only_in_base=1`, `OK` | `compare_runs_ext`(INCOMPLETE 판정), `compare_ext.py`(종료 코드 2)로 수정, 재검증 |
| 함정 2 | `main.py`가 JSON만 저장하고 **DB 저장(`save_run`)도 `results/last_run_id.txt`도 쓰지 않음** → `Jenkinsfile`의 `cat results/last_run_id.txt`가 실패 | 원본 실행 후 `aiqa.db`·`last_run_id.txt` 모두 없음 확인 | `main_integrated.py`로 연결 코드 추가, 재검증 |
| 3 | JSON 문법이 깨진 줄·데이터 파일 없음은 `try` 밖(`load_jsonl`)에서 터져 traceback + **종료 코드 1**(= “품질 미달”로 오인) | 직접 실행해 확인 | `main_integrated.py`에서 종료 코드 2로 수정 |
| 4 | 케이스 0건이면 `총 0건`을 출력하고 **종료 코드 0(성공)** | 직접 실행해 확인 | 종료 코드 2로 수정 |
| 5 | `--set-baseline`이 **이전 기준을 해제하지 않아** 오래된 run으로 되돌릴 수 없음(`get_baseline`이 가장 최근 생성 run을 고름) | 확인 | `compare_ext.py`에서 이전 기준 해제 후 지정 |
| 6 | 설정 YAML `thresholds`에 `completeness`, `context_recall` 같은 지표 키가 없음 → 평가기가 `KeyError` → 평가 오류 | 확인(`KeyError: 'completeness'`) | 설계 메모에 반영: 지표를 추가할 때 설정에도 추가 |
| 7 | `save_run`은 레코드가 비면 `IndexError`, 같은 `run_id`를 두 번 저장하면 `results`가 중복 | 확인 | 호출 전 비어 있는지 확인하는 것으로 충분(수정 불필요, 주의사항) |
| 8 | `Jenkinsfile`의 `Validator Tests`가 `tests/unit`을 가정, `requirements.txt`에 `PyYAML`이 있어야 함(`main.py`가 `import yaml`) | 정적 확인 | 환경 준비 항목으로 기록 |

---

## Day 21 – 시스템 설계

### 1. 아키텍처 다이어그램을 내 프로젝트 이름으로 다시 그리기 (모범 답안)

```text
                config/evaluation_config.yaml  (임계값 · 모델 · 프롬프트 버전 · 회귀 기준)
                              │
 datasets/*.jsonl ──▶  AIQA_Platform/main.py (CLI)  ──▶  executor/test_executor.py (REGISTRY)
 (llm · rag · agent)                                            │  대상 AI 호출: executor/model_runner.py
                          ┌──────────────────┼──────────────────┐
                    llm_evaluator       rag_evaluator       agent_evaluator
                    (2주차 Metric)      (Ragas·recall@k)    (3주차 검증기)
                          └──────────────────┼──────────────────┘
                                             ▼  공통 결과 레코드(ResultRecord, long 형식)
                 analyzers/result_store.py ──▶ results/run_<id>.json + results/aiqa.db (SQLite)
                 analyzers/result_analyzer.py (compare_runs) ──▶ compare.py (기준 대비, 종료 코드 3)
                                             ▼
                 reports/report_generator.py ──▶ results/report.html ──▶ Jenkins (종료 코드 → 빌드 상태)
```

**체크포인트**: 학습자료의 흐름(설정 → 실행기 → 3종 평가기 → 공통 레코드 → 저장·비교 → 리포트 → Jenkins)이 모두 있고, 프로젝트 이름이 바뀌었으며, “평가기마다 형식이 다르다”는 문제를 레코드 한 곳에서 해결한다는 점이 표시되어 있으면 통과.

### 2. 공통 결과 레코드를 dataclass로 정의 (확정 정답)

학습자료의 `ResultRecord`가 그 정답입니다. 필드는 학습자료 표의 **12개와 순서까지 같음**을 확인했습니다(`run_id, case_id, eval_type, metric, score, threshold, passed, reason, model, prompt_version, judge_model, created_at`).

```python
# week4/evaluators/records.py
# evaluators/records.py
from dataclasses import dataclass, asdict
from datetime import datetime

@dataclass
class ResultRecord:
    run_id: str
    case_id: str
    eval_type: str          # llm / rag / agent
    metric: str
    score: float | None     # 0~1, 측정 불가면 None
    threshold: float
    passed: bool | None     # 측정 불가면 None
    reason: str = ""
    model: str = ""
    prompt_version: str = ""
    judge_model: str = ""
    created_at: str = ""

    def __post_init__(self):
        self.created_at = self.created_at or datetime.now().isoformat(timespec="seconds")

    def to_dict(self): return asdict(self)
```

확인한 동작: `created_at`을 비워 두면 `YYYY-MM-DDTHH:MM:SS` 형식으로 자동 채워지고, 직접 주면 그 값을 유지합니다. 측정 불가는 `score=None, passed=None`으로 두며 **0점과 구분**됩니다(`to_dict()`에서도 `None`).

**체크포인트**: `score`와 `passed`가 `None`을 허용하고, “측정 불가(None)와 품질 저하(0점)를 구분”한다는 이유를 적었으면 통과.

### 3. 1~3주 차 코드가 이 레코드를 반환하도록 바꾸는 변경 항목 메모 (모범 답안)

| 출처 | 현재 출력 | 바꿀 내용 |
| --- | --- | --- |
| 2주차 `test_llm.py` | `{id, category, scores{}, threshold, passed, actual_output}` 한 행에 지표 여러 개 | **지표 1개 = 레코드 1개**로 펼침: `case_id=id`, `metric=name`, `score=m.score`, `threshold=row["threshold"]`, `passed=None`(평가 오류), `reason=m.reason 또는 오류 문자열` |
| 2주차 `judge.py` | `{reason, score(1~5), normalized}` | `score=normalized`(0~1), 실패는 `score=None, passed=None`, `judge_model`을 run에서 채움 |
| 2주차 RAG | Ragas DataFrame 행(지표별 컬럼), `recall_at_k` | 지표별 레코드(`context_precision`, `context_recall`, `faithfulness`, `recall_at_5`), `eval_type="rag"` |
| 3주차 검증기 | 오류 문자열 목록(`[]`이면 통과) | 검증기마다 레코드 1개: `metric="tool_correctness"` 등, `score = 1.0 if not errs else 0.0`, `reason="; ".join(errs)` |
| 공통 | 모델·프롬프트·Judge 정보 없음 | `run` 딕셔너리(`model`, `prompt_version`, `judge_model`, `run_id`, `thresholds`)에서 주입 |
| 설정 | `thresholds`에 5개 지표만 있음 | `completeness`, `context_precision`, `context_recall`, 3주차의 `path_correctness` 등 **쓰는 지표를 모두 추가**(없으면 `KeyError: 'completeness'`로 평가 오류가 됨, 확인) |
| 주의 | 키 이름 `relevance`(4주차) vs `relevancy`(2주차 `build_metrics`) | 이름을 한 곳에서 정의 |

**체크포인트**: 3개 평가기 각각에 대해 “무엇을 레코드의 어느 필드로 옮기는지”가 있고, 평가 오류를 `passed=None`으로 남기며, 설정에 지표가 빠지면 어떻게 되는지까지 적었으면 통과.

---

## Day 22 – 평가 실행기 통합

### 1. 기존 평가기 3종에 `evaluate_case(case, run)` 래퍼 작성

계약: `evaluate_case(case: dict, run: dict) -> list[ResultRecord]`. 실행기 `REGISTRY = {"llm": ..., "rag": ..., "agent": ...}`가 이름으로 찾아 호출합니다.

LLM 평가기 래퍼 **예시**(DeepEval은 `미검증`이라 구조만 제시하고, 같은 계약을 지키는 스텁으로 실행기를 검증했습니다):

```python
# evaluators/llm_evaluator.py 에 추가 (예시, DeepEval 실제 호출은 미검증)
from evaluators.records import ResultRecord
from executor.model_runner import run_model

def evaluate_case(case: dict, run: dict) -> list[ResultRecord]:
    tc = to_test_case(case, run_model(case["input"]))
    metrics = build_metrics(run["thresholds"])
    out = []
    for name in case["metrics"]:
        if name == "faithfulness" and not tc.retrieval_context:
            continue
        th = run["thresholds"][name]                      # 설정에 없으면 KeyError -> 평가 오류
        base = dict(run_id=run["run_id"], case_id=case["id"], eval_type="llm", metric=name, threshold=th,
                    model=run["model"], prompt_version=run["prompt_version"], judge_model=run["judge_model"])
        try:
            m = metrics[name]; m.measure(tc)
            score = m.score
            out.append(ResultRecord(score=score, passed=None if score is None else score >= th,
                                    reason=getattr(m, "reason", "") or "", **base))
        except Exception as e:                            # 지표 하나의 실패가 같은 케이스의 다른 지표를 막지 않게
            out.append(ResultRecord(score=None, passed=None, reason=f"{type(e).__name__}: {e}", **base))
    return out
```

검증에 쓴 스텁 평가기(`verify/week4/evaluators/stub_evaluators.py`)는 케이스의 `fake_scores`를 점수로, `run["thresholds"]`를 임계값으로 씁니다. `fake_raise`가 있으면 예외를, `input`이 없으면 `KeyError`를 냅니다.

```python
# week4/evaluators/stub_evaluators.py
"""검증용 스텁 평가기. 실제 LLM/RAG/Agent 평가기를 대신해 evaluate_case(case, run) 계약만 지킨다.
케이스의 fake_scores({metric: score|None})를 점수로 쓰고 임계값은 run["thresholds"]에서 읽는다.
fake_raise가 있으면 예외를 던진다. case["input"]이 없으면 KeyError(= 잘못된 데이터 흉내)."""
from evaluators.records import ResultRecord


def make_evaluate_case(eval_type: str):
    def evaluate_case(case: dict, run: dict) -> list[ResultRecord]:
        _ = case["input"]
        if case.get("fake_raise"):
            raise RuntimeError(case["fake_raise"])
        out = []
        for metric, score in case["fake_scores"].items():
            th = run["thresholds"][metric]
            passed = None if score is None else score >= th
            reason = case.get("fake_reason", "" if passed else f"stub: {metric}={score} < {th}")
            out.append(ResultRecord(run_id=run["run_id"], case_id=case["id"], eval_type=eval_type, metric=metric,
                                    score=score, threshold=th, passed=passed, reason=reason,
                                    model=run["model"], prompt_version=run["prompt_version"],
                                    judge_model=run["judge_model"]))
        return out
    return evaluate_case
```

**체크포인트**: 3종 모두 같은 시그니처이고 `list[ResultRecord]`를 반환하며, 임계값을 코드에 박지 않고 `run["thresholds"]`에서 읽으면 통과.

### 2. `python main.py --type llm --limit 3`으로 소량 실행해 JSON 생성 확인 (확정 정답)

```text
$ python main.py --type llm --limit 3
총 3건 / FAIL 0 / 평가 오류 0        ← 케이스 5건 중 앞의 3건만 실행(--limit)
```

`results/run_<run_id>.json`이 생기고 한 행의 모양은 아래와 같습니다(스텁 값, 실제 평가 점수가 아님).

```json
{"run_id": "<12자리 hex>", "case_id": "L1", "eval_type": "llm", "metric": "correctness", "score": 0.9,
 "threshold": 0.8, "passed": true, "reason": "", "model": "my-model-v1", "prompt_version": "p1",
 "judge_model": "judge-model-name", "created_at": "2026-12-22T10:00:00"}
```

확인한 동작: `--limit`은 **유형마다** 적용됩니다(`--type llm agent --limit 2` → 유형당 2건, 총 4건). 알 수 없는 유형(`--type video`)은 `KeyError`로 종료 코드 1입니다. 결과는 `results/`에 JSON으로 저장되며 `run_id`가 파일명에 들어갑니다.

**체크포인트**: 실행 후 `results/run_*.json`이 있고, 행 수가 (케이스 수 × 지표 수)와 맞으며, 모든 행에 12개 필드가 있으면 통과.

### 3. 일부러 잘못된 데이터 1건을 넣어 종료 코드 2 확인 (확정 정답, 주의 필요)

종료 코드는 `main.py`가 `passed`를 센 결과입니다: **평가 오류 있음 → 2**, FAIL 있음 → 1, 모두 통과 → 0.

| 입력 | 종료 코드 | 결과 |
| --- | --- | --- |
| 모두 임계값 이상 | **0** | `총 3건 / FAIL 0 / 평가 오류 0` |
| 케이스 1건이 임계값 미달 | **1** | 그 케이스만 `passed=false` |
| 평가기가 예외를 던지는 케이스 1건 | **2** | 나머지 케이스는 계속 실행. 그 케이스는 `metric="evaluation_error"`, `score=null`, `passed=null`, `reason="RuntimeError: …"` |
| 미달 1건 + 오류 1건 | **2** | 오류가 미달보다 우선 |
| **JSON은 유효하지만 필수 필드(`input`)가 없는 행** | **2** | `reason="KeyError: 'input'"` — **이것이 실습 3번이 의도한 “잘못된 데이터”** |

**⚠ 주의(결함 3·4)**: “잘못된 데이터”를 **JSON 문법이 깨진 줄**로 만들면 종료 코드가 2가 아니라 **1**입니다. 데이터 로딩(`load_jsonl`)은 `try` 바깥에 있어서 traceback과 함께 죽고(결과 파일도 없음), 파이썬은 처리되지 않은 예외를 종료 코드 1로 끝냅니다. Jenkins가 이를 “품질 미달(UNSTABLE)”로 오판합니다. 데이터 파일이 없을 때도 같고(`FileNotFoundError`, 종료 코드 1), **케이스가 0건이면 종료 코드 0(성공)** 입니다.

수정안(`main_integrated.py`, 아래 Day 23의 diff에 포함): 로딩 실패는 `평가 실행 실패: JSONDecodeError: …`를 stderr에 출력하고 **종료 코드 2**, 0건도 **2**. 세 경우 모두 수정 후 종료 코드 2를 확인했습니다.

**체크포인트**: “잘못된 데이터 → 종료 코드 2”를 확인했고, 데이터 로딩 실패가 어떤 종료 코드가 되는지까지 확인했으면 통과. 1이 나왔다면 **오류가 평가기 안(try 안)에서 발생했는지** 점검하세요.

---

## Day 23 – SQLite 결과 저장과 이력 관리

### 1. main.py에 DB 저장 호출 추가 (JSON과 동시 저장) — 함정 2

학습자료의 `main.py`는 결과를 JSON으로만 저장합니다. 원본을 실행한 뒤 `results/aiqa.db`도, Day 28의 `Jenkinsfile`이 읽는 `results/last_run_id.txt`도 **존재하지 않음**을 확인했습니다. 연결 코드를 추가한 `main_integrated.py`가 이 항목의 정답입니다(원문에서 바뀐 줄만 표시).

```diff
 import argparse, json, sys, yaml           # PyYAML 필요
 from pathlib import Path
 from executor.test_executor import run_all
+from analyzers.result_store import connect, save_run      # [추가] SQLite 저장
 ...
-    records = run_all(config, args.type, args.limit)
+    try:
+        records = run_all(config, args.type, args.limit)
+    except Exception as e:      # [추가] 데이터 파일 없음·JSON 문법 오류 등 = 평가 자체 실패(종료 코드 2)
+        print(f"평가 실행 실패: {type(e).__name__}: {e}", file=sys.stderr)
+        return 2
+    if not records:             # [추가] 케이스 0건을 성공(0)으로 보지 않는다
+        print("평가할 케이스가 0건입니다", file=sys.stderr)
+        return 2
 ...
         out.write_text(json.dumps([r.to_dict() for r in records], ensure_ascii=False, indent=2),
                        encoding="utf-8")
+        save_run(connect(), records)                                        # [추가] JSON과 동시에 DB 저장
+        Path("results/last_run_id.txt").write_text(records[0].run_id)       # [추가] Jenkinsfile이 읽는 파일
```

DB에는 **평가 오류 행도 `NULL`로 함께** 저장됩니다. 종료 코드 2로 끝난 run도 저장되므로, 이력에서 “평가가 실패한 run”을 찾을 수 있습니다.

**체크포인트**: 한 번 실행하면 `run_<id>.json`, `aiqa.db`, `last_run_id.txt`가 **모두** 생기고, `last_run_id.txt`의 값이 `runs` 테이블의 `run_id`와 같으면 통과.

### 2. 같은 데이터를 2회 실행해 두 run이 저장되고 summary가 나오는지 확인 (확정 정답)

케이스 2건(점수 0.9, 0.95)으로 `main_integrated.py`를 2번 실행하면 `runs` 2행, `results` 4행(run당 2행)이 생기고 **두 run 모두 같은 summary**가 나옵니다.

```python
summary(con, run_id)
# [('correctness', 0.925, 1.0, 2)]      ← 평균 0.925, PASS율 1.0, 건수 2
```

학습자료의 `summary`는 `passed IS NOT NULL`인 행만 집계하므로 **평가 오류 행은 평균·PASS율에서 제외**됩니다. 예: `correctness` 점수 0.9, 0.7, 0.85(+오류 1행) → `('correctness', 0.817, 0.667, 3)`, `faithfulness` 0.9 → `('faithfulness', 0.9, 1.0, 1)`.

주의 사항(확인):

- `recent_runs`는 `created_at` 내림차순인데 **초 단위**라서 같은 초에 만든 두 run은 순서가 보장되지 않습니다.
- `save_run`은 `runs`는 `INSERT OR REPLACE`지만 `results`는 `INSERT`라서 **같은 `run_id`를 두 번 저장하면 결과 행이 중복**됩니다(5행 → 10행).
- 레코드가 비면 `records[0]`에서 `IndexError`입니다(`main_integrated.py`는 0건을 먼저 종료 코드 2로 처리).

**체크포인트**: `runs` 2행, 각 run의 `summary`를 출력해 두 run을 비교했고, 평가 오류 행이 집계에서 빠진다는 점을 설명했으면 통과.

### 3. “실패한 케이스 목록”, “지표별 PASS율” 조회 SQL (확정 정답)

```sql
-- 실패한 케이스 목록 (run_id는 ? 자리표시자로 전달)
SELECT case_id, score FROM results WHERE run_id=? AND passed=0;

-- 지표별 PASS율 (측정 불가 제외)
SELECT metric, ROUND(AVG(passed),2) FROM results WHERE run_id=? AND passed IS NOT NULL GROUP BY metric;
```

실행 결과(위 3건+1건 예): 실패 목록 `[('TC-N-002', 0.7)]`, PASS율 `[('correctness', 0.67), ('faithfulness', 1.0)]`.

확인한 주의점:

- `passed=0`은 **FAIL만** 잡고 평가 오류(`NULL`)는 안 잡습니다. 오류는 `passed IS NULL`로 따로 조회합니다(FAIL 1건, 오류 1건이 각각 1로 집계됨).
- 파라미터는 항상 `?`로 전달합니다. 따옴표·`DROP TABLE`·`<script>`가 든 `run_id`/`reason`도 안전하게 저장·조회됨을 확인했고, 문자열을 이어 붙이면(`"…run_id='" + "r'1" + "'"`) 따옴표 하나로 `sqlite3.OperationalError`가 납니다.

**체크포인트**: SQL 2개가 `?`를 쓰고, “평가 오류를 FAIL로 세지 않는다”는 처리가 있으면 통과.

---

## Day 24 – 모델·프롬프트 버전 비교

`compare_runs`는 학습자료 코드 그대로 실행했습니다(Day 25의 판정 기준도 이 표를 근거로 씁니다). 실제 모델·프롬프트를 바꿔 만든 run의 점수는 본인 환경 값이므로, 아래 확정 정답은 **점수를 직접 지정한 run** 기준입니다(임계값 0.8).

```python
# week4/analyzers/result_analyzer.py
# analyzers/result_analyzer.py
def compare_runs(con, base_run: str, new_run: str, max_drop: float, max_new_failures: int) -> dict:
    q = ("SELECT case_id, metric, score, passed FROM results "
         "WHERE run_id=? AND passed IS NOT NULL")
    base = {(c, m): (s, p) for c, m, s, p in con.execute(q, (base_run,))}
    new  = {(c, m): (s, p) for c, m, s, p in con.execute(q, (new_run,))}
    common = base.keys() & new.keys()                       # 두 run에 모두 있는 항목만 비교

    by_metric: dict[str, list[float]] = {}
    new_failures = []
    for key in sorted(common):
        (bs, bp), (ns, np_) = base[key], new[key]
        if bs is not None and ns is not None:
            by_metric.setdefault(key[1], []).append(ns - bs)
        if bp == 1 and np_ == 0:
            new_failures.append(key)                      # PASS → FAIL

    deltas = {m: sum(v) / len(v) for m, v in by_metric.items()}
    regressed = {m: d for m, d in deltas.items() if d < -max_drop}
    verdict = "REGRESSION" if regressed or len(new_failures) > max_new_failures else "OK"
    return {"verdict": verdict, "metric_delta": deltas, "regressed_metrics": regressed,
            "new_failures": new_failures, "compared": len(common),
            "only_in_base": len(base.keys() - new.keys()),
            "only_in_new": len(new.keys() - base.keys())}
```

### 확정 정답: compare_runs 판정 표 (`max_drop=0.05`, `max_new_failures=0`)

| 상황 | 입력 | verdict | 상세 |
| --- | --- | --- | --- |
| 자기 자신과 비교 | 5건, 같은 run | **OK** | 변화 0.0, `compared=5` (오탐 없음) |
| 같은 점수의 다른 run | 5건 모두 0.9 → 0.9 | **OK** | |
| 신규 실패 1건 | 5건 중 `C1`만 0.9 → 0.5(PASS → FAIL) | **REGRESSION** | `new_failures=[('C1','correctness')]`, 평균 delta **−0.08**, `regressed_metrics={'correctness': -0.08}` |
| 평균 −0.06 하락(전부 PASS 유지, 0.9 → 0.84) | `max_drop=0.05` | **REGRESSION** | 하락 지표로 걸림 |
| (위와 같은 입력) | `max_drop=0.1` | **OK** | 신규 실패 0건 |
| 평균은 작게 하락(−0.02), 실패 1건 | 10건 중 1건 0.9 → 0.7 | **REGRESSION** (`max_new_failures=0`) | 평균은 괜찮아도 **개별 실패**로 걸림. `max_new_failures=1`이면 OK |
| 기준에만 있는 케이스 | base C1~C3, new C2~C4 | OK | `compared=2`, `only_in_base=1`, `only_in_new=1` |

실제 CLI 출력(스텁 평가기로 만든 run, `compare.py`):

```text
{'verdict': 'REGRESSION', 'metric_delta': {'correctness': -0.08}, 'regressed_metrics': {'correctness': -0.08}, 'new_failures': [('L1', 'correctness')], 'compared': 5, 'only_in_base': 0, 'only_in_new': 0}
```

### ⚠ 함정 1: 평가 오류가 verdict에 안 보인다

기준 5건 vs 신규 4건 + 평가 오류 1건(`passed IS NULL`)을 비교하면 오류 행이 쿼리(`passed IS NOT NULL`)에서 빠져 **`verdict: 'OK'`, `compared=4`, `only_in_base=1`** 이 나옵니다(확인). 평가가 한 건 터졌는데 “이상 없음”으로 읽힙니다.

보강안: 새 run의 평가 오류 건수를 세어 verdict에 반영합니다(원본 함수는 수정하지 않고 감쌈).

```python
# week4/analyzers/result_analyzer_ext.py
"""함정 1 보강: 새 run의 '평가 오류(passed IS NULL)'를 verdict에 반영한다. 학습자료 compare_runs는 그대로 두고 감싼다."""
from analyzers.result_analyzer import compare_runs


def compare_runs_ext(con, base_run: str, new_run: str, max_drop: float, max_new_failures: int,
                     max_new_errors: int = 0) -> dict:
    r = compare_runs(con, base_run, new_run, max_drop, max_new_failures)
    q = "SELECT case_id, metric FROM results WHERE run_id=? AND passed IS NULL ORDER BY case_id, metric"
    r["new_errors"] = con.execute(q, (new_run,)).fetchall()
    r["base_errors"] = con.execute(q, (base_run,)).fetchall()
    if r["verdict"] == "OK" and len(r["new_errors"]) > max_new_errors:
        r["verdict"] = "INCOMPLETE"          # 비교가 불완전: OK로 두면 안 된다(REGRESSION이면 그대로 REGRESSION)
    return r
```

보강 결과: 같은 입력에서 `verdict: 'INCOMPLETE'`, `new_errors=[('L5','evaluation_error')]`. `max_new_errors=1`을 주면 OK, `REGRESSION`이 있으면 그대로 `REGRESSION`이 우선합니다(확인). `compare_ext.py`는 `INCOMPLETE`를 **종료 코드 2**(평가 오류와 같은 의미)로 돌려줍니다.

### 1. 프롬프트를 일부 변경해 두 run을 만들고 compare_runs 실행 (본인 환경 값)

절차: ① 현재 프롬프트로 전체 평가 → run A ② 프롬프트 한 줄 변경 → 전체 평가 → run B ③ `compare_runs(con, A, B, max_drop, max_new_failures)`.

**비교가 의미 있으려면 바꾼 것 하나만 다르고 나머지(데이터셋·Judge·임계값)는 같아야** 합니다. 두 run의 `model`, `prompt_version`, `judge_model`을 먼저 비교하는 코드를 앞에 두세요.

```python
def run_meta(con, run_id):
    return con.execute("SELECT model, prompt_version, judge_model FROM runs WHERE run_id=?", (run_id,)).fetchone()
assert run_meta(con, A)[0] == run_meta(con, B)[0] and run_meta(con, A)[2] == run_meta(con, B)[2]   # 모델·Judge 동일
```

**체크포인트**: 두 run에서 달라진 것이 프롬프트 하나뿐임을 확인했고, 결과 표(Metric별 기준 평균/신규 평균/변화/판정)가 있으면 통과. 점수는 본인 환경 값. 학습자료의 비교 표 숫자(0.90, 0.85 등)는 형식 예시이며 실제 측정값이 아닙니다.

### 2. 일부러 프롬프트를 망가뜨려 REGRESSION이 되는지 확인

“답변을 빨리 끝내라” 같은 지시를 넣은 run B를 만들어 비교합니다. 위 표의 “신규 실패” 행처럼 **REGRESSION이 나와야 정상**입니다. 점수는 본인 환경 값입니다.

**체크포인트**: REGRESSION이 나왔고 `new_failures`에 나온 케이스 ID를 열어 `reason`을 확인했으면 통과. **REGRESSION이 안 나오면** 망가뜨린 정도가 약하거나 데이터셋·임계값이 둔감하다는 신호이므로 그것을 기록하세요(감도 부족도 발견 사항).

---

## Day 25 (선택) – 품질 저하 판정 기준

선택 학습일이라 Day 24에 이어 남은 실습만 합니다.

### 1. 2주 차 재현성 측정 결과로 max_drop 재설정하고 근거 적기

**관계(확정)**: 같은 코드를 여러 번 돌려도 점수가 흔들립니다(2주차 기준 “편차 0.1 이하”). `max_drop`이 이 노이즈보다 작으면 **평소 변동도 REGRESSION으로 잡습니다**. 위 표에서 평균 −0.06 하락(2주차 기준 0.1 안쪽의 변동)이 `max_drop=0.05`에서는 REGRESSION, `0.1`에서는 OK인 것이 그 사례입니다.

정수 Judge 점수로 보면(Day 9): 1점 = 0.25, 케이스가 n건일 때 케이스 1건의 1점 하락은 평균 `0.25/n`만 움직입니다.

| 케이스 수 | 1점 하락 1건의 평균 영향 | `max_drop=0.05`가 허용하는 1점 하락 건수 |
| --- | --- | --- |
| 30 | 0.008 | 6건까지 (6×0.25/30 = 0.05) |
| 5 | 0.05 | 1건 (5건에서는 한 건만 흔들려도 한계) |

즉 **데이터가 작을수록 같은 `max_drop`이 더 예민**합니다. 학습자료도 “30건 안팎으로는 통계적으로 큰 의미를 두기 어렵다”고 말합니다.

근거 작성 방식(모범 답안, 수치는 **가상의 예시 값**):

```text
- 측정: 같은 코드·데이터를 3회 실행, 전체 평균 correctness = 0.82, 0.78, 0.80 → 평균 변동폭 0.04(가상의 예시 값)
- 결정: max_drop은 평소 변동폭(0.04)보다 커야 하므로 0.06~0.08 범위에서 시작, 0.06 채택
- 보완: 평균 하락은 REGRESSION으로, 개별 실패(new_failures)는 max_new_failures로 따로 판정
- 재검토 조건: 케이스가 100건 이상이 되거나 Judge 모델이 바뀌면 재측정(기준 run 새로 생성)
```

**체크포인트**: (1) 재현성 측정값(또는 못 측정한 이유)이 근거로 쓰였고 (2) `max_drop`이 그 변동폭보다 크며 (3) 평균과 개별 케이스를 함께 보는 이유가 적혀 있으면 통과.

### 2. 남은 항목 정리 (선택일 메모)

무리하지 말고 Day 24의 3개 실습 중 남은 것만 정리합니다. 안전성·정확성 지표는 `max_new_failures: 0`, 표현 품질 지표는 더 너그럽게 두는 지표별 기준(학습자료 제안)은 여유가 있을 때 설정에 반영하세요. **판정을 처음에는 ‘자동 차단’이 아니라 ‘리뷰 요청’(UNSTABLE)으로 시작**하는 것도 방법입니다.

## Day 26·27 – 휴식

휴식일입니다. 정답지 없음.

---

## Day 28 – Jenkins 연동

Jenkins는 이 환경에서 실행하지 못했습니다(`미검증`). 아래는 **정적 확인**(Jenkinsfile 문자열 구조)과 **종료 코드 확인**(실행)입니다.

### 1. Pipeline Job을 만들고 Evaluate 단계까지 실행 (본인 환경 값)

Jenkinsfile 정적 확인 결과(`tests/test_day28_29_ci_regression.py`): 단계 순서는 `Setup → Validator Tests → Evaluate → Regression Compare`, `sh(returnStatus: true, ...)`로 종료 코드를 받고, `rc == 1`이면 `unstable(...)`, 그 외 0이 아니면 `error(...)`, 중괄호 짝이 맞고, `archiveArtifacts artifacts: 'results/**'`와 `junit`이 `post.always`에 있으며, 비밀값(`LLM_API_KEY`)을 `echo`하지 않습니다.

환경 준비 체크리스트(발견한 사항):

1. `requirements.txt`에 `PyYAML`(+ 사용 라이브러리)이 있어야 합니다. `main.py`가 `import yaml`을 합니다.
2. `Validator Tests`가 `pytest tests/unit`을 실행하므로 **`tests/unit` 폴더가 있어야** 합니다. 커밋·PR 트리거에는 검증기 Mock 테스트 + 데이터 스키마 검사(학습자료 표)를 여기에 넣습니다.
3. `main.py`는 그대로 쓰면 `results/last_run_id.txt`를 만들지 않아 **Compare 단계가 실패**합니다 → Day 23의 `main_integrated.py`를 쓰세요(함정 2).
4. 자격 증명 ID(`llm-api-key`)는 Jenkins Credentials에 등록해야 합니다. 값이 로그에 찍히는지 확인하세요.

**체크포인트**: Evaluate 단계가 실제로 실행됐고(성공·미달·오류 무엇이든) `results/` JSON이 생겼으면 통과. Jenkins 화면의 단계별 상태 캡처가 증빙입니다.

### 2. 품질 미달(exit 1)이 UNSTABLE로, 평가 오류(exit 2)가 FAILURE로 표시되는지 확인

**종료 코드는 실행으로 확인**했습니다: 미달 케이스 1건 → `main.py` 종료 코드 **1**, 평가 오류 1건 → **2**. Jenkinsfile 로직에 따라 1 → `unstable('품질 기준 미달')`(UNSTABLE), 2 → `error(...)`(FAILURE)가 됩니다. **실제 빌드 상태 표시는 `미검증`**입니다.

| 종료 코드 | 의미 | 기대 Jenkins 상태 | 확인 |
| --- | --- | --- | --- |
| 0 | 모두 통과 | SUCCESS | 종료 코드 실행 확인 |
| 1 | 품질 기준 미달 | UNSTABLE | 종료 코드 실행 확인, 상태 표시 미검증 |
| 2 | 평가 자체 실패 | FAILURE | 종료 코드 실행 확인, 상태 표시 미검증 |
| 3 | 기준 대비 회귀 | FAILURE | `compare.py` 종료 코드 실행 확인, 상태 표시 미검증 |

**체크포인트**: 두 빌드(미달 데이터, 오류 데이터)를 각각 돌려 상태가 위 표와 같음을 캡처로 확인했으면 통과. JSON 문법 오류로 오류 상황을 만들면 원본 `main.py`에서는 종료 코드가 1이 되어 UNSTABLE로 나옵니다(Day 22의 결함 3) — `main_integrated.py`를 쓰거나 “필드가 빠진 행”으로 만드세요.

---

## Day 29 – 회귀 평가

### 1. 기준 run을 지정하고, 프롬프트를 망가뜨린 변경이 Regression Compare에서 FAILURE가 되는지 확인

`compare.py`는 학습자료 코드 그대로 실행해 종료 코드를 확인했습니다.

| 상황 | 종료 코드 | 출력 |
| --- | --- | --- |
| 기준 run이 없음 | **0** (건너뜀) | `기준 run이 없어 비교를 건너뜁니다(처음 실행)` |
| `--set-baseline` | **0** | `baseline = <run_id>` (해당 run의 `note`가 `baseline`으로 바뀜) |
| 같은 점수로 비교 | **0** | `'verdict': 'OK'` |
| 일부 케이스가 나빠진 run과 비교(회귀) | **3** | `'verdict': 'REGRESSION'`, `new_failures`에 `('L1', 'correctness')` |
| `--base <run>`로 기준을 직접 지정 | 0 (같은 점수일 때) | |

Jenkins에서는 `python compare.py --new $(cat results/last_run_id.txt)`가 종료 코드 3으로 끝나 `sh` 단계가 실패하면서 **FAILURE**가 됩니다(상태 표시는 `미검증`). `last_run_id.txt`는 `main_integrated.py`만 만든다는 점을 확인했습니다(원본은 파일 없음).

**체크포인트**: (1) 처음에는 기준이 없어 비교를 건너뛰고, (2) 기준 지정 후 같은 조건이면 OK, (3) 망가뜨린 변경이면 종료 코드 3(FAILURE)이며 `new_failures`로 케이스를 열 수 있으면 통과.

### ⚠ 기준(baseline) 관리 결함: 이전 기준이 해제되지 않음

`--set-baseline`은 지정한 run에 `note='baseline'`만 쓰고, **이전 기준의 `baseline` 표시를 지우지 않습니다**. `get_baseline`은 `note='baseline'`인 run 중 **가장 최근에 만든 run**을 고르므로, 새 기준 B를 지정한 뒤 오래된 A로 **되돌리려고 `--set-baseline A`를 하면 A·B 둘 다 baseline이 되고 계속 B가 선택**됩니다(확인). 학습자료의 “새 run을 기준으로 교체(승인 기록을 남길 것)” 절차에서 롤백이 안 됩니다. `compare_ext.py`는 지정 전에 `UPDATE runs SET note='' WHERE note='baseline'`을 실행해 이 문제를 고치고, 이후 A로 되돌려지는 것을 확인했습니다. 승인 기록(누가·언제·왜)은 `note`에 `baseline: 사유`처럼 쓰거나 별도 테이블로 남기세요(`get_baseline`이 `note='baseline'`로 찾으므로 **형식을 바꾸면 쿼리도 바꿔야** 합니다).

### 2. 실행 결과(results/)가 빌드 산출물로 보관되는지 확인 (본인 환경 값)

`post { always { archiveArtifacts artifacts: 'results/**' ... } }`로 보관됩니다. 이 환경에서 확인한 것: 실행 후 `results/`에 `run_<id>.json`, `aiqa.db`, `last_run_id.txt`가 있고(`main_integrated.py`), 리포트를 만들면 `report.html`도 같은 폴더에 생깁니다.

**주의**: `results/aiqa.db`는 워크스페이스를 비우거나(`cleanWs`) 일회용 에이전트·컨테이너를 쓰면 빌드마다 사라집니다. 이력 비교(`compare.py`)가 의미 있으려면 DB를 워크스페이스 밖의 고정 경로에 두거나 기준 run을 아티팩트로 복원해야 합니다(학습자료에 없는 운영 이슈, 본인 환경에서 확인).

**체크포인트**: 빌드 산출물 목록에 `results/**`가 보이고, 같은 DB를 다음 빌드가 읽을 수 있는지(경로 정책)를 확인했으면 통과.

---

## Day 30 – 통합 검증

가짜 평가기만 써서 비용 0으로 “평가 시스템 자체”를 검증하는 날입니다. 학습자료 표의 7개 시나리오를 모두 자동 테스트로 구현해 통과했습니다(`tests/test_day30_31_integration_report.py`).

| # | 검증 시나리오 | 입력 | 기대 결과 | 실제(확정) |
| --- | --- | --- | --- | --- |
| 1 | 정상 실행 | 점수가 모두 임계값 이상 | 종료 코드 0, DB에 모든 행 저장 | 종료 코드 **0**, 레코드 3건이 JSON 3행·DB 3행으로 저장 |
| 2 | 품질 미달 | 일부 케이스가 임계값 미만 | 종료 코드 1, 해당 케이스만 FAIL | 종료 코드 **1**, FAIL은 `L2` 하나 |
| 3 | 평가 오류 | 평가기가 예외 | 종료 코드 2, 나머지 계속 | 종료 코드 **2**, 정상 2건 PASS, 오류 1건(`passed IS NULL`) |
| 4 | 회귀 | 기준보다 점수가 낮은 run | REGRESSION | **REGRESSION**, `new_failures=[('L1','correctness')]` |
| 5 | 동일 조건 비교 | 같은 run을 자기 자신과, 같은 점수의 다른 run과 | 변화 0, OK | **OK** 두 경우 모두 |
| 6 | 사례 누락 | 한쪽에만 있는 케이스 | `only_in_base`/`only_in_new` | L1 빠지고 L6 추가 → `only_in_base=1`, `only_in_new=1`, `compared=4` |
| 7 | 특수 문자 | reason·ID에 `<script>`·따옴표 | DB·HTML 모두 깨지지 않음 | JSON·DB는 원문 그대로 왕복, HTML은 이스케이프(아래 Day 31) |

시나리오 3의 보강: 케이스가 평가 오류일 때 비교에서 어떻게 보이는지는 Day 24의 함정 1(`INCOMPLETE`)과 함께 보세요.

**체크포인트**: 7개 모두 **자동화된 테스트**이고(수동 확인 아님), 3번은 “나머지 케이스가 계속 실행된다”까지, 7번은 JSON·DB·HTML 세 곳 모두 확인했으면 통과.

## Day 31 – HTML 리포트 생성, 최종 정리

Day 30~31에는 체크박스형 “오늘의 실습”이 없어서, 리포트 코드·README 구성안·발표 구성·최종 완료 체크리스트를 실습 항목으로 보고 답을 만들었습니다.

### 1. HTML 리포트: 이스케이프와 구성 (확정 정답)

학습자료의 `report_generator.py`를 그대로 실행했습니다. 케이스 ID에 `<script>alert(1)</script>`와 `"><img onerror=1>`을, `reason`에 `<script>alert(1)</script> "따옴표" 'single' & <b>굵게</b>`를 넣었을 때:

| 입력 | HTML에 출력된 모양 |
| --- | --- |
| `<script>alert(1)</script>` | `&lt;script&gt;alert(1)&lt;/script&gt;` |
| `"><img onerror=1>` | `&quot;&gt;&lt;img onerror=1&gt;` |
| `"따옴표"` / `'single'` / `&` | `&quot;따옴표&quot;` / `&#x27;single&#x27;` / `&amp;` |

HTML 전체에 원문 `<script>`, `<img`, `<b>`가 **한 번도 나오지 않음**을 확인했습니다. 비교 결과 영역(`compare`)의 `verdict`와 지표 이름도 이스케이프됩니다(`REGRESSION<x>` → `REGRESSION&lt;x&gt;`).

구성 확인: 케이스 표는 **ERROR → FAIL → PASS 순**(문제가 위로), 한 run에 케이스 4건(0.9 / 0.5 / 측정 불가 / 0.95)이면 `>ERROR<` 1, `>FAIL<` 1, `>PASS<` 2개이고 지표 요약 행은 `correctness | 0.783 | 0.667 | 3`(측정 가능한 3건만 집계)입니다. 존재하지 않는 `run_id`로 만들어도 오류 없이 빈 표로 생성됩니다(오탈자를 알려 주지는 않음).

**체크포인트**: 모델이 만든 텍스트(`reason`, `case_id`)가 들어가는 **모든 위치**가 `html.escape`를 거치고, 특수 문자 테스트가 통과하면 통과.

### 2. README 작성 (모범 답안: 항목별 필수 내용)

| 섹션 | 반드시 들어갈 내용 |
| --- | --- |
| 1 목적과 범위 | 평가하는 것(LLM·RAG·Agent의 품질 회귀)과 평가하지 않는 것(보안·성능 부하 등) |
| 2 아키텍처 | Day 21 다이어그램, 모듈별 한 줄 설명 |
| 3 설치와 실행 | `pip install -r requirements.txt`(PyYAML 포함), `python main.py --type llm --limit 3`, 필요한 환경변수(API 키는 값을 쓰지 말 것) |
| 4 데이터셋 | 필드 정의, `metrics` 이름이 설정 파일의 키와 일치해야 한다는 규칙 |
| 5 Metric과 임계값 | 지표별 정의, 임계값과 **근거**(Day 25 근거 문서) |
| 6 결과 해석·회귀 | 종료 코드 표(0/1/2/3), `compare.py` 사용법, 기준 지정·교체(승인 기록) 절차 |
| 7 CI | 트리거 3종(커밋·PR / 설정 변경 / 야간), 종료 코드 → 빌드 상태 |
| 8 알려진 한계 | Judge 편향·확률성, **정수 점수 1점 = 0.25**, 30건의 통계적 한계, 스텁으로만 검증한 영역, 위 결함 표 |
| 9 향후 개선 | Human-AI 일치도, Red Teaming, OWASP LLM Top 10, Observability |

**체크포인트**: 처음 보는 사람이 README만 보고 `--limit 3`로 실행하고 종료 코드를 해석할 수 있으면 통과. “알려진 한계”가 비어 있으면 감점.

### 3. 기술 발표 자료 구성 (7장 안팎, 모범 답안)

1. 문제: 기존 QA만으로 AI 품질을 판단하기 어려운 이유 — **사례는 직접 확인한 공개 사례의 출처 링크와 함께**(이 정답지는 사례를 만들어 쓰지 않았습니다).
2. 해결: 아키텍처(Day 21 다이어그램)
3. 기준: 평가 항목·데이터셋 설계(1주차 30건, 3주차 20건)
4. 시연: LLM·RAG·Agent 결과와 **실패 케이스 분석 1건**(본인 환경 값)
5. 회귀: 프롬프트 변경 전후 `compare` 결과 시연(REGRESSION과 `new_failures` 열기)
6. 한계와 신뢰도: 재현성(정수 점수), 사람-Judge 일치율, 이 시스템에서 발견한 결함(함정 1·2)
7. 다음 단계: Red Teaming, 보안 테스트, Observability

### 4. 최종 완료 체크리스트 12항목 (검증 상태)

| 항목 | 정답지 위치 | 상태 |
| --- | --- | --- |
| AI 품질 평가 기준서 작성 | 1주차 정답지 | 1주차 범위 |
| Golden Dataset 30건 이상 구축 | 1주차 정답지 | 1주차 범위(30건) |
| LLM 평가 자동화 구현 | 2주차 Day 11 | pytest 배관 **실행 확인**, 실제 Metric은 미검증 |
| RAG 평가 자동화 구현 | 2주차 Day 10 | recall/precision **실행 확인**, Ragas는 미검증 |
| Agent 실행 Trace 검증 | 3주차 Day 15 | 가짜 그래프로 **실행 확인**, 실제 LangGraph 미검증 |
| Tool Calling 검증 | 3주차 Day 16 | **실행 확인**(중복 호출 확장 포함) |
| Agent 예외 상황 테스트 | 3주차 Day 18 | 가짜 Agent로 **실행 확인**(일부러 깨뜨리기 포함) |
| 평가 결과 JSON 저장 | Day 22·23 | **실행 확인** |
| HTML 리포트 생성 | Day 31 | **실행 확인**(이스케이프 포함) |
| 모델 또는 프롬프트 변경 전후 비교 | Day 24~25 | `compare_runs` **실행 확인**(합성 점수), 실제 변경은 본인 환경 값 |
| Jenkins 회귀 평가 연동 | Day 28~29 | 종료 코드·`compare.py` **실행 확인**, Jenkins 자체는 **미검증** |
| 프로젝트 README 및 기술 문서 작성 | Day 31 | 구성안 제시(본인 작성) |

---

## 이 정답지의 검증 범위 요약

- **실행으로 확인**: 공통 레코드 12필드, `main.py` 종료 코드 0/1/2(미달·평가 오류·필드 누락 행), SQLite 저장·조회·SQL·인젝션 방지, `compare_runs` 7가지 판정, `compare.py` 종료 코드 0/0/0/3, 평가 오류·기준 관리·데이터 로딩 결함과 수정안, 통합 검증 시나리오 7개, HTML 이스케이프.
- **미검증**: Jenkins 파이프라인 실행과 빌드 상태 표시(Jenkinsfile은 문자열 구조만 확인), 실제 LLM·RAG·Agent 평가기(스텁으로 대체), Docker 환경, 프롬프트 변경에 따른 실제 점수 변화.
- 스텁 평가기가 만든 점수는 **평가 시스템의 배관을 확인하기 위한 값**이며 어떤 AI의 품질도 나타내지 않습니다.
