# AIQA 4주 차 학습 자료 – AIQA 통합 시스템 구현

Dec 1, 2026 · @PEG2\_C1

## 4주 차 개요

이번 주는 새로운 기술을 배우는 주가 아니라, 1\~3주 차의 결과물을 **하나의 명령으로 돌리고, 결과를 저장·비교하고, CI에서 자동으로 실행**하는 시스템으로 묶는 주입니다. 핵심 질문은 하나입니다: *“모델이나 프롬프트를 바꿨을 때 품질이 내려갔는지 자동으로 알 수 있는가?”*

| 날짜 | 주제 | 하루 결과물 |
| --- | --- | --- |
| 12/21 (월) | 시스템 설계 | 아키텍처·공통 결과 형식·설정 파일 |
| 12/22 (화) | 실행기 통합 | LLM/RAG/Agent 통합 실행 `main.py` |
| 12/23 (수) | 결과 저장 | SQLite 이력 저장·조회 |
| 12/24 (목) | 버전 비교 | 모델·프롬프트 비교 기능 |
| 12/25 (금) | 보완 | 임계값·품질 저하 판정 기준 (선택 학습일) |
| 12/26\~27 | 휴식 | – |
| 12/28 (월) | Jenkins | Pipeline + 빌드 상태 반영 |
| 12/29 (화) | 회귀 평가 | 품질 저하 탐지 |
| 12/30 (수) | 통합 검증 | 전체 테스트·버그 수정 |
| 12/31 (목) | 최종 정리 | README·문서·HTML 리포트 |

**최종 산출물:** AIQA 통합 검증 프로그램 · LLM/RAG/Agent 평가 모듈 · 테스트 데이터셋 · 평가 결과 DB · HTML 평가 리포트 · Jenkins Pipeline · README · 기술 발표 자료

### 이 주의 운영 팁

- 크리스마스(12/25)와 주말(12/26\~27)이 있어 실제 작업일은 7일입니다. 12/25에 밀린 일을 정리하고, 여유가 없으면 Jenkins 기본 연동(필수)을 우선하세요.
- 사내 Jenkins 서버를 쓸 수 없는 환경이면 로컬 Docker로 실습할 수 있습니다. 다만 이 자료의 Jenkinsfile은 실제 실행해 검증하지 못했으므로 환경에 맞게 조정하세요.
- 모든 코드는 실행해 검증하지 못한 예시입니다. 테스트를 먼저 쓰고 통과시키며 진행하세요.

## Day 21 (12/21) – 시스템 설계

통합이 어려운 이유는 LLM·RAG·Agent 평가기가 저마다 다른 형식의 결과를 내기 때문입니다. **모든 평가기가 같은 형식의 결과를 반환하도록 계약(인터페이스)을 정하는 것**이 이번 주 설계의 핵심입니다.

```text
          config/evaluation_config.yaml  (임계값, 모델, 프롬프트 버전)
                         │
 datasets/*.jsonl ──▶  main.py (CLI)  ──▶  executor/test_executor.py
                                              │ 대상 AI 호출: model_runner.py
                      ┌─────────────────┼────────────────┐
                 llm_evaluator      rag_evaluator      agent_evaluator
                      └────────────────┬───────────────┘
                                       ▼  (공통 결과 레코드)
              analyzers/result_analyzer.py ──▶ results/ (JSON) + SQLite
                                       ▼
              reports/report_generator.py ──▶ HTML 리포트  ──▶ Jenkins (exit code)
```

### 공통 결과 레코드 (모든 평가기의 출력)

| 필드 | 설명 |
| --- | --- |
| run\_id | 실행 1회를 대표하는 ID |
| case\_id | 데이터셋의 id (TC-N-001, AG-001 등) |
| eval\_type | llm / rag / agent |
| metric | 지표 이름 (correctness, faithfulness, tool\_correctness 등) |
| score | 0\~1 정규화 점수, 측정 실패면 null |
| threshold | 적용된 합격 임계값 |
| passed | true / false / null(측정 불가) |
| reason | 실패·점수 사유 |
| model / prompt\_version | 평가 대상 AI의 모델·프롬프트 버전 |
| judge\_model | 채점 모델 |
| created\_at | 실행 시각 |

결과를 ‘케이스 한 건 × 지표 한 개’를 한 행으로 두는 이 설계(long 형식)는 지표가 추가되어도 테이블을 바꾸지 않아도 되고, 비교·집계 쿼리가 단순해집니다. 점수가 null인 경우를 0점과 구분하는 것도 중요합니다(평가 실패와 품질 저하를 구분).

### 설정 파일 예시

```yaml
# config/evaluation_config.yaml
run:
  model: "my-model-v1"
  prompt_version: "p1"
  judge_model: "judge-model-name"
  repeats: 1
thresholds:            # Metric별 합격 임계값(시작값, 팀 합의로 조정)
  correctness: 0.80
  relevance: 0.80
  faithfulness: 0.80
  tool_correctness: 0.85
  task_completion: 0.85
regression:
  max_drop: 0.05       # 기준 대비 평균 점수 하락 허용폭
  max_new_failures: 0  # 이전에 PASS였다가 FAIL된 케이스 허용 개수
datasets:
  llm: datasets/llm_dataset.jsonl
  rag: datasets/rag_dataset.jsonl
  agent: datasets/agent_dataset.jsonl
```

임계값 숫자는 예시입니다. 실제 값은 2주 차의 사람-Judge 일치 실험과 지금까지의 실제 점수 분포를 보고 정하세요.

### 오늘의 실습

- [ ] 아키텍처 다이어그램을 내 프로젝트 이름으로 다시 그리기
- [ ] 공통 결과 레코드를 Python dataclass 또는 TypedDict로 정의
- [ ] 1\~3주 차 코드가 이 레코드를 반환하도록 어떻게 바꿀지 변경 항목 메모

## Day 22 (12/22) – 평가 실행기 통합

평가기를 하나씩 이어 붙이지 말고, **모든 평가기가 같은 함수 형식(케이스 1건 → 결과 레코드 목록)을 따르게** 한 뒤 실행기가 이를 등록부(registry)에서 찾아 돌리는 구조로 만듭니다. 새 평가 유형을 추가할 때 등록부에 한 줄만 더하면 됩니다.

```python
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

```python
# executor/test_executor.py
import json, uuid
from pathlib import Path
from evaluators.records import ResultRecord
# 각 평가기 함수 시그니처: evaluate_case(case: dict, run: dict) -> list[ResultRecord]
from evaluators.llm_evaluator import evaluate_case as eval_llm
from evaluators.rag_evaluator import evaluate_case as eval_rag
from evaluators.agent_evaluator import evaluate_case as eval_agent

REGISTRY = {"llm": eval_llm, "rag": eval_rag, "agent": eval_agent}

def load_jsonl(path: str) -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(l) for l in lines if l.strip()]

def run_all(config: dict, types: list[str], limit: int | None = None) -> list[ResultRecord]:
    run = {**config["run"], "run_id": uuid.uuid4().hex[:12], "thresholds": config["thresholds"]}
    records: list[ResultRecord] = []
    for t in types:
        cases = load_jsonl(config["datasets"][t])[:limit]
        for case in cases:
            try:
                records += REGISTRY[t](case, run)
            except Exception as e:      # 한 건의 평가 실패가 전체를 멈추지 않게
                records.append(ResultRecord(
                    run_id=run["run_id"], case_id=case.get("id", "?"), eval_type=t,
                    metric="evaluation_error", score=None, threshold=0.0, passed=None,
                    reason=f"{type(e).__name__}: {e}", model=run["model"],
                    prompt_version=run["prompt_version"], judge_model=run["judge_model"]))
    return records
```

```python
# main.py
import argparse, json, sys, yaml           # PyYAML 필요
from pathlib import Path
from executor.test_executor import run_all

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/evaluation_config.yaml")
    ap.add_argument("--type", nargs="+", default=["llm", "rag", "agent"])
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    records = run_all(config, args.type, args.limit)

    out = Path("results") / f"run_{records[0].run_id}.json" if records else None
    if out:
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps([r.to_dict() for r in records], ensure_ascii=False, indent=2),
                       encoding="utf-8")
    errors = [r for r in records if r.passed is None]
    failures = [r for r in records if r.passed is False]
    print(f"총 {len(records)}건 / FAIL {len(failures)} / 평가 오류 {len(errors)}")
    if errors:   return 2      # 평가 자체가 실패 (인프라·키·데이터 문제)
    if failures: return 1      # 품질 기준 미달
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

종료 코드를 0 / 1 / 2로 나눠 두는 것이 중요합니다. Jenkins에서 ‘품질 하락(1)’과 ‘평가 자체 실패(2)’를 구분해 보고할 수 있고, API 키 만료 같은 인프라 문제를 품질 하락으로 오판하지 않습니다.

### 오늘의 실습

- [ ] 기존 평가기 3종에 `evaluate_case(case, run)` 인터페이스 래퍼를 작성
- [ ] `python main.py --type llm --limit 3`으로 소량 실행해 JSON이 생성되는지 확인
- [ ] 일부러 잘못된 데이터 1건을 넣어 종료 코드 2가 나오는지 확인

## Day 23 (12/23) – SQLite 결과 저장과 이력 관리

JSON 파일만 쌓아 두면 ‘지난주와 비교해 어떤 케이스가 악화됐는가’를 물어보기 어렵습니다. SQLite는 별도 서버 없이 파일 하나로 SQL 질의가 가능해 학습·소규모 시스템에 적합합니다(파이썬 표준 라이브러리 `sqlite3`).

```python
# analyzers/result_store.py
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  run_id TEXT PRIMARY KEY, model TEXT, prompt_version TEXT, judge_model TEXT,
  created_at TEXT, note TEXT
);
CREATE TABLE IF NOT EXISTS results (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL REFERENCES runs(run_id),
  case_id TEXT, eval_type TEXT, metric TEXT,
  score REAL, threshold REAL, passed INTEGER,   -- 1/0/NULL
  reason TEXT, created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_results_run ON results(run_id);
CREATE INDEX IF NOT EXISTS idx_results_case ON results(case_id, metric);
"""

def connect(path="results/aiqa.db") -> sqlite3.Connection:
    Path(path).parent.mkdir(exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con

def save_run(con, records, note=""):
    r0 = records[0]
    con.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?)",
                (r0.run_id, r0.model, r0.prompt_version, r0.judge_model, r0.created_at, note))
    con.executemany(
        "INSERT INTO results (run_id,case_id,eval_type,metric,score,threshold,passed,reason,created_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        [(r.run_id, r.case_id, r.eval_type, r.metric, r.score, r.threshold,
          None if r.passed is None else int(r.passed), r.reason, r.created_at) for r in records])
    con.commit()

def summary(con, run_id):
    """지표별 평균 점수와 PASS율(측정 불가 건은 제외)."""
    return con.execute(
        "SELECT metric, ROUND(AVG(score),3), ROUND(AVG(passed),3), COUNT(*) "
        "FROM results WHERE run_id=? AND passed IS NOT NULL GROUP BY metric ORDER BY metric",
        (run_id,)).fetchall()

def recent_runs(con, limit=10):
    return con.execute("SELECT run_id, model, prompt_version, created_at FROM runs "
                       "ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
```

SQL 파라미터는 항상 `?` 자리표시자로 전달합니다(문자열로 직접 이어 붙이면 영리한 아이디·사유 텍스트에 인해 오류가 나거나 SQL 인젝션 위험이 생깁니다).

### 오늘의 실습

- [ ] main.py에 DB 저장 호출을 추가(JSON과 동시 저장)
- [ ] 같은 데이터를 2회 실행해 두 run이 저장되고 summary 결과가 나오는지 확인
- [ ] “실패한 케이스 목록”, “지표별 PASS율” 조회 SQL을 각각 1개씩 직접 작성

## Day 24\~25 (12/24\~25) – 모델·프롬프트 버전 비교와 품질 저하 판정

비교가 의미가 있으려면 **바꾼 것 하나만 다르고 나머지(데이터셋·Judge·임계값)는 같아야** 합니다. 그래서 실행 기록에 모델, 프롬프트 버전, Judge 모델을 함께 남기고, 비교 대상 두 run의 조건이 다른 항목을 비교 결과에 보여 줍니다.

### 버전 관리 규칙

| 대상 | 관리 방법 |
| --- | --- |
| 모델 | 설정 파일의 `model`에 정확한 모델 식별자 기록(별칭·latest 금지) |
| 프롬프트 | 파일로 분리해 Git에 보관, 실행 시 `prompt_version`에 파일 해시 앞 8자리 기록 |
| 데이터셋 | 파일 해시를 run 메모에 기록(데이터가 바뀌면 비교 불가) |
| Judge | `judge_model`을 함께 저장, 바뀔 경우 기준 run을 새로 만든다 |

### 비교 함수

```python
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

비교 결과는 이런 형태로 출력합니다(아래 숫자는 형식을 보여주는 예시이며 실제 측정값이 아닙니다).

| Metric | 기준 평균 | 신규 평균 | 변화 | 판정 |
| --- | --: | --: | --: | --- |
| correctness | 0.90 | 0.91 | +0.01 | OK |
| faithfulness | 0.85 | 0.77 | −0.08 | REGRESSION |

### 품질 저하 판정 기준 정하기 (12/25 작업)

- **무작위성을 고려**합니다. 같은 코드를 여러 번 돌릴 때의 점수 변동폭(2주 차에 측정)보다 `max_drop`이 작으면 일반 변동을 저하로 오판합니다.
- **평균과 개별 케이스를 함께 봅니다.** 평균이 그대로여도 상당수의 케이스가 PASS에서 FAIL로 바뀔 수 있습니다(`new_failures`).
- **중요도에 따라 다르게 합니다.** 예: 안전성·정확성 지표는 `max_new_failures: 0`, 표현 품질 지표는 조금 너그럽게.
- 30건 안팎의 데이터로는 통계적으로 큰 의미를 두기 어렵습니다. 판정을 ‘자동 차단’이 아니라 ‘리뷰 요청’으로 시작하는 것도 현실적입니다.

### 오늘의 실습

- [ ] 프롬프트를 일부 변경해 두 run을 만들고 compare\_runs 실행
- [ ] 일부러 프롬프트를 망가뜨려(예: ‘답변을 빨리 끝내라’) 판정이 REGRESSION이 되는지 확인
- [ ] 2주 차 재현성 측정 결과로 max\_drop을 재설정하고 근거를 적기
- [ ] 12/25은 선택 학습일이므로 무리하지 말고 위 3개 중 남은 것만 정리

## Day 28\~29 (12/28\~29) – Jenkins 연동과 회귀 평가

CI에서 돌리는 목적은 두 가지입니다. **① 변경이 있을 때마다 자동으로 품질을 측정**하고, **② 기준 버전과 비교해 저하를 빌드 상태로 드러내는 것.** 다만 LLM 평가는 비용과 시간이 들기 때문에 매 커밋마다 전수 실행하기보다 다음 세 가지 트리거를 나눠 쓰는 편이 현실적입니다.

| 트리거 | 실행 범위 | 목적 |
| --- | --- | --- |
| 커밋·PR | 검증기 단위 테스트(Mock) + 데이터 스키마 검사 | 빠르고 비용 0인 안전망 |
| 프롬프트·모델·설정 변경 | Golden Dataset 전체 평가 + 기준 비교 | 품질 저하 탐지 |
| 야간·주간 스케줄 | 전체 평가(필요 시 반복 실행) | 모델 공급자 쪽 변경·드리프트 감지 |

### 종료 코드와 빌드 상태 정책

| 종료 코드 | 의미 | Jenkins 상태(권장안) |
| --- | --- | --- |
| 0 | 평가 완료, 모든 기준 통과 | SUCCESS |
| 1 | 평가는 끝났으나 품질 기준 미달 | UNSTABLE(또는 팀 정책에 따라 FAILURE) |
| 2 | 평가 자체 실패(키 만료·네트워크 등) | FAILURE |
| 3 | 기준 대비 회귀 감지 | FAILURE |

### Jenkinsfile 예시

```groovy
// Jenkinsfile (Declarative Pipeline) — 이름·경로·자격 증명 ID는 환경에 맞게 변경
pipeline {
  agent any
  options { timestamps(); timeout(time: 60, unit: 'MINUTES') }
  parameters {
    choice(name: 'EVAL_TYPE', choices: ['all', 'llm', 'rag', 'agent'], description: '평가 유형')
    string(name: 'LIMIT', defaultValue: '', description: '케이스 수 제한(빈 값=전체)')
  }
  environment {
    LLM_API_KEY = credentials('llm-api-key')     // Jenkins Credentials에 등록한 ID
  }
  stages {
    stage('Setup') {
      steps { sh 'python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt' }
    }
    stage('Validator Tests') {
      steps { sh '. .venv/bin/activate && pytest tests/unit -q --junitxml=results/unit.xml' }
    }
    stage('Evaluate') {
      steps {
        script {
          def types = params.EVAL_TYPE == 'all' ? 'llm rag agent' : params.EVAL_TYPE
          def limit = params.LIMIT?.trim() ? "--limit ${params.LIMIT}" : ''
          def rc = sh(returnStatus: true,
                      script: ". .venv/bin/activate && python main.py --type ${types} ${limit}")
          if (rc == 1) { unstable('품질 기준 미달') }
          else if (rc != 0) { error("평가 실행 오류 (exit ${rc})") }
        }
      }
    }
    stage('Regression Compare') {
      steps {
        sh '. .venv/bin/activate && python compare.py --new $(cat results/last_run_id.txt)'
      }
    }
  }
  post {
    always {
      archiveArtifacts artifacts: 'results/**', allowEmptyArchive: true
      junit testResults: 'results/*.xml', allowEmptyResults: true
    }
  }
}
```

`credentials()`로 주입한 값은 빌드 로그에 마스킹되지만, 스크립트가 값을 출력하면 노출될 수 있으므로 Trace·리포트에 키가 포함되지 않는지 확인하세요. `main.py`에는 `Path("results/last_run_id.txt").write_text(records[0].run_id)`를 추가해 다음 단계가 run을 찾을 수 있게 합니다.

### 회귀 비교 CLI와 기준(Baseline) 관리

```python
# compare.py
import argparse, sys, yaml
from pathlib import Path
from analyzers.result_store import connect
from analyzers.result_analyzer import compare_runs

def get_baseline(con):
    row = con.execute("SELECT run_id FROM runs WHERE note='baseline' "
                      "ORDER BY created_at DESC LIMIT 1").fetchone()
    return row[0] if row else None

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--base")
    ap.add_argument("--config", default="config/evaluation_config.yaml")
    ap.add_argument("--set-baseline", action="store_true", help="--new run을 기준으로 지정")
    a = ap.parse_args()
    con = connect()
    if a.set_baseline:
        con.execute("UPDATE runs SET note='baseline' WHERE run_id=?", (a.new,)); con.commit()
        print(f"baseline = {a.new}"); return 0
    base = a.base or get_baseline(con)
    if not base:
        print("기준 run이 없어 비교를 건너뜁니다(처음 실행)"); return 0
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))["regression"]
    r = compare_runs(con, base, a.new, cfg["max_drop"], cfg["max_new_failures"])
    print(r)
    return 3 if r["verdict"] == "REGRESSION" else 0

if __name__ == "__main__":
    sys.exit(main())
```

### 회귀 평가 절차 (12/29)

1. 현재 승인된 모델·프롬프트로 전체 평가를 돌리고 `--set-baseline`으로 기준 지정
2. 프롬프트 변경 → 전체 평가 → `compare.py` 실행
3. REGRESSION이면 `new_failures`의 케이스 ID를 열어 reason을 확인
4. 의도된 변경이고 품질이 허용되면 새 run을 기준으로 교체(승인 기록을 남길 것)

### 오늘의 실습

- [ ] 12/28: 로컬 또는 사내 Jenkins에 Pipeline Job을 만들고 Evaluate 단계까지 실행
- [ ] 12/28: 품질 미달(exit 1)이 UNSTABLE로, 평가 오류(exit 2)가 FAILURE로 표시되는지 확인
- [ ] 12/29: 기준 run을 지정하고, 프롬프트를 망가뜨린 변경이 Regression Compare에서 FAILURE가 되는지 확인
- [ ] 실행 결과(results/)가 빌드 산출물로 보관되는지 확인

## Day 30\~31 (12/30\~31) – 통합 검증, HTML 리포트, 최종 정리

### Day 30: 통합 검증

평가 시스템의 테스트는 **실제 LLM을 호출하지 않는 가짜 모델·가짜 Judge**로 먼저 합니다. 그래야 비용 없이, 매번 같은 결과로 ‘평가 시스템 자체의 정확성’을 확인할 수 있습니다.

| 검증 시나리오 | 입력 | 기대 결과 |
| --- | --- | --- |
| 정상 실행 | 점수가 모두 임계값 이상인 가짜 응답 | 종료 코드 0, DB에 모든 행 저장 |
| 품질 미달 | 일부 케이스가 임계값 미만인 가짜 응답 | 종료 코드 1, 해당 케이스만 FAIL |
| 평가 오류 | 평가기가 예외를 던지는 가짜 응답 | 종료 코드 2, 나머지 케이스는 계속 실행 |
| 회귀 | 기준 run보다 점수가 낮은 run | compare 결과 REGRESSION |
| 동일 조건 비교 | 같은 run을 자기 자신과 비교 | 변화 0, OK (오탐 없음) |
| 사례 누락 | 한쪽 run에만 있는 케이스 | only\_in\_base / only\_in\_new에 표시 |
| 특수 문자 | reason에 `<script>`·따옴표가 들어간 결과 | DB·HTML 모두 깨지지 않음 |

### Day 31: HTML 리포트 생성

```python
# reports/report_generator.py
import html
from pathlib import Path
from analyzers.result_store import summary

STATUS = {1: ("PASS", "#1a7f37"), 0: ("FAIL", "#cf222e"), None: ("ERROR", "#9a6700")}

def generate(con, run_id: str, out: str = "results/report.html", compare: dict | None = None) -> str:
    rows = con.execute(
        "SELECT case_id, eval_type, metric, score, threshold, passed, reason FROM results "
        "WHERE run_id=? ORDER BY CASE WHEN passed IS NULL THEN 0 WHEN passed=0 THEN 1 ELSE 2 END, case_id",
        (run_id,)).fetchall()
    e = lambda v: html.escape(str(v if v is not None else ""))      # 모든 값 이스케이프

    sum_rows = "".join(
        f"<tr><td>{e(m)}</td><td>{e(avg)}</td><td>{e(rate)}</td><td>{e(n)}</td></tr>"
        for m, avg, rate, n in summary(con, run_id))
    detail = "".join(
        f"<tr><td>{e(c)}</td><td>{e(t)}</td><td>{e(m)}</td><td>{e(s)}</td><td>{e(th)}</td>"
        f"<td style='color:{STATUS[p][1]};font-weight:600'>{STATUS[p][0]}</td><td>{e(r)}</td></tr>"
        for c, t, m, s, th, p, r in rows)
    cmp_html = ""
    if compare:
        cmp_html = (f"<h2>기준 대비 판정: {e(compare['verdict'])}</h2>"
                    f"<p>신규 실패 {len(compare['new_failures'])}건, "
                    f"하락 지표 {e(', '.join(compare['regressed_metrics']) or '없음')}</p>")
    page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>AIQA Report {e(run_id)}</title>
<style>body{{font-family:sans-serif;margin:2rem}}table{{border-collapse:collapse;margin:1rem 0}}
th,td{{border:1px solid #ccc;padding:4px 8px;text-align:left}}th{{background:#f6f8fa}}</style>
<h1>AIQA 평가 리포트 <small>run {e(run_id)}</small></h1>{cmp_html}
<h2>지표 요약</h2><table><tr><th>Metric</th><th>평균 점수</th><th>PASS율</th><th>건수</th></tr>{sum_rows}</table>
<h2>케이스별 결과 (실패·오류 우선)</h2>
<table><tr><th>Case</th><th>Type</th><th>Metric</th><th>Score</th><th>Threshold</th><th>판정</th><th>사유</th></tr>{detail}</table></html>"""
    Path(out).parent.mkdir(exist_ok=True)
    Path(out).write_text(page, encoding="utf-8")
    return out
```

리포트에는 모델이 생성한 텍스트가 들어가므로 **반드시 `html.escape`를 거쳐야** 합니다. 검증 시나리오의 ‘특수 문자’가 바로 이를 확인하는 테스트입니다.

### README 구성안

```markdown
# AI Quality Evaluation Platform
## 1. 목적과 범위 (무엇을 평가하고 무엇은 평가하지 않는가)
## 2. 아키텍처 (다이어그램 + 모듈 설명)
## 3. 설치와 실행 (명령어 예시, 필요한 환경변수)
## 4. 데이터셋 형식과 작성 규칙
## 5. Metric과 임계값 (정의, 임계값 근거)
## 6. 결과 해석과 회귀 평가 방법
## 7. CI(Jenkins) 연동
## 8. 알려진 한계 (Judge 편향, 데이터 30건의 한계 등)
## 9. 향후 개선
```

### 기술 발표 자료 구성 (7장 안팎)

1. 문제: 기존 QA만으로 AI 품질을 판단하기 어려운 이유(사례 1개)
2. 해결: 평가 시스템 아키텍처
3. 기준: 평가 항목과 데이터셋 설계
4. 시연: LLM·RAG·Agent 평가 결과, 실패 케이스 분석 사례
5. 회귀: 프롬프트 변경 전후 비교 시연
6. 한계와 신뢰도: 재현성·사람-Judge 일치율
7. 다음 단계: Red Teaming, 보안 테스트, Observability

### 최종 완료 체크리스트

- [ ] AI 품질 평가 기준서 작성
- [ ] Golden Dataset 30건 이상 구축
- [ ] LLM 평가 자동화 구현
- [ ] RAG 평가 자동화 구현
- [ ] Agent 실행 Trace 검증
- [ ] Tool Calling 검증
- [ ] Agent 예외 상황 테스트
- [ ] 평가 결과 JSON 저장
- [ ] HTML 리포트 생성
- [ ] 모델 또는 프롬프트 변경 전후 비교
- [ ] Jenkins 회귀 평가 연동
- [ ] 프로젝트 README 및 기술 문서 작성

### 향후 학습 방향

평가 신뢰성 고도화(Human-AI 일치도) → AI Red Teaming(Prompt Injection·Jailbreak) → OWASP LLM Top 10 기반 보안 테스트 → 모델 벤치마킹 → AI Observability 순으로 확장합니다.

### 참고 자료

- [Jenkins 문서](https://www.jenkins.io/doc/) · [Pytest 문서](https://docs.pytest.org/)
