"""Day 7: DeepEval 첫 평가 배관. deepeval은 스텁이므로 '점수 값'이 아니라 흐름(PASS/FAIL 전환)만 검증한다."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, _StubMetric
from deepeval.test_case import LLMTestCase

WEEK = Path(__file__).resolve().parents[1]
Q = "비밀번호 재설정 방법을 알려줘"
GOOD = "로그인 화면에서 '비밀번호 찾기'를 누른 뒤 가입 이메일로 받은 링크로 재설정합니다."
BAD = "오늘 점심으로 김치찌개를 먹었습니다."


def test_verbatim_first_test_passes_with_stub(tmp_path):
    # 목표: 교재의 첫 테스트(material/tests/test_first.py)를 한 글자도 고치지 않고 스텁 환경의
    #       별도 pytest 프로세스에서 실행해, 교재 코드와 스텁이 호환되어 '1 passed'가 나오는지 확인한다.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(WEEK), str(WEEK.parent / "stubs")])}
    r = subprocess.run([sys.executable, "-m", "pytest", str(WEEK / "material/tests/test_first.py"), "-q",
                        "-p", "no:deepeval", "-p", "no:cacheprovider", "-c", str(WEEK / "pytest.ini")],
                       env=env, cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")   # conftest가 cwd에 results/를 쓰므로 tmp에서 실행
    print("returncode:", r.returncode)
    print("stdout:", r.stdout)
    print("stderr:", r.stderr)
    assert "1 passed" in r.stdout, r.stdout + r.stderr


def test_unrelated_answer_fails():
    # 목표: 질문과 무관한 답변(BAD)은 임계값(0.5) 미만이라 평가가 실패(AssertionError)해야 한다.
    metric = AnswerRelevancyMetric(threshold=0.5)
    score = metric.measure(LLMTestCase(input=Q, actual_output=BAD))
    print(f"BAD 점수={score}, 임계값={metric.threshold}, 통과여부={metric.is_successful()}")
    with pytest.raises(AssertionError):
        assert_test(LLMTestCase(input=Q, actual_output=BAD), [AnswerRelevancyMetric(threshold=0.5)])


def test_threshold_raise_flips_result():
    # 목표: 같은 답변(GOOD)이라도 임계값을 0.5 -> 0.9로 올리면 통과에서 실패로 뒤집히는지 확인한다.
    case = LLMTestCase(input=Q, actual_output=GOOD)
    score = AnswerRelevancyMetric(threshold=0.5).measure(case)
    print(f"GOOD 점수={score} (임계값 0.5 -> 통과 예상, 0.9 -> 실패 예상)")
    assert_test(case, [AnswerRelevancyMetric(threshold=0.5)])          # 0.5에서는 통과
    with pytest.raises(AssertionError):
        assert_test(case, [AnswerRelevancyMetric(threshold=0.9)])      # 0.9로 올리면 실패


def test_llm_call_counting_pattern():
    """비용 연습: measure 호출 횟수를 세는 방법(실제 LLM 호출 수는 본인 환경에서 로깅으로 센다)."""
    # 목표: measure()를 2번 부르면 호출 카운터가 정확히 2가 되는지 확인해, 평가 1건당 LLM 호출(=비용)을 세는 패턴을 익힌다.
    _StubMetric.calls = 0
    m = AnswerRelevancyMetric(threshold=0.5)
    m.measure(LLMTestCase(input=Q, actual_output=GOOD))
    m.measure(LLMTestCase(input=Q, actual_output=BAD))
    print("measure 호출 횟수:", _StubMetric.calls)
    assert _StubMetric.calls == 2
