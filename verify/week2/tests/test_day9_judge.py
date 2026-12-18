"""Day 9: judge.py(학습자료 코드 그대로) 검증. call_llm만 가짜로 바꾼다."""
import itertools
import json
from pathlib import Path

import pytest
from evaluators import judge
from evaluators.consistency import consistency, within_tolerance

DATASET = Path(__file__).resolve().parents[1] / "datasets/llm_dataset.jsonl"


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(judge.time, "sleep", lambda s: None)


def fake_llm(*responses):
    """응답을 순서대로 반환하고, Exception 객체면 던진다. calls 속성으로 호출 횟수 확인."""
    it = iter(responses)

    def f(prompt):
        f.calls += 1
        r = next(it)
        if isinstance(r, Exception):
            raise r
        return r
    f.calls = 0
    return f


def test_parse_json_inside_codeblock():
    # 목표: 설명 글과 ```json 코드블록이 섞인 응답에서도 JSON만 뽑아 dict로 파싱하는지 확인한다.
    out = judge.parse_json('설명...\n```json\n{"reason": "핵심 포함", "score": 4}\n```\n끝')
    print("파싱 결과:", out)
    assert out == {"reason": "핵심 포함", "score": 4}


@pytest.mark.parametrize("bad", [0, 6, -1])
def test_parse_rejects_out_of_range(bad):
    # 목표: 점수가 1~5 범위를 벗어나면(0, 6, -1) '범위 밖 점수' ValueError로 거부하는지 확인한다.
    with pytest.raises(ValueError, match="범위 밖 점수") as e:
        judge.parse_json(json.dumps({"reason": "x", "score": bad}))
    print(f"score={bad} -> {e.value}")


def test_parse_without_json_raises():
    # 목표: 응답에 JSON이 아예 없으면 'JSON 없음' ValueError를 내는지 확인한다.
    with pytest.raises(ValueError, match="JSON 없음") as e:
        judge.parse_json("점수는 4점입니다")
    print("에러 메시지:", e.value)


def test_normalization_1_to_5_maps_to_0_to_1(monkeypatch):
    # 목표: Judge 점수 1~5가 0.0~1.0(0, 0.25, 0.5, 0.75, 1.0)으로 올바르게 정규화되는지 확인한다.
    got = []
    for s in [1, 2, 3, 4, 5]:
        monkeypatch.setattr(judge, "call_llm", fake_llm(json.dumps({"reason": "r", "score": s})))
        got.append(judge.judge("q", "e", "a", "c")["normalized"])
    print("정규화 결과:", got)
    assert got == [0.0, 0.25, 0.5, 0.75, 1.0]


def test_failure_returns_none_not_zero(monkeypatch):
    # 목표: Judge 호출이 계속 실패하면 0점이 아니라 None을 돌려주고, 재시도 2회(총 3회) 후 포기하는지 확인한다.
    f = fake_llm(*[TimeoutError("down")] * 3)
    monkeypatch.setattr(judge, "call_llm", f)
    r = judge.judge("q", "e", "a", "c")
    print("결과:", r, "/ 호출 횟수:", f.calls)
    assert r["score"] is None and r["normalized"] is None       # 0점이 아니라 None
    assert r["reason"].startswith("Judge 실패")
    assert f.calls == 3                                          # retries=2 -> 총 3회


def test_retry_then_success(monkeypatch):
    # 목표: 첫 호출이 실패해도 재시도에서 성공하면 정상 점수(5점 -> 1.0)를 얻고 호출은 2회인지 확인한다.
    f = fake_llm(TimeoutError("1회차"), '{"reason": "ok", "score": 5}')
    monkeypatch.setattr(judge, "call_llm", f)
    r = judge.judge("q", "e", "a", "c")
    print("결과:", r, "/ 호출 횟수:", f.calls)
    assert r["score"] == 5 and r["normalized"] == 1.0 and f.calls == 2


def test_missing_reason_defaults_to_empty_string():
    # 목표: 응답에 reason이 없어도 빈 문자열로 채워 에러 없이 파싱되는지 확인한다.
    out = judge.parse_json('{"score": 3}')
    print("파싱 결과:", out)
    assert out == {"reason": "", "score": 3}


def test_prompt_keeps_literal_json_braces():
    # 목표: PROMPT.format() 이후에도 예시 JSON의 중괄호({"reason": ..., "score": ...})가 깨지지 않고 그대로 남는지 확인한다.
    p = judge.PROMPT.format(question="Q", expected="E", answer="A", criteria="C")
    print("프롬프트:\n", p)
    assert '{"reason": "...", "score": <1-5>}' in p


def test_default_call_llm_is_a_placeholder():
    # 목표: 기본 call_llm은 실제 구현이 없는 자리표시자라 호출하면 NotImplementedError가 나는지 확인한다.
    with pytest.raises(NotImplementedError) as e:
        judge.call_llm("x")
    print("에러:", repr(e.value))


def test_five_rows_scored_and_saved(monkeypatch, tmp_path):
    """Day 9 실습 1: 5건 채점 -> results/judge_results.json 저장(4번째는 Judge 실패 = None으로 기록)."""
    # 목표: 5건을 채점해 JSON으로 저장하고, 실패 건(4번째)은 None으로 기록되며 한글이 그대로 저장되는지 확인한다.
    rows = [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()][:5]
    plan = [5, 4, 3, None, 2]
    out = []
    for r, s in zip(rows, plan):
        def llm(prompt, s=s):
            if s is None:
                raise TimeoutError("down")
            return json.dumps({"reason": "핵심 포함", "score": s}, ensure_ascii=False)
        monkeypatch.setattr(judge, "call_llm", llm)
        out.append({"id": r["id"], **judge.judge(r["input"], r["expected_output"], r["expected_output"], "정확성")})
    path = tmp_path / "results" / "judge_results.json"
    judge.save(out, str(path))
    saved = json.loads(path.read_text(encoding="utf-8"))
    print("저장 건수:", len(saved))
    print("normalized:", [x["normalized"] for x in saved])
    print("파일 내용:\n", path.read_text(encoding="utf-8"))
    assert len(saved) == 5
    assert [x["normalized"] for x in saved] == [1.0, 0.75, 0.5, None, 0.25]
    assert "핵심 포함" in path.read_text(encoding="utf-8")        # ensure_ascii=False: 한글 그대로 저장


# ---- 3회 반복 편차 (Day 9 실습 2) -------------------------------------------------
def test_consistency_numbers():
    # 목표: 같은 입력을 3회 채점한 점수의 평균·범위·정규화 범위(편차)가 올바르게 계산되는지 확인한다.
    for scores in ([4, 3, 4], [5, 5, 5], [3, 2, 4]):
        print(scores, "->", consistency(scores))
    assert consistency([4, 3, 4]) == {"n": 3, "mean": 3.667, "range": 1, "range_normalized": 0.25}
    assert consistency([5, 5, 5]) == {"n": 3, "mean": 5, "range": 0, "range_normalized": 0.0}
    assert consistency([3, 2, 4]) == {"n": 3, "mean": 3.0, "range": 2, "range_normalized": 0.5}


def test_integer_scores_pass_point_one_tolerance_only_when_range_is_zero():
    # 목표: 정수 점수는 허용오차 0.1을 만족하려면 3회 점수가 모두 같아야 함(범위 0)을 125개 모든 조합으로 확인한다.
    passed = 0
    for t in itertools.product(range(1, 6), repeat=3):          # 가능한 모든 3회 조합 125개
        assert within_tolerance(list(t), 0.1) == (max(t) == min(t))
        passed += within_tolerance(list(t), 0.1)
    print("허용오차 0.1 통과 조합 수:", passed, "/ 125")


def test_pass_fail_agreement_example_8_of_10():
    # 목표: 사람과 Judge의 통과/실패 판정 일치율을 계산하고(8/10=0.8), 평가 오류(None)는 분모에서 제외하는지 확인한다.
    from evaluators.consistency import pass_fail_agreement
    human = [True] * 7 + [False] * 3
    judge = [True] * 6 + [False, False, False, True]        # 10건 중 8건 일치(가상의 예시 값)
    a = pass_fail_agreement(human, judge)
    b = pass_fail_agreement([True, False], [True, None])
    print("일치율:", a, "/ None 제외 일치율:", b)
    assert a == 0.8
    assert b == 1.0      # None(평가 오류)은 분모에서 제외
