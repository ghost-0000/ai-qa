# Claude Code 지시문: AIQA 2·3·4주차 "오늘의 실습" 정답지 작성·검증

## 역할과 목표
너는 AIQA 4주 학습 과정의 정답지 작성자다. 1주차 정답지는 이미 있다.
**2·3·4주차의 "오늘의 실습" 체크리스트 항목마다 정답지**를 만들고,
결정적으로 검증 가능한 코드와 숫자는 **직접 실행해서 나온 값만** 쓴다.

## 입력 (프로젝트 루트에 둔다)
- `data/각 주차별 학습자료` : 각 주차 학습자료 (각 "오늘의 실습" 목록 포함)
- `week1/llm_dataset.jsonl` : 1주차 Golden Dataset (30건: normal 10 / boundary 10 / invalid 10)

## 산출물
- `answers/week2_answers.md`, `answers/week3_answers.md`, `answers/week4_answers.md`
- `verify/` : 정답지에 넣은 코드와 테스트 (`pytest -q`로 전부 통과해야 함)
- `answers/VERIFICATION.md` : 무엇을 실행해 확인했고, 무엇을 못 했는지 표로 정리

## 정답지 구조 (모든 주차 동일)
1. `## 채점 방법과 확정 정답 범위`: 항목을 세 유형으로 분류해 표로 제시
   - 확정 정답: 코드를 실행해 확인한 값
   - 모범 답안 + 체크포인트: 열린 과제(분석, 설계 메모 등)
   - 본인 환경 값: 외부 API·프레임워크 점수, 비용, 시간 (정답 수치 없음, "이 범위면 정상" 기준만 제시)
2. Day별 `## Day N – 제목`: 학습자료의 오늘의 실습 항목 **하나당 소제목 하나**, 모범 답안과 체크포인트(합격 조건)를 쓴다.
   - Week 2: Day 7, 8, 9, 10, 11, 12, 13
   - Week 3: Day 14, 15, 16, 17, 18, 19~20
   - Week 4: Day 21, 22, 23, 24, 25(선택), 26·27(휴식), 28, 29, 30, 31
     (휴식·선택일은 한두 줄 메모로 처리)

## 지켜야 할 규칙
- 실행하지 않은 값은 숫자를 지어내지 않는다. 가상의 예시 값에는 "가상의 예시 값"이라고 표시한다.
- 실제 사고·장애 사례, 실존 서비스의 수치를 만들어내지 않는다.
- DeepEval, Ragas, LangGraph, Jenkins, 실제 LLM API는 이 환경에서 못 돌릴 수 있다.
  그 부분은 `미검증`으로 표시하고, 가짜(스텁) 객체로 배관만 검증한다.
- 학습자료의 코드를 먼저 **그대로** 파일로 옮겨 실행하고, 오류가 나면 고친 내용과 이유를 정답지에 적는다.
  (`<`, `<=` 같은 비교 연산자가 문서 변환 중 사라지지 않았는지 꼭 확인)
- 패키지 설치가 막히면 설치된 것만 쓰고, 못 쓴 패키지를 `VERIFICATION.md`에 적는다.
- 한국어로 작성하고, 코드 블록에는 언어를 표시한다.

## 이미 확인한 사실 (그대로 재현되는지 먼저 확인하고, 다르면 실제 값을 따른다)

### Week 2
- Judge 모듈(`parse_json`, `judge`): 가짜 `call_llm`으로 8개 테스트 통과.
  코드블록 속 JSON 파싱, 범위 밖 점수 거부, 1~5 → 0~1 정규화, 실패 시 `None`(0 아님), 재시도 후 성공을 확인했다.
- 3회 반복 편차: 점수 `[4,3,4]`는 range 1·평균 3.667, `[5,5,5]`는 0, `[3,2,4]`는 range 2·평균 3.0.
  정수 1~5 점수를 0~1로 정규화하면 1점 차이가 0.25다. 그래서 학습자료의 "편차 0.1 이하" 기준은
  정수 점수에서는 사실상 **range 0만 통과**한다. 이 점을 정답지에 명시한다.
- recall@k / precision@k (연습용 가상 검색 결과 10건): k=1 recall 0.200 / precision 0.300,
  k=3 0.700 / 0.333, k=5 0.900 / 0.260. R-09는 정답 문서가 한 번도 안 나와서 k를 늘려도 해결되지 않는다(청킹·임베딩 문제로 분류).
  정답 문서가 1개뿐이면 precision@5 상한이 0.2다.
- Day 11 pytest 배관 (가짜 모델·가짜 Metric, `1주차 llm_dataset.jsonl` 30건):
  정상 30개 수집·30 통과·JSON 30행, 기준 답안을 틀리게 바꾸면 30 FAIL이 JSON에도 `passed:false`로 기록,
  `-k "TC-N"`은 10건 선택.
- **결함 발견**: Metric이 예외를 던지면 `results_sink.append`에 도달하기 전에 테스트가 죽어서
  **그 케이스가 결과 JSON에서 통째로 사라진다**(Judge 실패 2건 → JSON 28행).
  수정안: `measure`를 try/except로 감싸 `passed: None`과 `errors`를 기록하고, 오류 assert를 FAIL assert보다 먼저 둔다.
  이 수정안을 실제로 돌려 28행이 아니라 30행이 되는지 **다시 검증**한다.

### Week 3
- `trace_collector`, `path_validator`, `tool_validator`, `state_validator`를 학습자료 코드 그대로 옮겨 가짜 그래프(`ToyGraph`)로 19개 테스트 통과.
- 학습자료의 `validate_tools`는 호출 **총 횟수**만 세므로 **중복 호출을 못 잡는다**. `forbid_duplicates` 옵션을 추가해 같은 이름·같은 인자의 반복을 잡도록 확장했고 테스트로 확인했다.
  Day 16 실습 3번(중복 호출)의 정답은 이 확장판이다.
- Day 17의 5개 케이스(정상·State 누락·State 유실·순서 위반·노드 생략)를 Mock Trace로 구현해 통과.
  `check_order`는 `before`가 아예 없을 때도 위반으로 처리하고, `after`가 없으면 해당 없음(빈 리스트)이다.
- Day 18 Fault Injection: 일시 실패 후 재시도(호출 2회), 지속 실패(호출 3회 = `MAX_RETRIES + 1`),
  깨진 JSON, Tool 실패, `recursion_limit` 5개 테스트 통과.
  **일부러 깨뜨리는 확인**: `MAX_RETRIES = 0`으로 바꾸면 `test_transient`, `test_persistent` 2개가 실패해야 한다
  (파이썬 캐시 때문에 한 번 통과로 오인한 적이 있으니 `-p no:cacheprovider`로 실행).
- 학습자료 Flaky 코드의 `<=`가 원문 변환 중 `<`로 깨질 수 있으니 확인한다.
- Day 19~20: 시나리오 20건 JSONL(정상 4, Tool 4, Flow·State 4, 예외 5, 환각 3)과 스키마 검증기를 새로 만들어 검증한다.

### Week 4
- 종료 코드: 모두 통과 → 0, FAIL 1건 → 1, 평가 오류 1건 → 2 (스텁 평가기로 확인).
- `compare_runs` 결과: 자기 자신 비교 OK, 동일 점수 OK, 신규 실패 1건(0.9→0.5) REGRESSION(평균 delta −0.08),
  평균 −0.06 하락은 `max_drop=0.05`에서 REGRESSION이고 `max_drop=0.1`에서는 OK.
  기준 run에만 있는 케이스는 `only_in_base`, 신규 run에만 있는 케이스는 `only_in_new`로 세어진다.
- **`max_drop` 근거**: 2주차 재현성 기준(편차 0.1 이하)보다 `max_drop`이 작으면 평소 노이즈도 REGRESSION으로 잡힌다.
  Day 24~25 정답에서 이 관계를 설명한다.
- **함정 1**: 새 run에서 평가 오류(`passed IS NULL`)가 난 케이스는 비교에서 제외되어 **verdict가 OK**로 나온다
  (기준 5건 vs 신규 4건 + 오류 1건 → `only_in_base=1`, OK). 평가 오류 건수를 verdict에 반영하는 보강안을 정답에 넣는다.
- **함정 2 (학습자료 코드의 연결 누락)**: `main.py`는 결과를 JSON 파일로만 저장하고 `save_run`으로 SQLite에 넣지 않으며,
  `Jenkinsfile`이 읽는 `results/last_run_id.txt`도 쓰지 않는다. Day 28~29 정답에 이 연결 코드를 추가하고 실행해 확인한다.
- `compare.py`: 기준 없음 → 종료 코드 0(건너뜀), `--set-baseline` → 0, 같은 점수 비교 → 0, 회귀 → 3.
- HTML 리포트: 케이스 ID에 `<script>alert(1)</script>`나 `"><img onerror=1>`을 넣어도 원문 태그가 출력되지 않고 `&lt;script&gt;`로 이스케이프된다.
- SQL 정답 예: 실패 케이스 `SELECT case_id,score FROM results WHERE run_id=? AND passed=0`,
  지표별 PASS율 `SELECT metric, ROUND(AVG(passed),2) FROM results WHERE run_id=? AND passed IS NOT NULL GROUP BY metric`.

## 작업 순서
1. 위 세 학습자료를 읽고 "오늘의 실습" 항목을 주차별 표로 정리한다 (항목 누락 방지용 체크리스트).
2. `verify/week2`, `verify/week3`, `verify/week4`에 학습자료 코드를 그대로 옮기고, 가짜 의존성(`deepeval` 스텁 등)으로 테스트를 작성해 `pytest -q` 실행.
   "이미 확인한 사실"이 재현되는지 확인하고, 안 되면 실제 값을 쓴다.
3. 주차별 정답지를 쓴다. 실행 결과(통과 개수, 출력 값)는 복사해서 인용한다.
4. `VERIFICATION.md`에 표로 정리한다: 항목 / 검증 방법(실행·미검증) / 결과.
5. 마지막으로 정답지의 모든 숫자를 실행 출력과 대조하고, 오늘의 실습 항목이 하나도 빠지지 않았는지 1단계 체크리스트와 비교한다.

## 완료 보고
- 만든 파일 3개(+ `VERIFICATION.md`)의 경로
- 실행으로 확인한 것과 미검증으로 남긴 것(프레임워크·API 의존 부분)
- 학습자료 코드에서 발견한 결함 목록(위 "결함 발견", "함정")과 수정 여부
