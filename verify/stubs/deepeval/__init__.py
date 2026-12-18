"""deepeval 가짜 대역(스텁). 실제 LLM을 호출하지 않는다. 배관(호출·판정 흐름) 검증 전용.
점수는 '기준 문장 대비 글자 2-gram 포함율'이라 의미 판단이 아니다. 실제 DeepEval 점수와 무관하다.
"""
from .metrics import _StubMetric


def assert_test(test_case, metrics):
    failed = []
    for m in metrics:
        m.measure(test_case)
        if not m.is_successful():
            failed.append(f"{type(m).__name__}(score={m.score}, threshold={m.threshold})")
    if failed:
        raise AssertionError("Metrics failed: " + ", ".join(failed))
