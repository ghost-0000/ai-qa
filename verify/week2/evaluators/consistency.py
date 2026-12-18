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
