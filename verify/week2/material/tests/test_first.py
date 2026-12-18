# tests/test_first.py
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase

def test_answer_relevancy():
    metric = AnswerRelevancyMetric(threshold=0.5, include_reason=True)
    case = LLMTestCase(
        input="비밀번호 재설정 방법을 알려줘",
        actual_output="로그인 화면에서 '비밀번호 찾기'를 누른 뒤 가입 이메일로 받은 링크로 재설정합니다.",
    )
    assert_test(case, [metric])
