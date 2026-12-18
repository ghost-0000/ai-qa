# AIQA Practice

**AI Quality Assurance(AIQA) 4주 집중 학습 과정**의 학습 자료, 실습 정답지, 정답지 검증 코드, 실제 LLM 평가 실습 코드를 모아 둔 저장소입니다.

- 프로젝트명: AI Quality Evaluation Platform
- 학습 기간: 2026.12.01 ~ 2026.12.31 (일일 3~4시간)
- 대상: 3년 차 QA 엔지니어
- 최종 목표: LLM·RAG·AI Agent의 품질을 정량 평가하고 결과를 자동 분석하는 Pytest 기반 평가 시스템 구현

## 학습 로드맵

| 주차 | 주제 | 핵심 내용 |
| --- | --- | --- |
| 1주차 | AI 품질 평가 기초 | 평가 지표(Accuracy/Precision/Recall/F1), LLM-as-a-Judge, Golden Dataset 30건 설계, 평가 기준서 |
| 2주차 | LLM·RAG 평가 자동화 | DeepEval 지표, Judge 구현, 검색 지표, RAG 파이프라인 평가 |
| 3주차 | AI Agent 전문 검증 | Trace 수집, 경로·Tool 호출·상태 검증, 예외 시나리오, 변이 테스트 |
| 4주차 | AIQA 통합 시스템 구현 | 평가 실행기, 결과 저장·비교, 회귀 검증, CI(Jenkins), 리포트 생성 |

## 디렉터리 구조

```text
aiqa_practice/
├── data/        # 학습 계획, 주차별 학습자료, 용어 정리, 보충자료(.docx/.md), 예제 데이터셋
│   ├── 입문/      #   입문 과정 1~6주차
│   ├── 심화/      #   심화 과정 1~4주차 + llm_dataset.jsonl/xlsx
│   └── 보충자료/   #   지표 치트시트, LLM-as-a-Judge, Red Teaming, CI/CD 등 14종
├── answers/     # "오늘의 실습" 정답지 (1~4주차), 평가 기준, 검증 기록(VERIFICATION.md)
├── verify/      # 정답지 코드를 실제로 실행·검증하는 테스트 (외부 API 없이 동작)
│   ├── week1~4/   #   주차별 코드와 테스트
│   ├── stubs/     #   가짜 deepeval (LLM 호출 없이 글자 2-gram 포함율로 채점)
│   └── test_all_weeks.py
├── real_eval/   # 실제 LLM(Gemini/Ollama)을 호출하는 평가 실습
│   ├── datasets/  #   llm_dataset.jsonl (Golden Dataset)
│   ├── evaluators/ #  judge.py, llm_evaluator.py
│   ├── executor/  #   model_runner.py (피평가 모델 호출)
│   ├── tests/     #   test_day8_real*.py
│   └── results/   #   judge_results.json
└── AIQA_answerkey_claudecode_prompt.md  # 정답지 작성·검증을 지시한 프롬프트
```

## 주요 구성 요소

### `answers/` — 정답지
- `AIQA 1주차 오늘의 실습 정답지.md`, `week2_answers.md`, `week3_answers.md`, `week4_answers.md`
- 항목을 **확정 정답 / 모범 답안 + 체크포인트 / 본인 환경 값** 세 유형으로 분류해 제시합니다.
- `VERIFICATION.md`: 무엇을 실행해 확인했고 무엇을 검증하지 못했는지 기록합니다.
- `AI Evaluation Criteria.md`: AI 평가 기준서.

### `verify/` — 정답지 검증
외부 API 없이 정답지의 코드와 숫자를 재현합니다. DeepEval·Ragas·LangGraph·Jenkins·실제 LLM API는 스텁이나 구조 확인으로 대체했고, 미검증 항목은 `VERIFICATION.md`에 표시되어 있습니다.

| 주차 | 대표 모듈 |
| --- | --- |
| week1 | `metrics_demo.py`, `validate_dataset.py` |
| week2 | `evaluators/` (judge, consistency, retrieval_metrics, rag_evaluator, diagnose) |
| week3 | `analyzers/` (trace_collector, path/tool/state_validator, trace_sanitizer), `my_agent/` (가짜 Agent) |
| week4 | `executor/test_executor.py`, `analyzers/` (result_store, result_analyzer), `compare.py`, `reports/`, `main.py`, `Jenkinsfile`, `config/evaluation_config.yaml` |

### `real_eval/` — 실제 모델 평가
- 피평가 모델과 Judge 모델로 Gemini(`gemini-3.5-flash-lite`)를 쓰고, DeepEval 지표용 Judge로는 로컬 Ollama(`qwen3:8b`)도 선택할 수 있습니다.
- 데이터셋은 `normal / boundary / invalid` 3종 30건이며, 각 케이스에 `must_include`, `must_not_include`, `metrics`, `threshold`가 정의되어 있습니다.

## 시작하기

### 요구 사항
- Python 3.13 (검증 환경 기준)
- `verify/`: `pytest`, `PyYAML` (`verify/requirements.txt`)
- `real_eval/`: `deepeval`, `google-genai`, (선택) Ollama 실행 환경

### 설치 (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r verify/requirements.txt
pip install deepeval google-genai      # real_eval 실습용
```

### 정답지 검증 실행

```powershell
cd verify
pytest -q                 # 1~4주차를 주차별 별도 프로세스로 실행
cd week2; pytest -q       # 특정 주차만 실행
```

기록된 결과: week1 69 / week2 41 / week3 67 / week4 68 — 총 **245개 통과** (`answers/VERIFICATION.md` 참고).

### 실제 LLM 평가 실행

```powershell
$env:GOOGLE_API_KEY = "<your-api-key>"
cd real_eval
pytest -s
```

Ollama Judge를 쓰려면 `ollama serve`로 서버(`http://localhost:11434`)를 띄우고 `qwen3:8b` 모델을 받아 두세요.

### 4주차 통합 시스템 실행 예

```powershell
cd verify\week4
python main.py --config config/evaluation_config.yaml --type llm rag agent --limit 5
```

종료 코드: `0` 통과 / `1` 품질 기준 미달 / `2` 평가 자체 오류.

## 평가 설정 (`config/evaluation_config.yaml`)

| 항목 | 기본값 |
| --- | --- |
| correctness / relevance / faithfulness 임계값 | 0.80 |
| tool_correctness / task_completion 임계값 | 0.85 |
| 회귀 허용 하락폭 `max_drop` | 0.05 |
| 신규 실패 허용 `max_new_failures` | 0 |

## 주의 사항

- API 키는 환경 변수(`GOOGLE_API_KEY`)로만 주입하고 코드나 저장소에 넣지 마세요.
- `real_eval/`은 실제 API 호출이므로 비용과 응답 편차가 발생합니다. 점수는 "이 범위면 정상" 기준으로 판단하세요.
- 정답지의 가상 예시 값은 표시된 그대로 예시일 뿐, 실제 측정값이 아닙니다.
