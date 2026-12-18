# VERIFICATION – 정답지 검증 기록

Dec 2, 2026 · 대상: `answers/AIQA 1주차 오늘의 실습 정답지.md`, `week2_answers.md`, `week3_answers.md`, `week4_answers.md`

이 문서는 **무엇을 실행해 확인했고, 무엇을 못 했는지**를 기록합니다. 정답지의 숫자는 아래 실행 결과에서만 가져왔고, 실행하지 않은 값은 “본인 환경 값” 또는 “가상의 예시 값”으로 표시했습니다.

## 1. 실행 환경과 방법

| 항목 | 값 |
| --- | --- |
| OS / Python | Windows 11, Python 3.13.2 |
| 설치한 패키지 | `pytest 9.2.0`, `PyYAML 6.0.4` (그 외 표준 라이브러리만) |
| **설치하지 않은(못 쓴) 패키지** | `deepeval`, `ragas`, `langchain-openai`, `langgraph`, `langchain-core`, `anthropic`, `requests`(예시 코드용), Jenkins, Docker |
| 실행 방법 | `cd verify && pytest -q` (주차별 별도 프로세스로 실행하므로 `4 passed`), 또는 `cd verify/week1` · `week2` · `week3` · `week4`에서 각각 `pytest -q` |
| 결과 | week1 **69 passed** / week2 **41 passed** / week3 **67 passed** / week4 **68 passed** = **245개 전부 통과** |
| 테스트 격리 | 결과 JSON·DB는 테스트마다 임시 폴더에 생성. 점검용 실행에 `-p no:cacheprovider` 사용 |

`verify/` 구조:

```text
verify/
├── extract_code.py          # 학습자료의 코드 블록을 가공 없이 파일로 옮김(복사만 함)
├── week1/  metrics_demo.py validate_dataset.py(학습자료 그대로) datasets/llm_dataset.jsonl(정답지 30건) tests/
├── stubs/deepeval/          # 가짜 deepeval (LLM 호출 없음, 글자 2-gram 포함율로 채점)
├── week2/  evaluators/ executor/ material/(원문 테스트) fixed/(수정본) tests/ datasets/
├── week3/  analyzers/ my_agent/(가짜 Agent+ToyGraph) tests/ datasets/
└── week4/  analyzers/ evaluators/ executor/ reports/ config/ tests/ main.py compare.py Jenkinsfile
            main_integrated.py · compare_ext.py (make_variants.py가 원문에서 바뀐 줄만 치환해 생성)
```

## 2. 학습자료 코드를 어떻게 옮겼는가

“먼저 그대로 옮겨 실행”하는 규칙을 지키려고 `verify/extract_code.py`가 마크다운의 코드 블록을 **복사만** 합니다(손으로 옮기지 않음). 옮긴 뒤 전 파일이 `ast.parse` 구문 검사를 통과했고, 비교 연산자가 문서 변환 중 사라지지 않았음을 확인했습니다.

| 확인한 연산자 | 위치 | 결과 |
| --- | --- | --- |
| `1 <= score <= 5` | `judge.py` | 원문 그대로 |
| `m.score < row["threshold"]` | `test_llm.py` | 원문 그대로 |
| `self.calls <= self.fail_times`, `flaky.calls >= 2`, `flaky.calls <= MAX_RETRIES + 1` | `test_agent_exceptions.py` | 원문 그대로(`<=`가 `<`로 깨지지 않음) |
| `len(actual) > max_steps`, `len(calls) > max_calls` | 3주차 검증기 | 원문 그대로 |
| `actual.index(before) > actual.index(after)` | `state_validator.py` | 원문 그대로 |
| `d < -max_drop`, `len(new_failures) > max_new_failures` | `result_analyzer.py` | 원문 그대로 |

| 파일 | 상태 |
| --- | --- |
| 2주: `judge.py`, `llm_evaluator.py`, `retrieval_metrics.py`, `test_first.py`, `conftest.py`, `test_llm.py` | **그대로** 실행(`deepeval`만 스텁으로 대체) |
| 2주: `rag_evaluator.py` | 그대로 복사, **구문만 확인**(ragas 없음 → 실행 미검증) |
| 3주: `trace_collector.py`, `path_validator.py`, `tool_validator.py`, `state_validator.py`, `test_tool_validator.py`, `test_agent_exceptions.py` | **그대로** 실행 |
| 4주: `records.py`, `test_executor.py`, `main.py`, `result_store.py`, `result_analyzer.py`, `compare.py`, `report_generator.py`, 설정 YAML | **그대로** 실행 |
| 4주: `Jenkinsfile` | 그대로 복사, **문자열 구조만 확인**(Jenkins 실행 미검증) |
| 새로 만든 코드 | `consistency.py`, `diagnose.py`, `test_llm_fixed.py`(수정본), `tool_validator_ext.py`, `trace_sanitizer.py`, `scenario_schema.py`, `agent_dataset.jsonl`+생성기, `result_analyzer_ext.py`, `main_integrated.py`, `compare_ext.py`, 스텁·가짜 Agent, 모든 `test_day*.py` |

학습자료 코드가 **실행 오류를 낸 곳은 없었습니다**(구문·임포트 오류 0건). 고친 것은 모두 “동작은 하지만 결함이 있는” 곳이며 §5에 있습니다.

## 3. 항목별 검증 결과

### Week 1

1주차는 정답지가 “모범 답안 예시”가 중심이라, 코드로 **확정**할 수 있는 부분(Day 2 지표, Day 4~5 데이터셋·검증 스크립트)과 **정답지 문서와 파일의 일치**를 실행으로 확인했습니다. 외부 패키지는 쓰지 않았습니다.

| 항목 | 검증 방법 | 결과 |
| --- | --- | --- |
| Day 2 `metrics_demo.py` 기본 | **실행**(학습자료 그대로) | `{'accuracy': 0.7, 'precision': 0.8, 'recall': 0.6667, 'f1': 0.7273}` (TP 4, FP 1, TN 3, FN 2) |
| Day 2 변형 3종 표 | **실행** | 기본 / Precision 낮춤(TP 6, FP 3, TN 1, FN 0 → P 0.667, R 1.0, F1 0.8) / Recall 낮춤(TP 2, FP 0, TN 4, FN 4 → P 1.0, R 0.333, F1 0.5). 정답지 표와 일치. 기본과 Precision 낮춤은 Accuracy가 둘 다 0.7로 같지만 오류 유형이 다름 |
| Day 2 경계값 | **실행** | 전부 0 예측 → accuracy 0.4, 나머지 0.0(ZeroDivision 없음) / 빈 입력 → 전부 0.0 / 완벽 예측 → 전부 1.0 / F1은 조화평균 / 손계산 교차 확인 |
| Day 3 사람 vs Judge 비교표 | **실행**(계산) | 5건 정확 일치율 80% 목표는 **미달**, ±1점 허용 일치율은 **0.8**. 5건은 너무 작은 표본임을 확인. Judge 3회 반복의 평균·범위 표 계산, 주의 필요한 응답은 C 하나뿐 |
| Day 3 임계값 환산 | **실행** | threshold 0.8 = 5점 만점에서 **4점 이상**(4, 5점만 통과) |
| Day 3 템플릿 3종 | **정적 확인** | Faithfulness 템플릿의 필수 구성 포함, 정답지 변형 3종은 5/3/1 척도·reason 먼저, 템플릿에 `format` 가능. LLM 호출은 **미검증** |
| Day 4~5 데이터셋 30건 | **실행**(정답지 JSON 블록을 `datasets/llm_dataset.jsonl`로 저장) | normal 10 / boundary 10 / invalid 10, 총 30. 정답지 JSON 블록과 파일이 동일, 학습자료의 샘플 3줄과 파일의 해당 줄이 동일 |
| Day 4~5 `validate_dataset.py` | **실행**(학습자료 그대로) | 출력 `유형별 건수: {'normal': 10, 'boundary': 10, 'invalid': 10} / 총 30`, `검증 통과`. 종료 코드 정상 |
| Day 4~5 데이터셋 규칙 | **실행** | id 규칙, 첫 10건 4/3/3, 스키마 필드 8개, 행당 metrics ≤ 3, invalid마다 `must_not_include`, `must_include`와 `must_not_include` 겹침 없음, threshold 0~1, `context` 전부 null, 카테고리별 기대 지표 |
| Day 5 오류 감지 | **실행** | JSON 문법 오류, 한 레코드가 여러 줄, 필수 필드 누락, threshold 문자열·퍼센트, id 중복, category 오류 3종, 빈 줄(줄 번호 유지), 종료 코드 1, 오류 누적 수집 |
| Day 6 평가 기준서 | **정적 확인** | 6개 절이 템플릿과 정답지에서 동일, 평가 항목 5개에 빈 칸 없음, 기준서의 임계값이 데이터셋과 일치, `TC-I-006` 존재, “30건의 90% = 27건” |
| Day 1 비교표·사례 3건 | **정적 확인** | 정답지에 사례 3건과 5개 영역 분류가 있음. 공개 사례 조사는 **모범 형식만** 제공(미검증) |
| Day 1 실제 AI 품질 이슈 사례 | **미검증** | 사건을 조회하지 않음. 사용자가 직접 확인한 사례로 채움 |
| Day 3 실제 Judge 점수 | **미검증** | 실제 모델 필요. 예시 값 |


### Week 2

| 항목 | 검증 방법 | 결과 |
| --- | --- | --- |
| Day 7 `test_first.py` 흐름 | **실행**(스텁 deepeval) | 원문 테스트 1 passed. 무관한 문장은 `AssertionError`, threshold 0.5에서 PASS → 0.9에서 FAIL로 전환. **점수 값은 스텁 값이라 실제 DeepEval과 무관** |
| Day 7 설치·버전·호출 수 | **미검증** | deepeval 미설치. 본인 환경 값 |
| Day 8 `build_metrics`/`to_test_case` | **실행**(스텁) | 키 5개, 기본 임계값 0.7/0.7/0.8, `context` null → `retrieval_context` None. 데이터의 모든 `metrics` 이름이 키에 존재. Faithfulness는 11건 모두 생략됨. 설정 키 불일치(`relevance` 무시됨) 확인 |
| Day 8 실제 점수·reason | **미검증** | 본인 환경 값 |
| Day 9 Judge 모듈 | **실행** | 코드블록 JSON 파싱, 0·6·−1 거부, JSON 없음 오류, 정규화(0, 0.25, 0.5, 0.75, 1.0), 실패 시 `None`(호출 3회), 재시도 후 성공(호출 2회), reason 누락 시 `""`, 프롬프트 중괄호, 저장(한글·null) — Day 9 테스트 파일 15개(편차·일치율 계산 포함) |
| Day 9 3회 편차 | **실행**(계산) | `[4,3,4]` range 1·평균 3.667·정규화 0.25 / `[5,5,5]` 0·5.0·0.0 / `[3,2,4]` 2·3.0·0.5. 가능한 125개 조합 전수 확인: 정수 점수에서 “0.1 이하”는 range 0만 통과 |
| Day 9 call_llm 실제 구현, GEval 대 Judge | **미검증** | 실제 API·DeepEval 없음 |
| Day 10 recall/precision@k | **실행**(**가상 데이터 10건**) | k=1: 0.200/0.300, k=3: 0.700/0.333, k=5: 0.900/0.260. R-09는 k=10까지 recall 0. 단일 정답 건의 precision@5 ≤ 0.2 |
| Day 10 Ragas 3개 Metric | **미검증** | ragas 없음(구문만 확인) |
| Day 10 검색/생성 분류 규칙 | **실행** | `classify_failure` 3가지 분기 |
| Day 11 pytest 배관 | **실행**(별도 프로세스, 가짜 모델·스텁) | 수집 30 / 통과 30 / JSON 30행(전부 passed true) / 기준 답안 변경 시 30 FAIL, JSON 30행 `passed:false` / `-k "TC-N"` → 10건(20 deselected) / `--lf` → 2 passed, 28 deselected |
| Day 11 **결함** | **실행** | Judge 실패 2건 → 원본 JSON **28행**, 수정본 **30행**(`passed:null`, `errors`) |
| Day 12~13 일치율 계산 | **실행** | 8/10 = 0.8(가상의 예시 값), `None`은 분모 제외 |
| Day 12~13 시간·비용·사람-Judge 일치 | **미검증** | 본인 환경 값 |

### Week 3

| 항목 | 검증 방법 | 결과 |
| --- | --- | --- |
| Day 14 정의서·합격 조건·시나리오 3건 | **모범 답안**(실행 아님) | AG-001~003은 스키마 검증기 통과 |
| Day 15 `collect_trace`/`node_path`/`validate_path` | **실행**(ToyGraph) | 경로 5노드, `recursion_limit` 기본 25·덮어쓰기, 노드 예외는 `trace["error"]`에 기록, 정상 3경로가 같은 `expected_path`(부분 수열)로 통과, 노드 생략 시 오류 1건 |
| Day 15 민감정보 스캔·마스킹 | **실행**(새 코드) | 마스킹 전 `['api_key','email']`, 후 `[]`, 긴 값 잘라 저장 |
| Day 16 `test_tool_validator.py` 6케이스 | **실행**(원문 그대로) | 6 passed |
| Day 16 호출 오류 4종 | **실행** | 이름·필수 인자·타입·중복 호출 각각 자기 메시지 1건. **중복은 원본 `validate_tools`가 못 잡음**(오류 0건) → `forbid_duplicates` 확장판이 잡음 |
| Day 17 5개 Mock Trace | **실행** | 정상 0건 / State 누락 1건 / State 유실 2건 / 순서 위반 1건 / 노드 생략 1건(+`check_order` 위반). `check_order`: `after` 없음 → `[]`, `before` 없음 → 위반, 첫 등장만 비교 |
| Day 17 `merge_state` 대 실제 State | **실행**(ToyGraph만) | 완전 일치. 실제 LangGraph는 **미검증** |
| Day 18 학습자료 3개 테스트 | **실행**(원문 그대로) | 가짜 Agent에서 3 passed |
| Day 18 5개 장애 테스트 | **실행** | 일시 실패(호출 2회) / 지속 실패(호출 3회 = `MAX_RETRIES+1`) / 깨진 JSON / Tool 실패 / `recursion_limit` 10에서 중단 |
| Day 18 일부러 깨뜨리기 | **실행**(`-p no:cacheprovider`, 별도 프로세스) | `MAX_RETRIES=0`: 실패 3개(학습자료 일시 실패 + 엄격한 일시·지속 실패). `MAX_RETRIES=5`: 실패 2개(학습자료 지속 실패 + 엄격 지속 실패). 학습자료 지속 실패 테스트는 `MAX_RETRIES=0`에서 **통과**(`<=` 상한만 검사) |
| Day 19~20 시나리오 20건 | **실행** | 20건·ID 연속·중복 0·카테고리 4/4/4/5/3·스키마 오류 0, 깨진 행 8종 거부 |
| 실제 LangGraph/LLM/Tool, ToolCorrectnessMetric, 환각 Judge | **미검증** | 본인 환경 |

### Week 4

| 항목 | 검증 방법 | 결과 |
| --- | --- | --- |
| Day 21 `ResultRecord` | **실행** | 12필드·순서가 표와 일치, `created_at` 자동 채움, `None` 유지, 설정 YAML 로드 |
| Day 22 종료 코드(스텁 평가기) | **실행**(`main.py` 원문, 별도 프로세스) | 모두 통과 0 / FAIL 1건 1 / 평가 오류 1건 2(나머지 케이스 계속) / 미달+오류 2 / 필드 누락 행 2(`KeyError: 'input'`) |
| Day 22 **결함** | **실행** | 깨진 JSON 줄 → traceback·**종료 코드 1**, 파일 없음 → 1, 0건 → **종료 코드 0**, 설정에 없는 지표 → 평가 오류(`KeyError: 'completeness'`). `main_integrated.py`에서 3건 모두 2로 수정 |
| Day 22 래퍼의 실제 평가기 호출 | **미검증** | 문서의 래퍼 예시는 DeepEval 의존, 같은 계약의 스텁으로 실행기만 검증 |
| Day 23 저장·조회 | **실행** | 2 run 저장, `summary`(예: `('correctness', 0.817, 0.667, 3)`), `recent_runs` 최신순, NULL 저장, 실패 목록·PASS율 SQL, 인젝션 문자열 안전, 문자열 이어 붙이기는 `OperationalError` |
| Day 23 **함정 2** | **실행** | 원본 `main.py`: `aiqa.db`·`last_run_id.txt` **없음**. `main_integrated.py`: JSON+DB+`last_run_id.txt` 모두 생성 |
| Day 24~25 `compare_runs` | **실행** | 자기 비교 OK / 같은 점수 OK / 신규 실패 1건(0.9→0.5) **REGRESSION**(평균 −0.08) / 평균 −0.06 하락: `max_drop=0.05` REGRESSION, `0.1` OK / `only_in_base`·`only_in_new` 집계 |
| Day 24~25 **함정 1** | **실행** | 기준 5건 vs 신규 4건+오류 1건 → `OK`, `only_in_base=1`. 보강안 → `INCOMPLETE`, `compare_ext.py` 종료 코드 2 |
| Day 24~25 `max_drop` 근거 | **실행**(계산) + 설명 | 정수 Judge 1점 = 0.25, 30건에서 1건 = 0.008, `max_drop=0.05` ≈ 1점 하락 6건 |
| Day 24~25 실제 프롬프트 변경 | **미검증** | 본인 환경 값 |
| Day 28~29 `compare.py` | **실행**(원문, 별도 프로세스) | 기준 없음 → 0(건너뜀) / `--set-baseline` → 0 / 같은 점수 → 0 / 회귀 → **3** |
| Day 28~29 기준 관리 **결함** | **실행** | 이전 baseline 미해제로 되돌리기 실패(`get_baseline`이 계속 최신 run 반환). `compare_ext.py`로 수정 |
| Day 28~29 Jenkinsfile | **정적 확인만** | 단계 순서, `returnStatus`, `unstable`/`error` 분기, 중괄호 짝, `archiveArtifacts`, 비밀값 비출력. **Jenkins 실행·빌드 상태 표시는 미검증** |
| Day 30 7개 시나리오 | **실행** | 모두 자동 테스트로 통과(정상 0 / 미달 1 / 오류 2 / 회귀 / 동일 OK / 누락 집계 / 특수 문자) |
| Day 31 HTML | **실행** | `<script>alert(1)</script>` → `&lt;script&gt;…`, `"><img onerror=1>` → `&quot;&gt;&lt;img onerror=1&gt;`, 원문 `<script>`/`<img`/`<b>` 0회, ERROR → FAIL → PASS 순서 |

## 4. “이미 확인한 사실”(작업 지시서)과의 대조

지시서의 사실이 그대로 재현되는지 확인했고, **다르게 나온 부분은 실제 값을 따랐습니다**.

| 지시서의 사실 | 재현 여부 | 실제 값 / 차이 |
| --- | --- | --- |
| Judge 모듈이 가짜 `call_llm`으로 8개 테스트 통과 | 동작은 모두 재현 | 동작 8종 이상을 확인하고 Day 9 테스트 파일은 편차·일치율 계산까지 합쳐 15개. 동작 목록은 지시서와 같음 |
| 3회 편차 `[4,3,4]`, `[5,5,5]`, `[3,2,4]` | **재현** | 3.667/range 1, 0, 3.0/range 2. 정수 점수에서 “0.1 이하”는 range 0만 통과(125개 조합 전수) |
| recall/precision@k 수치 | **재현**(데이터는 새로 구성) | 지시서에는 “연습용 가상 검색 결과 10건”의 원본이 없어서, **같은 평균이 나오도록 직접 만든 가상 데이터**를 썼다. 결과 수치는 지시서와 일치. R-09는 k를 늘려도 recall 0 |
| Day 11: 30 수집·30 통과·JSON 30행, 변경 시 30 FAIL, `-k` 10건 | **재현** | 같음 |
| Day 11 결함: Judge 실패 2건 → JSON 28행, 수정안으로 30행 | **재현** | 28행 → 30행. `passed:null`+`errors` 기록 |
| 3주: 검증기 4종을 ToyGraph로 19개 테스트 통과 | **다름(구성만)** | 이 검증은 테스트를 **더 세분화**해 주차 전체 67개(검증기 Mock 6+원문 3 포함). 19개라는 숫자는 재현 대상이 아니라 구성의 차이이며 모두 통과 |
| `validate_tools`가 중복 호출을 못 잡음, `forbid_duplicates` 확장 | **재현** | 같은 호출 2번 → 오류 0건(원본), 확장판 → `중복 호출: … 2회` |
| Day 17 5개 케이스, `check_order` 경계 동작 | **재현** | `before` 없음 → 위반, `after` 없음 → `[]` |
| Day 18: 일시 실패 호출 2회, 지속 실패 호출 3회, 깨진 JSON, Tool 실패, `recursion_limit` | **재현** | 같음 |
| `MAX_RETRIES = 0`이면 `test_transient`, `test_persistent` 2개가 실패 | **부분 재현(차이 있음)** | 내 구성에서는 **3개**가 실패: 학습자료 일시 실패 + 엄격한 일시 실패 + 엄격한 지속 실패. **학습자료 그대로의 지속 실패 테스트는 통과**(`<=` 상한만 보기 때문). “지속 실패 테스트가 실패한다”는 지시서의 사실은 정확한 횟수(`==`)로 검사할 때만 성립함 |
| Flaky의 `<=`가 `<`로 깨졌는지 확인 | **확인** | 원문에 `<=` 그대로 |
| Day 19~20: 20건(정상 4, Tool 4, Flow·State 4, 예외 5, 환각 3) | **재현** | 같음 |
| 종료 코드 0/1/2 | **재현** | 같음 |
| `compare_runs` 결과 6가지 | **재현** | 같음(자기 자신 OK, 동일 OK, 신규 실패 REGRESSION −0.08, −0.06은 0.05 REGRESSION·0.1 OK, only_in_*) |
| 함정 1(평가 오류 → OK) | **재현** | `only_in_base=1`, OK. 보강안 INCOMPLETE |
| 함정 2(main.py의 DB·last_run_id.txt 누락) | **재현** | 두 파일 모두 없음 → 연결 코드 추가 후 확인 |
| `compare.py` 종료 코드 0/0/0/3 | **재현** | 같음 |
| HTML 이스케이프 | **재현** | `&lt;script&gt;` 확인 |
| SQL 예 | **재현** | 같음 |

## 5. 학습자료·지시서에서 발견한 결함 (수정 여부)

| # | 주차 | 결함 | 수정 |
| --- | --- | --- | --- |
| 1 | 2 | Metric 예외 시 케이스가 결과 JSON에서 사라짐(28행) | **수정·재검증**(`test_llm_fixed.py`, 30행) |
| 2 | 2 | “편차 0.1 이하”가 정수 점수에서는 range 0만 통과 | 정답지에 명시(코드 결함 아님) |
| 3 | 2 | 설정 키 `relevance` ↔ `relevancy` 불일치(값 무시) | 설계 메모에 반영(코드는 학습자료 그대로) |
| 4 | 2 | `test_llm.py`의 판정이 `row["threshold"]`만 쓰고 Metric threshold는 안 씀 | 설계 메모에 반영(코드 읽기로 확인) |
| 5 | 2·3·4 | “Python 3.9 이상” 안내와 `X \| None` 표기가 모순(3.10 이상 필요) | 정답지에 3.10 이상 권장 명시(**3.9 실행은 미검증**, 언어 사양에 근거) |
| 6 | 3 | `validate_tools`가 중복 호출을 못 잡음 | **수정·재검증**(`forbid_duplicates`) |
| 7 | 3 | 지속 실패 테스트가 `<=`만 검사해 재시도 제거를 못 잡음 | **수정·재검증**(`==` 테스트 추가, 일부러 깨뜨리기로 확인) |
| 8 | 3 | `check_order` 첫 등장만 비교, `check_no_state_loss`의 한계 | 리포트의 “검증기 한계”에 기록(수정 안 함) |
| 9 | 4 | 함정 1: 평가 오류가 비교 verdict에 반영 안 됨 | **수정·재검증**(`compare_runs_ext`, `compare_ext.py`) |
| 10 | 4 | 함정 2: `main.py`가 DB와 `last_run_id.txt`를 안 만듦 | **수정·재검증**(`main_integrated.py`) |
| 11 | 4 | 깨진 JSON·파일 없음 → 종료 코드 1, 0건 → 종료 코드 0 | **수정·재검증**(`main_integrated.py`, 종료 코드 2) |
| 12 | 4 | `--set-baseline`이 이전 기준을 해제하지 않아 되돌리기 불가 | **수정·재검증**(`compare_ext.py`) |
| 13 | 4 | 설정 YAML `thresholds`에 쓰는 지표가 모두 있지 않음(`completeness` 등) | 설계 메모에 반영(설정에 지표 추가 필요) |
| 14 | 4 | `save_run` 빈 레코드 `IndexError`, 같은 `run_id` 재저장 시 중복 | 주의사항으로 기록(`main_integrated.py`는 0건을 먼저 처리) |
| 15 | 4 | Jenkinsfile이 `tests/unit`, `PyYAML`, `last_run_id.txt`를 가정 | 환경 준비 체크리스트에 기록(실행 미검증) |
| 16 | 1 | `validate_dataset.py`: 빈 파일도 “검증 통과”(총 0건) | 코드는 학습자료 그대로. 유형별 건수를 눈으로 확인하도록 정답지에 명시 |
| 17 | 1 | `validate_dataset.py`: `threshold: true`가 통과(bool은 int의 하위 타입) | 기록만(수정 안 함) |
| 18 | 1 | `validate_dataset.py`: id 접두와 category 불일치(`TC-B-999`+normal)를 못 잡음 | 기록만 |
| 19 | 1 | `validate_dataset.py`: id 없는 행이 2개면 “필드 누락” 대신 `KeyError`로 종료 | 기록만 |
| 20 | 1 | `validate_dataset.py`: JSON은 유효하나 객체가 아닌 줄(`[1, 2]`, `"문자열"`, `123`)에서 `AttributeError`/`TypeError` | 기록만 |
| 21 | 1 | `validate_dataset.py`: `must_include` 원소의 타입은 검사 안 함 | 기록만 |

## 6. 미검증으로 남긴 것

| 영역 | 이유 | 정답지에서의 처리 |
| --- | --- | --- |
| 1주차 공개 AI 품질 이슈 사례, Judge 실제 점수 | 사건 조회·실제 모델 없음 | 분류 틀과 작성 형식만 제공, 값은 직접 확인 |
| DeepEval(`AnswerRelevancyMetric`, `GEval`, `FaithfulnessMetric`, `ToolCorrectnessMetric`)의 실제 점수·호출 횟수 | 패키지 미설치, API 키·비용 | 스텁으로 흐름만 검증. 점수는 “본인 환경 값” |
| Ragas 3개 Metric | 패키지 미설치 | 구문만 확인, “본인 환경 값” |
| LangGraph(`stream` 형태, 리듀서, 체크포인터) | 패키지 미설치 | `ToyGraph`로 검증기 로직만 확인 |
| 실제 LLM API(`call_llm`, `run_model` 예시, 에이전트 호출) | API 없음 | 예시 코드에 “미검증” 표시 |
| Jenkins 파이프라인·빌드 상태·아티팩트 보관 | Jenkins/Docker 없음 | Jenkinsfile 문자열 구조와 종료 코드만 확인 |
| Python 3.9에서 `X \| None` 표기 | 3.9 없음 | 언어 사양상 3.10 필요(**실행 미검증**) |
| 환각 LLM Judge, 사람-Judge 일치율, 재현성의 실제 편차 | 실제 모델 필요 | “본인 환경 값” |

## 7. 오늘의 실습 항목 체크리스트(커버리지)

학습자료의 “오늘의 실습” 체크박스를 모두 나열하고, 각 항목이 정답지의 어디에 있는지 표시했습니다(누락 방지용).

### Week 1 (정답지 소제목 기준 · 확인 파일은 `verify/week1/tests/`)

| Day | 항목 | 정답지 소제목 | 유형 |
| --- | --- | --- | --- |
| 1 | 통과로 보이지만 품질이 낮은 응답 3개 | Day 1 / 1 | 모범 답안 |
| 1 | 1페이지 비교표 | Day 1 / 2 | 모범 답안 |
| 1 | 공개 AI 품질 이슈 2개 | Day 1 / 3 | 형식만(사례 미조회) |
| 2 | `metrics_demo.py` 변형 결과 | Day 2 / 1 | **확정 정답**(실행) |
| 2 | Precision·Recall이 더 중요한 판단 | Day 2 / 2 | 모범 답안 |
| 2 | 지표별 활용 사례 | Day 2 / 3 | 모범 답안 |
| 3 | 템플릿 3개 변형 | Day 3 / 1 | 모범 답안(구조 정적 확인) |
| 3 | 사람 vs Judge 비교표 | Day 3 / 2 | 확정(계산)+예시 값 |
| 3 | Judge 3회 반복 | Day 3 / 3 | 확정(계산)+예시 값 |
| 4 | 스키마 확정 | Day 4 / 1 | **확정 정답**(8필드) |
| 4 | 10건(4/3/3) | Day 4 / 2 | **확정 정답** |
| 4 | “관찰 가능한가” 리뷰 | Day 4 / 3 | 모범 답안 |
| 5 | 30건 완성 | Day 5 / 1 | **확정 정답**(10/10/10) |
| 5 | 검증 스크립트 실행 | Day 5 / 2 | **확정 정답**(출력 일치) |
| 5 | 흔한 오류와 수정 | Day 5 / 3 | **확정 정답**(8종 감지) |
| 6 | 최종 확인 체크포인트 | Day 6 / 1 | 확정(파일 대조) |
| 6 | 평가 기준서 | Day 6 / 2 | 모범 답안(구조·임계값 확인) |
| 6 | 평가 항목 정의서·테스트 시나리오·회고 | Day 6 / 3~4 | 모범 답안 |

(1주차는 학습자료의 체크박스 개수를 따로 세지 않고 정답지 소제목을 기준으로 정리했습니다.)

### Week 2 (체크박스 18개 + 종료 전 점검 4)

| Day | 항목 | 정답지 소제목 | 유형 |
| --- | --- | --- | --- |
| 7 | 가상환경·설치·버전 기록 | Day 7 / 1 | 본인 환경 값 |
| 7 | 무관한 문장으로 실패 확인 | Day 7 / 2 | 본인 환경 값(배관 확인) |
| 7 | threshold 0.9 기록 | Day 7 / 3 | 본인 환경 값(배관 확인) |
| 7 | LLM 호출 수 | Day 7 / 4 | 본인 환경 값 |
| 8 | 5건에 적용 | Day 8 / 1 | 본인 환경 값 |
| 8 | 예상과 다른 건 2개 분석 | Day 8 / 2 | 모범 답안 |
| 8 | 설정 파일 설계 메모 | Day 8 / 3 | 모범 답안(+결함 3·4) |
| 9 | `call_llm` 구현·5건 채점·저장 | Day 9 / 1 | 확정 정답(동작) + 본인 환경 값(점수) |
| 9 | 3회 편차 | Day 9 / 2 | **확정 정답** |
| 9 | GEval 대 Judge | Day 9 / 3 | 본인 환경 값 |
| 10 | RAG 10건 구성 | Day 10 / 1 | 모범 답안 |
| 10 | Ragas 실행·분류 | Day 10 / 2 | 본인 환경 값 + 규칙 확정 |
| 10 | k=1, 3, 5 | Day 10 / 3 | **확정 정답**(가상 데이터) |
| 10 | 10건의 해석 주의 | Day 10 / 4 | 모범 답안 |
| 11 | `run_model` 구현 | Day 11 / 1 | 모범 답안 |
| 11 | 30건 실행·JSON | Day 11 / 2 | **확정 정답** |
| 11 | 기준 답안 변경 FAIL | Day 11 / 3 | **확정 정답** |
| 11 | 실패 메시지 점검 | Day 11 / 4 | 모범 답안 |
| 12~13 | 신뢰도 점검 표·분석 문서 | Day 12~13 | 확정(계산)+모범 답안 |
| 종료 전 | 4항목 | Day 12~13 / 종료 전 점검 | 표로 정리 |

(Day 7·10·11은 각 4개, Day 8·9는 각 3개 → 18개. Day 12~13의 점검표·템플릿은 체크박스가 아니다.)

### Week 3 (체크박스 19개 + 종료 전 점검 4)

| Day | 항목 | 정답지 소제목 | 유형 |
| --- | --- | --- | --- |
| 14 | 검증 대상 정의서 | Day 14 / 1 | 모범 답안 |
| 14 | 7개 항목 합격 조건 | Day 14 / 2 | 모범 답안 |
| 14 | 결정적 대 Judge 표시 | Day 14 / 3 | 확정(학습자료 표) |
| 14 | AG-001~003 | Day 14 / 4 | 확정(스키마 통과) |
| 15 | Trace JSON 저장 | Day 15 / 1 | 확정+본인 환경 값 |
| 15 | 정상 3건 경로 확정 | Day 15 / 2 | **확정 정답**(가짜 그래프) |
| 15 | 노드 생략 탐지 | Day 15 / 3 | **확정 정답** |
| 15 | 민감정보 확인 | Day 15 / 4 | 확정(새 코드) |
| 16 | `TOOL_SPECS` 선언 | Day 16 / 1 | 모범 답안 |
| 16 | Mock 통과·실제 Trace | Day 16 / 2 | **확정 정답** |
| 16 | 잘못된 호출 4종 | Day 16 / 3 | **확정 정답**(중복은 확장판) |
| 17 | 5개 Mock Trace | Day 17 / 1 | **확정 정답** |
| 17 | 절대 순서 2개 | Day 17 / 2 | 모범 답안 |
| 17 | State 필드 목록 | Day 17 / 3 | 모범 답안 |
| 17 | `merge_state` 비교 | Day 17 / 4 | 확정(ToyGraph)+미검증(LangGraph) |
| 18 | 정책 5종 | Day 18 / 1 | 모범 답안 |
| 18 | 테스트 5개 | Day 18 / 2 | **확정 정답** |
| 18 | 일부러 깨뜨리기 | Day 18 / 3 | **확정 정답** |
| 18 | 결함 기록 | Day 18 / 4 | 모범 답안 |
| 19~20 | 시나리오 20건·합격 기준·리포트·종료 전 점검 | Day 19~20 / 1~4 | 확정+모범 답안 |

### Week 4 (체크박스 17개 + 최종 체크리스트 12)

| Day | 항목 | 정답지 소제목 | 유형 |
| --- | --- | --- | --- |
| 21 | 다이어그램 | Day 21 / 1 | 모범 답안 |
| 21 | 레코드 정의 | Day 21 / 2 | **확정 정답** |
| 21 | 변경 항목 메모 | Day 21 / 3 | 모범 답안 |
| 22 | `evaluate_case` 래퍼 | Day 22 / 1 | 모범 답안(+스텁 검증) |
| 22 | `--limit 3` 실행 | Day 22 / 2 | **확정 정답** |
| 22 | 잘못된 데이터 → 종료 코드 2 | Day 22 / 3 | **확정 정답**(+결함 3·4) |
| 23 | DB 저장 추가 | Day 23 / 1 | **확정 정답**(함정 2) |
| 23 | 2회 실행·summary | Day 23 / 2 | **확정 정답** |
| 23 | SQL 2개 | Day 23 / 3 | **확정 정답** |
| 24 | 두 run 비교 | Day 24 / 1 | 확정(합성)+본인 환경 값 |
| 24 | 망가뜨려 REGRESSION | Day 24 / 2 | 확정(합성)+본인 환경 값 |
| 25(선택) | `max_drop` 재설정·근거 | Day 25 / 1 | 확정(관계)+모범 답안 |
| 25(선택) | 남은 것만 정리 | Day 25 / 2 | 메모 |
| 26·27 | 휴식 | Day 26·27 | 메모 |
| 28 | Pipeline Job·Evaluate 실행 | Day 28 / 1 | 본인 환경 값(미검증) |
| 28 | UNSTABLE/FAILURE 확인 | Day 28 / 2 | 종료 코드 확정, 상태 표시 미검증 |
| 29 | 기준 지정·Regression Compare | Day 29 / 1 | **확정 정답**(종료 코드), 상태 표시 미검증 |
| 29 | `results/` 보관 | Day 29 / 2 | 본인 환경 값 |
| 30 | 통합 검증 7개 | Day 30 | **확정 정답** |
| 31 | HTML·README·발표·최종 체크리스트 | Day 31 / 1~4 | 확정+모범 답안 |

Day 19~20(3주), Day 30~31(4주), Day 12~13(2주)에는 체크박스형 “오늘의 실습”이 없고 점검표·구성안·템플릿이 있어, 그 내용을 실습 항목으로 보고 답했습니다(각 정답지 본문에도 밝힘).

## 8. 숫자 대조 결과(5단계)

정답지의 핵심 숫자를 실행 출력과 대조했습니다.

| 정답지의 숫자 | 근거(실행) | 일치 |
| --- | --- | --- |
| week1 69 / week2 41 / week3 67 / week4 68개 통과(합계 245) | 각 `pytest -q` 마지막 줄(`69 passed`, `41 passed`, `67 passed`, `68 passed`) | ✓ |
| Day 2 표: 0.7/0.8/0.667/0.727, 0.7/0.667/1.0/0.8, 0.6/1.0/0.333/0.5 | `test_answer_key_table`, `test_rounded_values_match_the_printed_table` | ✓ |
| 5건 일치율: 정확 80% 미달, ±1점 0.8 | `test_agreement_misses_first_target_80_percent`, `test_one_point_tolerance_agreement_is_80_percent` | ✓ |
| 30건 = 10/10/10, `검증 통과` | `test_cli_output_matches_the_answer_key`, `test_answer_key_dataset_passes_validator` | ✓ |
| 30 collected, 30 passed, JSON 30행, 30 FAIL, `-k` 10/30 | `test_day11_pipeline.py` 단언 | ✓ |
| 28행 → 30행 | `test_defect_original_loses_rows…`, `test_fix_keeps_30_rows…` | ✓ |
| recall/precision 0.2/0.3, 0.7/0.333, 0.9/0.26 | `test_recall_precision_at_k` | ✓ |
| `[4,3,4]` 3.667·1·0.25, `[3,2,4]` 3.0·2·0.5 | `test_consistency_numbers` | ✓ |
| MAX_RETRIES 0 → 실패 3개, 5 → 실패 2개 | `test_day18_mutation.py` | ✓ |
| 시나리오 20건 4/4/4/5/3 | `test_twenty_rows_ids_and_distribution` | ✓ |
| 종료 코드 0/1/2, 깨진 JSON 1, 0건 0 | `test_day21_22_design_executor.py` | ✓ |
| `summary` `('correctness', 0.817, 0.667, 3)` | `test_summary_excludes_unmeasurable_rows` | ✓ |
| −0.08 REGRESSION, −0.06의 0.05/0.1 | `test_day24_25_compare.py` | ✓ |
| `compare.py` 0/0/0/3 | `test_day28_29_ci_regression.py` | ✓ |
| 평균 0.783·PASS율 0.667·건수 3 (HTML) | `test_report_structure_and_row_order` | ✓ |

정답지에 쓰인 “가상의 예시 값”(분석 문서 예시, 호출 수 180회, 변동폭 0.04 등)은 모두 문장에 그렇게 표시했습니다. 실제 사고 사례와 실존 서비스의 수치는 쓰지 않았습니다(발표 자료의 사례는 사용자가 직접 확인한 공개 사례로 채우도록 안내).
