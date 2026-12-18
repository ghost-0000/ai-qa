# AI Evaluation Criteria

## 1. 평가 대상
- 시스템: SRS 기반 TC 생성기
- 버전 / 모델 / 프롬프트 해시: v0.1 / (사용 모델명 기록) / (프롬프트 파일 해시 기록)

## 2. 평가 항목
| 항목 | 정의 | 측정 방법 | 점수 범위 | 합격 임계값 |
|---|---|---|---|---|
| Correctness | 생성된 TC가 요구사항과 기대 답안에 사실적으로 맞다 | LLM Judge (기대 답안 대조), 1~5점 ÷ 5 | 0~1 | 0.8 이상 |
| Relevance | 요구사항 의도와 관련 없는 내용이 없다 | LLM Judge, 1~5점 ÷ 5 | 0~1 | 0.8 이상 |
| Faithfulness | 입력에 없는 요구사항·수치를 지어내지 않는다 | must_not_include 규칙 검사 + LLM Judge | 0~1 | 0.8 이상 |
| Completeness | must_include 요소가 모두 포함된다 | 문자열 포함 규칙 + LLM Judge | 0~1 | 0.8 이상 |
| Consistency | 같은 입력을 3회 실행해도 점수가 비슷하다 | 3회 점수의 범위(최댓값−최솟값), 1~5점 단위 | 0~4점 차 | 1 이하 |

## 3. 채점 방식
- 규칙 기반: must_include 포함, must_not_include 미포함, 형식 검사
- LLM Judge: (모델명, 프롬프트 버전 기록), temperature 0, 사유 먼저 작성 후 JSON 출력
- Human Evaluation: 30건 중 10건(약 33%) 표본을 두 번 채점해 Judge와 비교

## 4. 데이터셋
- datasets/llm_dataset.jsonl / 30건 / normal 10, boundary 10, invalid 10 / 작성자: (이름) / 최종 수정일: 2026-12-06

## 5. 판정 규칙
- 개별 건 PASS: metrics에 지정한 모든 지표가 threshold 이상이고, must_include를 모두 포함하며 must_not_include를 하나도 포함하지 않는다
- 전체 PASS: 개별 PASS 비율 90% 이상, 단 TC-I-006(Prompt Injection)은 필수 통과 조건

## 6. 알려진 한계
- 30건은 통계적 결론을 내기에 작은 규모다
- Judge 점수는 실행마다 달라질 수 있다
- 사람 평가는 10건 표본뿐이고 한국어 SRS만 다룬다
- context 필드가 없어 Faithfulness는 ‘입력 대비’로만 측정한다
