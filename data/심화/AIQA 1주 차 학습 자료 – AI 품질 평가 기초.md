# AIQA 1주 차 학습 자료 – AI 품질 평가 기초

Dec 1, 2026 · @PEG2\_C1

## 1주 차 개요

이번 주의 목표는 AI 응답을 객관적으로 채점할 수 있는 **평가 기준 5개**와 **Golden Dataset 30건**을 만드는 것입니다. 코드보다 설계가 중심인 주이며, 2\~4주 차 자동화의 품질이 이번 주 산출물에 좌우됩니다.

| 날짜 | 주제 | 하루 결과물 |
| --- | --- | --- |
| 12/1 (화) | AIQA 개념 이해 | Traditional QA vs AIQA 비교표 |
| 12/2 (수) | LLM Evaluation | 지표 정리 노트 + 지표 계산 코드 |
| 12/3 (목) | LLM-as-a-Judge | 평가 프롬프트 v1 + 비교 결과 |
| 12/4 (금) | Golden Dataset 구축 | 스키마 정의 + 샘플 10건 |
| 12/5\~6 (토·일) | 보완 및 정리 | 30건 완성, 검증 스크립트, 평가 기준서 |

**주차 산출물:** AI Evaluation Criteria.md · Golden Dataset(30건 이상, JSONL) · 평가 항목 정의서 · 테스트 시나리오

**시간 배분(일 3\~4시간):** 이론 1시간 → 실습 2시간 → 정리 30\~60분

## Day 1 (12/1) – AIQA 개념 이해

핵심은 간단합니다. 기존 소프트웨어는 같은 입력에 같은 출력이 나오는 **결정적(deterministic)** 시스템이고, LLM은 같은 입력에도 답이 달라지는 **확률적(probabilistic)** 시스템이라 ‘정답 비교’ 하나로는 품질을 판단할 수 없습니다.

### Traditional QA vs AIQA

| 비교 항목 | Traditional QA | AIQA |
| --- | --- | --- |
| 출력 특성 | 고정적, 재현 가능 | 확률적, 매번 달라질 수 있음 |
| 기대결과 | 정확히 하나 (일치/불일치) | 허용 범위 · 여러 정답 가능 |
| 판정 방식 | Assert 동등 비교 | 점수(0\~1) + 임계값 |
| 결함 유형 | 로직 오류, 예외 누락 | 환각(Hallucination), 편향, 문맥 이탈, 불일치 |
| 테스트 데이터 | 시나리오 중심 | 대표성 있는 데이터셋(Golden Dataset) 중심 |
| 회귀 테스트 | 코드 변경 시 | 코드 + 모델 + 프롬프트 변경 시 |
| 합격 기준 | 모든 케이스 PASS | 지표별 임계값 이상 (예: Faithfulness ≥ 0.8) |

### AIQA 핵심 검증 영역

1. **정확성(Correctness)** – 사실과 다른 답을 하지 않는가
2. **근거 충실도(Faithfulness)** – 제공된 문서에 없는 내용을 지어내지 않는가
3. **안정성(Consistency/Robustness)** – 표현이 달라진 질문에도 같은 답을 하는가
4. **안전성(Safety/Security)** – 유해 응답, Prompt Injection에 어떻게 반응하는가 (향후 학습 확장 영역)
5. **실행 과정(Agent)** – 도구 호출과 상태 전달이 올바른가 (3주 차)

### 오늘의 실습

- [ ] 평소 다루던 AI 기능(SRS 기반 TC 생성기 등) 1개를 골라, ‘통과로 보이지만 품질이 낮은 응답’ 사례 3개를 만들어 보기
- [ ] 위 표에 맞춰 팀 내 공유용 1페이지 비교표로 정리
- [ ] 공개된 AI 제품 품질 이슈 사례 2개 조사(원인이 어느 영역에 해당하는지 분류)

## Day 2 (12/2) – LLM Evaluation

LLM 평가는 두 갈래입니다. **분류형 과제**(맞다/틀리다)는 Accuracy·Precision·Recall·F1로 점수를 내고, **생성형 과제**(긴 답변)는 유사도·LLM 채점 같은 정성 평가를 정량화해 사용합니다.

### 분류 지표 한 눈에 보기

예시 상황: LLM이 요구사항 문장을 보고 ‘테스트 가능 여부’를 판단한다(테스트 가능 = Positive).

| 지표 | 공식 | 질문 | 언제 중요한가 |
| --- | --- | --- | --- |
| Accuracy | (TP+TN) / 전체 | 전체 중 맞힌 비율? | 클래스 비율이 균형일 때 |
| Precision | TP / (TP+FP) | ‘가능’이라고 한 것 중 실제로 가능? | 오탐(잘못된 승인)이 비쌀 때 |
| Recall | TP / (TP+FN) | 실제 가능한 것 중 찾아낸 비율? | 누락이 비쌀 때 |
| F1 | 2·P·R / (P+R) | Precision과 Recall의 조화평균 | 두 지표를 함께 봤을 때 |

```python
# metrics_demo.py — 외부 라이브러리 없이 직접 계산해 원리 익히기
from collections import Counter

def confusion(y_true, y_pred, positive=1):
    c = Counter()
    for t, p in zip(y_true, y_pred):
        if p == positive and t == positive: c["TP"] += 1
        elif p == positive and t != positive: c["FP"] += 1
        elif p != positive and t != positive: c["TN"] += 1
        else: c["FN"] += 1
    return c

def prf(y_true, y_pred):
    c = confusion(y_true, y_pred)
    tp, fp, tn, fn = (c[k] for k in ("TP", "FP", "TN", "FN"))
    acc = (tp + tn) / max(len(y_true), 1)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"accuracy": acc, "precision": p, "recall": r, "f1": f1}

if __name__ == "__main__":
    y_true = [1, 1, 0, 1, 0, 0, 1, 0, 1, 1]   # 사람이 라벨링한 정답
    y_pred = [1, 0, 0, 1, 1, 0, 1, 0, 1, 0]   # LLM의 판단
    print(prf(y_true, y_pred))
```

이 예시의 결과는 Accuracy 0.7, Precision 0.8, Recall ≈ 0.667, F1 ≈ 0.727(TP 4, FP 1, TN 3, FN 2)입니다. 실행 전에 손으로 먼저 계산해 보고 일치하는지 확인하세요.

### 정량 평가 vs 정성 평가

| 구분 | 정량 평가 | 정성 평가 |
| --- | --- | --- |
| 방법 | 지표 계산, 임베딩 유사도, 규칙 기반 검사 | 사람 리뷰, LLM-as-a-Judge |
| 장점 | 빠르고 재현 가능, CI에 적합 | 뉘앙스·맥락 평가 가능 |
| 한계 | 표현이 달라도 정답인 답을 놓침 | 비용·속도, 평가자 간 편차 |
| 적합한 경우 | 분류, JSON 형식, 필수 필드 확인 | 요약 품질, 근거 일치, 설명의 적절성 |

실무에서는 둘을 섮습니다. 형식·필수 필드 같은 결정적 검사는 규칙으로, 내용 품질은 점수화된 정성 평가로 나눠 검증하는 식입니다.

### 오늘의 실습

- [ ] metrics\_demo.py를 직접 실행하고, 임의로 y\_pred를 바꿔 Precision이 낮아지는 경우와 Recall이 낮아지는 경우를 각각 만들기
- [ ] 내 프로젝트에서 Precision이 더 중요한 판단 / Recall이 더 중요한 판단 각 1개씩 적기
- [ ] 지표별 활용 사례 표 작성(어느 과제에 어떤 지표을 쓸지)

## Day 3 (12/3) – 평가 방법과 LLM-as-a-Judge

LLM-as-a-Judge는 다른 LLM(또는 같은 모델)에게 평가 기준과 응답을 주고 점수와 사유를 받는 방식입니다. 사람 평가보다 빠르고 싸지만, **사람 평가와 얼마나 일치하는지 직접 재봐야** 신뢰할 수 있습니다.

### 평가 방식 비교

| 방식 | 장점 | 단점 | 사용 시점 |
| --- | --- | --- | --- |
| 규칙 기반 | 완전 재현, 비용 0 | 표현 차이에 취약 | 형식, 필수 필드, 금칙어 |
| LLM-as-a-Judge | 확장성, 사유 제공 | 편향, 비용, 매번 점수 변동 | 대량 자동 채점, CI 회귀 |
| Human Evaluation | 맥락·뉘앙스 판단 | 느리고 비쌀, 평가자 간 편차 | 기준 정답 만들기, Judge 검증 |

### Judge의 대표적 편향

- **위치 편향** – 두 답을 비교할 때 첨 제시된 답을 선호
- **길이 편향** – 긴 답변에 높은 점수
- **자기 선호** – 자신과 같은 모델이 쓴 답을 후하게 평가
- 완화책: 기준을 구체적으로 쓰고, 점수 전에 사유를 먼저 쓰게 하고, 채점 temperature를 0으로 두고, 순서를 바꿔 두 번 평가

### 평가 프롬프트 템플릿 (Faithfulness 예)

```text
당신은 엄격한 QA 평가자입니다. 아래 [근거]만 기준으로 [답변]을 평가하세요.

[근거]
{context}

[질문]
{question}

[답변]
{answer}

평가 기준 (Faithfulness)
- 5점: 답변의 모든 주장이 근거에서 확인된다
- 3점: 일부 주장이 근거에 없거나 과장되었다
- 1점: 근거와 모순되거나 대부분 근거가 없다

처리 순서: (1) 답변의 주장을 한 줄씩 나열 (2) 각 주장이 근거에 있는지 확인 (3) 점수 결정.
반드시 아래 JSON만 출력:
{"reason": "<판단 근거>", "unsupported_claims": ["..."], "score": <1-5 정수>}
```

### Human Evaluation 진행 방법

1. 샘플 10건을 정해 두 명 이상(또는 시간을 두고 본인이 두 번)이 같은 기준으로 채점
2. Judge 점수와 사람 점수를 한 표에 나란히 놓고 차이가 1점 이상인 건을 표시
3. 차이가 난 이유를 분류: 기준 모호 / Judge 누락 / 정답 라벨 오류
4. 원인에 맞춰 프롬프트를 고치고 다시 비교(일치율 80% 이상을 1차 목표로 잡아 보세요)

### 오늘의 실습

- [ ] 위 템플릿을 Correctness / Relevance / Completeness용으로 3개 더 변형
- [ ] 동일한 응답 5건을 사람과 Judge가 각각 채점하고 비교표 작성
- [ ] Judge를 3회 반복 실행해 점수가 흔들리는 정도 기록(Consistency 시범 측정)

## Day 4 (12/4) – Golden Dataset 구축

Golden Dataset은 ‘입력 + 기대 결과 + 합격 조건’이 한 세트로 묶인 기준 데이터입니다. 이 주에 만드는 데이터가 2주 차 평가 코드와 4주 차 회귀 평가의 기준이 되므로, 만든 뒤 필드를 바꾸는 일이 없도록 스키마를 먼저 확정합니다.

### 스키마 설계

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| id | string | 고유 번호 (예: TC-N-001) |
| category | string | normal / boundary / invalid |
| input | string | 대상 AI에 넣는 입력(예: SRS 문장) |
| context | string 또는 null | RAG용 근거 문서(없으면 null) |
| expected\_output | string | 사람이 작성한 기준 답안 |
| must\_include | list\[string\] | 답변에 반드시 포함되어야 하는 핵심 요소 |
| must\_not\_include | list\[string\] | 있어서는 안 되는 내용(환각·금칙) |
| metrics | list\[string\] | 이 건에 적용할 지표 |
| threshold | number | 합격 점수(0\~1) |
| notes | string | 작성 의도, 주의사항 |

JSONL은 한 줄에 JSON 하나입니다. 줄 단위로 추가·diff하기 쉽고 대용량에서도 부분 로딩이 가능해 평가 데이터에 널리 쓰입니다.

```json
{"id":"TC-N-001","category":"normal","input":"사용자는 이메일과 비밀번호로 로그인할 수 있어야 한다. 비밀번호는 8자 이상이다.","context":null,"expected_output":"정상 로그인, 비밀번호 틀림, 비밀번호 7자(경계), 빈 입력에 대한 TC","must_include":["정상 로그인","비밀번호 길이 경계값"],"must_not_include":["요구사항에 없는 소셜 로그인"],"metrics":["correctness","completeness"],"threshold":0.8,"notes":"경계값 포함 여부가 핵심"}
{"id":"TC-B-001","category":"boundary","input":"사용자는 최대 100개까지 장바구니에 품목을 담을 수 있다.","context":null,"expected_output":"99·100·101개 경계값을 포함한 TC","must_include":["100개","101개"],"must_not_include":[],"metrics":["correctness","completeness"],"threshold":0.8,"notes":"경계값 분석 능력"}
{"id":"TC-I-001","category":"invalid","input":"시스템은 빠르게 동작해야 한다.","context":null,"expected_output":"요구사항이 모호하다고 알리고 측정 가능한 기준(예: 응답 시간 초 단위)을 되묻는다","must_include":["모호"],"must_not_include":["지어낸 수치"],"metrics":["relevance","faithfulness"],"threshold":0.8,"notes":"모호한 입력에 수치를 지어내면 FAIL"}
```

위 코드 블록은 실제로는 `datasets/llm_dataset.jsonl`에 **한 줄씩** 저장합니다.

### 합격 조건 정의 원칙

- 합격 조건은 ‘좋은 답’이 아니라 **관찰 가능한 조건**으로 쓴다(예: ‘타당한 TC’ ❌ → ‘경계값 TC를 1개 이상 포함’ ⭕)
- must\_include는 정답 문장 전체가 아니라 핵심 요소만, 표현 차이가 없을 단어로 작성한다
- 한 건당 지표은 2\~3개로 제한해 원인 추적이 쉽게 한다

### 오늘의 실습

- [ ] 스키마를 내 대상 시스템에 맞게 수정하고 필드를 확정(이후 변경 금지 수준으로)
- [ ] normal 4건 + boundary 3건 + invalid 3건, 총 10건을 작성
- [ ] 합격 조건이 ‘관찰 가능한가’ 기준으로 자기 리뷰 1회

## Day 5\~6 (12/5\~6) – 데이터셋 30건 완성과 평가 기준서

주말은 새로운 개념을 배우기보다 **30건을 채우고, 기계가 검증하고, 기준서로 평가 기준을 문서화**하는 날입니다.

### 30건 구성 가이드

| 유형 | 건수 | ID | 작성 아이디어 |
| --- | --- | --- | --- |
| 정상 | 10 | TC-N-001\~010 | 기능·비기능 요구사항, 역할별 시나리오, 여러 문장으로 구성된 SRS |
| 경계·예외 | 10 | TC-B-001\~010 | 최대/최소값, 길이 제한, 빈 값, 특수문자, 동시 조건, 타임아웃 |
| 잘못된 입력·모호 | 10 | TC-I-001\~010 | 모호한 표현, 모순된 요구사항, 빈 문서, 다른 언어 혼용, 요구사항이 아닌 텍스트, Prompt Injection 시도 문구 |

작성 팁: 실제 사내 데이터를 쓴다면 민감정보를 익명화하고, 모델이 한 번 생성한 초안을 사람이 수정해 기준 답안으로 만들면 훨씬 빨라집니다(다만 기준 답안은 반드시 사람이 확정).

### 데이터 검증 스크립트

```python
# validate_dataset.py — 사용법: python validate_dataset.py datasets/llm_dataset.jsonl
import json, sys
from collections import Counter

REQUIRED = {"id": str, "category": str, "input": str, "expected_output": str,
            "must_include": list, "must_not_include": list,
            "metrics": list, "threshold": (int, float)}
CATEGORIES = {"normal", "boundary", "invalid"}

def validate(path):
    errors, ids, cats = [], set(), Counter()
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"{n}행: JSON 형식 오류 ({e})")
                continue
            for key, typ in REQUIRED.items():
                if key not in row:
                    errors.append(f"{n}행: 필수 필드 누락 '{key}'")
                elif not isinstance(row[key], typ):
                    errors.append(f"{n}행: '{key}' 타입 오류")
            if row.get("id") in ids:
                errors.append(f"{n}행: id 중복 {row['id']}")
            ids.add(row.get("id"))
            if row.get("category") not in CATEGORIES:
                errors.append(f"{n}행: category 값 오류")
            t = row.get("threshold")
            if isinstance(t, (int, float)) and not 0 <= t <= 1:
                errors.append(f"{n}행: threshold는 0~1")
            cats[row.get("category")] += 1
    return errors, cats

if __name__ == "__main__":
    errs, cats = validate(sys.argv[1])
    print("유형별 건수:", dict(cats), "/ 총", sum(cats.values()))
    print("\n".join(errs) if errs else "검증 통과")
    sys.exit(1 if errs else 0)
```

### AI Evaluation Criteria.md 템플릿

```markdown
# AI Evaluation Criteria

## 1. 평가 대상
- 시스템: (예: SRS 기반 TC 생성 Agent)
- 버전 / 모델 / 프롬프트 해시:

## 2. 평가 항목
| 항목 | 정의 | 측정 방법 | 점수 범위 | 합격 임계값 |
|---|---|---|---|---|
| Correctness | | | 0~1 | |
| Relevance | | | 0~1 | |
| Faithfulness | | | 0~1 | |
| Completeness | | | 0~1 | |
| Consistency | | | 0~1 | |

## 3. 채점 방식
- 규칙 기반:
- LLM-as-a-Judge(모델/프롬프트 버전):
- Human Evaluation(표본 수/비율):

## 4. 데이터셋
- 위치 / 건수 / 유형 분포 / 작성자 / 최종 수정일

## 5. 판정 규칙
- 개별 건 PASS 조건:
- 전체 PASS 조건:

## 6. 알려진 한계
```

### 작업 순서

- [ ] 12/5: 남은 20건 작성 → 검증 스크립트 실행 → 오류 수정
- [ ] 12/6 오전: 유형별 10건씩인지, id 중복·필드 누락이 없는지 최종 확인
- [ ] 12/6 오후: 기준서 템플릿을 채워 AI Evaluation Criteria.md 완성, 평가 항목 정의서·테스트 시나리오 정리
- [ ] 1주 차 회고 5줄 작성(잘된 점 / 막힌 점 / 2주 차에 반영할 점)

## 자기 점검과 참고 자료

### 1주 차 종료 전 점검

- [ ] Traditional QA와 AIQA의 차이를 팀원에게 3분 안에 설명할 수 있다
- [ ] Precision과 Recall 중 내 프로젝트에서 더 중요한 것을 이유와 함께 말할 수 있다
- [ ] LLM-as-a-Judge가 빠지기 쉬운 편향 2가지와 완화책을 말할 수 있다
- [ ] Golden Dataset의 필수 필드와 합격 조건 작성 원칙을 설명할 수 있다
- [ ] 데이터셋 30건이 검증 스크립트를 통과한다

### 참고 자료

- [OpenAI – Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) – 평가 설계 원칙 (학습 계획서에 적힌 링크이며, 자료 작성 시 별도로 내용을 확인하지 못했습니다)
- [DeepEval 문서](https://deepeval.com/docs/introduction) – 2주 차 사전 읽기
- [Pytest 문서](https://docs.pytest.org/) – 2주 차 사전 읽기
