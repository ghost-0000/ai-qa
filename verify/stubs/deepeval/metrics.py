import re

JUDGE_FAIL_MARK = "__JUDGE_FAIL__"      # 이 표식이 응답에 있으면 Judge 호출 실패를 흉내 낸다


def _bigrams(text: str) -> set:
    s = re.sub(r"\s+", "", (text or "").lower())
    return {s[i:i + 2] for i in range(len(s) - 1)}


class _StubMetric:
    calls = 0                                   # measure 호출 횟수(비용 계산 연습용)

    def __init__(self, threshold=0.5, include_reason=False, **kw):
        self.threshold, self.include_reason = threshold, include_reason
        self.score = None
        self.reason = None

    def _reference(self, case):
        return case.expected_output or case.input

    def measure(self, case):
        type(self).calls += 1
        _StubMetric.calls += 1
        if JUDGE_FAIL_MARK in (case.actual_output or ""):
            raise RuntimeError("stub judge failure")
        ref = _bigrams(self._reference(case))
        act = _bigrams(case.actual_output)
        score = len(ref & act) / len(ref) if ref else 0.0
        if case.expected_output is None:        # 기준 답안이 없으면 질문 대비 포함율을 2배로 완화(스텁 임의 규칙)
            score = min(1.0, score * 2)
        self.score = round(score, 3)
        self.reason = f"stub bigram containment={self.score}"
        return self.score

    def is_successful(self):
        return self.score is not None and self.score >= self.threshold


class AnswerRelevancyMetric(_StubMetric):
    pass


class FaithfulnessMetric(_StubMetric):
    pass


class GEval(_StubMetric):
    def __init__(self, name="", criteria="", evaluation_params=None, threshold=0.5, **kw):
        super().__init__(threshold=threshold)
        self.name, self.criteria, self.evaluation_params = name, criteria, evaluation_params
