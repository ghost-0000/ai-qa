"""Day 10 실습 2번: 실패 건을 검색 문제/생성 문제로 나누는 단순 규칙. 학습자료에 없는 새 코드."""


def classify_failure(context_recall: float, faithfulness: float,
                     recall_min: float = 0.7, faith_min: float = 0.8) -> str:
    if context_recall < recall_min:
        return "검색 문제"          # 근거를 못 가져옴: 청킹·임베딩·인덱싱·top-k
    if faithfulness < faith_min:
        return "생성 문제"          # 근거는 가져왔는데 답변이 벗어남: 환각·프롬프트
    return "정상 또는 기타"
