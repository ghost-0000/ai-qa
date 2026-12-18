"""Day 24~25: compare_runs (학습자료 코드 그대로) + 평가 오류 보강(compare_runs_ext)."""
import pytest
from analyzers.result_analyzer import compare_runs
from analyzers.result_analyzer_ext import compare_runs_ext
from analyzers.result_store import connect, save_run
from evaluators.records import ResultRecord

TH = 0.8


def make_run(con, run_id, scores: dict, metric="correctness", errors=()):
    """scores = {case_id: score}. errors = 평가 오류(NULL) 케이스 ID 목록."""
    recs = [ResultRecord(run_id=run_id, case_id=c, eval_type="llm", metric=metric, score=s, threshold=TH,
                         passed=s >= TH, created_at="2026-12-24T10:00:00") for c, s in scores.items()]
    recs += [ResultRecord(run_id=run_id, case_id=c, eval_type="llm", metric=metric, score=None, threshold=TH,
                          passed=None, reason="Judge 실패", created_at="2026-12-24T10:00:00") for c in errors]
    save_run(con, recs)


@pytest.fixture
def con(tmp_path):
    return connect(str(tmp_path / "a.db"))


BASE5 = {f"C{i}": 0.9 for i in range(1, 6)}


def test_self_comparison_is_ok_with_zero_change(con):
    make_run(con, "base", BASE5)
    r = compare_runs(con, "base", "base", 0.05, 0)
    assert r["verdict"] == "OK" and r["metric_delta"] == {"correctness": 0.0}
    assert r["compared"] == 5 and r["new_failures"] == [] and r["only_in_base"] == r["only_in_new"] == 0


def test_identical_scores_in_two_runs_is_ok(con):
    make_run(con, "base", BASE5)
    make_run(con, "new", dict(BASE5))
    assert compare_runs(con, "base", "new", 0.05, 0)["verdict"] == "OK"


def test_one_new_failure_is_regression_with_mean_delta_minus_0_08(con):
    make_run(con, "base", BASE5)
    make_run(con, "new", {**BASE5, "C1": 0.5})                     # 0.9 -> 0.5 (PASS -> FAIL)
    r = compare_runs(con, "base", "new", 0.05, 0)
    assert r["verdict"] == "REGRESSION"
    assert r["new_failures"] == [("C1", "correctness")]
    assert round(r["metric_delta"]["correctness"], 3) == -0.08
    assert set(r["regressed_metrics"]) == {"correctness"}


def test_new_failure_alone_triggers_regression_even_if_mean_drop_is_small(con):
    make_run(con, "base", {f"C{i}": 0.9 for i in range(1, 11)})
    make_run(con, "new", {**{f"C{i}": 0.9 for i in range(1, 11)}, "C1": 0.7})     # 평균 -0.02
    r = compare_runs(con, "base", "new", 0.05, 0)
    assert round(r["metric_delta"]["correctness"], 3) == -0.02 and r["regressed_metrics"] == {}
    assert r["verdict"] == "REGRESSION"                            # 평균은 괜찮아도 개별 실패로 걸림
    assert compare_runs(con, "base", "new", 0.05, 1)["verdict"] == "OK"        # 허용 개수를 1로 두면 통과


@pytest.mark.parametrize("max_drop, verdict", [(0.05, "REGRESSION"), (0.1, "OK")])
def test_uniform_minus_0_06_drop_depends_on_max_drop(con, max_drop, verdict):
    make_run(con, "base", BASE5)
    make_run(con, "new", {c: 0.84 for c in BASE5})                 # 전부 PASS 유지, 평균 -0.06
    r = compare_runs(con, "base", "new", max_drop, 0)
    assert round(r["metric_delta"]["correctness"], 3) == -0.06 and r["new_failures"] == []
    assert r["verdict"] == verdict


def test_only_in_base_and_only_in_new_are_counted(con):
    make_run(con, "base", {"C1": 0.9, "C2": 0.9, "C3": 0.9})
    make_run(con, "new", {"C2": 0.9, "C3": 0.9, "C4": 0.9})
    r = compare_runs(con, "base", "new", 0.05, 0)
    assert (r["compared"], r["only_in_base"], r["only_in_new"]) == (2, 1, 1) and r["verdict"] == "OK"


# ---- 함정 1: 새 run의 평가 오류는 비교에서 빠져 verdict가 OK가 된다 -----------------------
def test_trap1_evaluation_error_in_new_run_is_silently_ignored(con):
    make_run(con, "base", BASE5)
    make_run(con, "new", {c: 0.9 for c in ["C1", "C2", "C3", "C4"]}, errors=["C5"])
    r = compare_runs(con, "base", "new", 0.05, 0)
    assert r["verdict"] == "OK"                                    # 평가가 한 건 터졌는데도 OK
    assert r["compared"] == 4 and r["only_in_base"] == 1


def test_trap1_fix_marks_run_as_incomplete(con):
    make_run(con, "base", BASE5)
    make_run(con, "new", {c: 0.9 for c in ["C1", "C2", "C3", "C4"]}, errors=["C5"])
    r = compare_runs_ext(con, "base", "new", 0.05, 0)
    assert r["verdict"] == "INCOMPLETE" and r["new_errors"] == [("C5", "correctness")] and r["base_errors"] == []
    assert compare_runs_ext(con, "base", "new", 0.05, 0, max_new_errors=1)["verdict"] == "OK"   # 허용 개수 옵션


def test_fix_keeps_regression_priority_and_ok_when_clean(con):
    make_run(con, "base", BASE5)
    make_run(con, "bad", {**BASE5, "C1": 0.5}, errors=["C9"])
    make_run(con, "good", dict(BASE5))
    assert compare_runs_ext(con, "base", "bad", 0.05, 0)["verdict"] == "REGRESSION"
    assert compare_runs_ext(con, "base", "good", 0.05, 0)["verdict"] == "OK"


# ---- max_drop과 재현성(노이즈)의 관계 ---------------------------------------------------
def test_one_point_flip_of_integer_judge_score_is_0_25_normalized():
    assert (4 - 1) / 4 - (3 - 1) / 4 == 0.25


@pytest.mark.parametrize("n_cases, flips, expected_mean_drop", [(30, 1, 0.008), (30, 6, 0.05), (30, 7, 0.058), (5, 1, 0.05)])
def test_how_many_one_point_flips_does_max_drop_0_05_allow(n_cases, flips, expected_mean_drop):
    """정수 Judge 점수가 1점 내려간 케이스 수 -> 평균 하락폭. 30건에서 max_drop 0.05는 '1점 하락 6건'까지가 한계."""
    assert round(flips * 0.25 / n_cases, 3) == expected_mean_drop
