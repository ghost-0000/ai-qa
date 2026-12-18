from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase
from deepeval.models import GeminiModel
import os


judge = GeminiModel(
    model="gemini-3.5-flash-lite",
    api_key=os.getenv("GOOGLE_API_KEY"),        
    temperature=0,
)

# --- 호출 횟수 카운터 ---
calls = {"n": 0}
_orig_generate = judge.generate
def _counted_generate(*args, **kwargs):
    calls["n"] += 1
    return _orig_generate(*args, **kwargs)
judge.generate = _counted_generate

_orig_a_generate = judge.a_generate
async def _counted_a_generate(*args, **kwargs):
    calls["n"] += 1
    return await _orig_a_generate(*args, **kwargs)
judge.a_generate = _counted_a_generate

def test_answer_relevancy():
    # 목표: 실제 Gemini(심판 모델)로 질문과 답변의 관련성 점수를 내고, 임계값(0.5) 이상이면 통과하는지 확인한다.
    #       (현재 답변은 일부러 어색하게 바꿔 두었으니 점수와 reason을 눈으로 확인해 본다.)
    metric = AnswerRelevancyMetric(threshold=0.9, include_reason=True, model=judge)
    case = LLMTestCase(
        input="비밀번호 재설정 방법을 알려줘",
        # actual_output = "오늘 난방 온도를 25도로 재설정하기 위해 비밀번호를 변경 하였습니다. ",
        actual_output = "로그인 화면에서 '비밀번호 찾기'를 눌러 이메일 인증 후 새 비밀번호를 설정하세요",
        # actual_output = "로그인 화면에서 '비밀번호 찾기'를 누르세요. 가입한 이메일로 인증 링크가 전송됩니다. 저는 어제 점심으로 김치찌개를 먹었습니다. "
    )
    metric.measure(case)    # assert_test 전에 점수와 이유를 먼저 확인한다(Gemini를 한 번 더 호출함)
    print(f"점수={metric.score}, 임계값={metric.threshold}, 통과여부={metric.is_successful()}")
    print("이유:", metric.reason)
    print("LLM 호출 횟수:", calls["n"])
    assert_test(case, [metric])
