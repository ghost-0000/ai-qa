"""Day 11: 학습자료 test_llm.py / conftest.py(그대로)를 별도 pytest 프로세스로 돌려 배관을 검증한다.
가짜 모델(model_runner)·가짜 Metric(deepeval 스텁)만 쓴다. 결과 JSON은 각 테스트의 tmp 폴더에 생긴다."""
import json
from pathlib import Path

from conftest import WEEK, summary_counts

VERBATIM = WEEK / "material/tests/test_llm.py"
FIXED = WEEK / "fixed/tests/test_llm_fixed.py"
IDS = [json.loads(l)["id"] for l in (WEEK / "datasets/llm_dataset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def test_collect_30(pipeline):
    # 목표: 교재 test_llm.py가 데이터셋 30건을 테스트 30개로 수집(collect)하는지 확인한다.
    r = pipeline.run(VERBATIM, "--collect-only", "-p", "no:cacheprovider")
    print(r.stdout)
    assert "30 tests collected" in r.stdout, r.stdout


def test_normal_run_30_pass_and_30_rows(pipeline):
    # 목표: 정상 실행 시 30건이 모두 통과하고, 결과 JSON에 30행(전부 passed=True, ID 일치)이 기록되는지 확인한다.
    r = pipeline.run(VERBATIM, "-p", "no:cacheprovider")
    counts = summary_counts(r.stdout)
    rows = pipeline.results()
    print("요약:", counts, "/ JSON 행 수:", len(rows))
    assert counts == {"passed": 30}, r.stdout
    assert len(rows) == 30 and all(x["passed"] is True for x in rows)
    assert {x["id"] for x in rows} == set(IDS)


def test_changed_reference_makes_all_30_fail_and_json_records_it(pipeline):
    # 목표: 기준 답안을 일부러 틀리게 바꾸면 30건이 모두 실패하고, 실패도 JSON에 기록되며 메시지에 ID·지표·점수가 보이는지 확인한다.
    rows = [json.loads(l) for l in (WEEK / "datasets/llm_dataset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        r["expected_output"] = "ZZZ 전혀 다른 기준 답안 QQQ"      # 기준 답안을 일부러 틀리게 변경
    pipeline.prepare(rows)
    r = pipeline.run(VERBATIM, "-p", "no:cacheprovider")
    counts = summary_counts(r.stdout)
    out = pipeline.results()
    print("요약:", counts, "/ JSON 행 수:", len(out))
    assert counts == {"failed": 30}, r.stdout
    assert len(out) == 30 and all(x["passed"] is False for x in out)        # FAIL도 JSON에 기록됨
    assert "TC-N-001 FAIL: correctness=" in r.stdout                          # 메시지에 ID·지표·점수가 보임


def test_k_filter_selects_10_normal_cases(pipeline):
    # 목표: -k "TC-N" 필터로 정상(normal) 케이스 10건만 선택되고 나머지 20건은 제외되는지 확인한다.
    r = pipeline.run(VERBATIM, "--collect-only", "-p", "no:cacheprovider", "-k", "TC-N")
    print(r.stdout)
    assert "10/30 tests collected (20 deselected)" in r.stdout, r.stdout


def test_lf_reruns_only_previous_failures(pipeline):
    # 목표: 1차에서 2건이 실패한 뒤 --lf로 재실행하면 실패했던 2건만 다시 돌고 나머지 28건은 제외되는지 확인한다.
    r1 = pipeline.run(VERBATIM, mode="fail:TC-N-001,TC-B-003")               # 2건 실패(캐시 사용)
    c1 = summary_counts(r1.stdout)
    r2 = pipeline.run(VERBATIM, "--lf", mode="ok")
    c2 = summary_counts(r2.stdout)
    print("1차:", c1, "/ --lf 재실행:", c2)
    assert c1["failed"] == 2
    assert c2 == {"passed": 2, "deselected": 28}, r2.stdout


# ---- 결함: Judge/Metric 예외가 나면 그 케이스가 결과 JSON에서 사라진다 ------------------
def test_defect_original_loses_rows_when_metric_raises(pipeline):
    # 목표: [결함 재현] Metric에서 예외가 나면 교재 원본은 그 2건을 결과 JSON에서 통째로 누락(28행)하는지 확인한다.
    r = pipeline.run(VERBATIM, "-p", "no:cacheprovider", mode="fail:TC-N-001,TC-B-003")
    counts = summary_counts(r.stdout)
    rows = pipeline.results()
    print("요약:", counts, "/ JSON 행 수:", len(rows))
    assert counts == {"passed": 28, "failed": 2}, r.stdout
    assert len(rows) == 28                                                   # 30이 아니라 28행
    assert {"TC-N-001", "TC-B-003"}.isdisjoint({x["id"] for x in rows})      # 실패한 2건이 통째로 사라짐


def test_fix_keeps_30_rows_with_passed_none_and_errors(pipeline):
    # 목표: [수정본 검증] 같은 예외 상황에서도 30행을 유지하고, 오류 2건은 passed=None + errors로 기록하며 FAIL과 구분되는지 확인한다.
    r = pipeline.run(FIXED, "-p", "no:cacheprovider", mode="fail:TC-N-001,TC-B-003")
    counts = summary_counts(r.stdout)
    rows = pipeline.results()
    bad = {x["id"]: x for x in rows if x["passed"] is None}
    print("요약:", counts, "/ JSON 행 수:", len(rows), "/ 오류 행:", {k: v["errors"] for k, v in bad.items()})
    assert counts == {"passed": 28, "failed": 2}, r.stdout
    assert len(rows) == 30                                                   # 수정본: 30행 유지
    assert set(bad) == {"TC-N-001", "TC-B-003"}
    assert all(x["errors"] and "RuntimeError" in x["errors"][0] for x in bad.values())
    assert "EVAL ERROR" in r.stdout                                          # 메시지로 FAIL과 구분
    assert sum(x["passed"] is True for x in rows) == 28


def test_fix_normal_and_wrong_reference_unchanged(pipeline):
    # 목표: 수정본이 정상 상황(30건 통과, 30행)에서는 원본과 동작이 달라지지 않는지(회귀 없음) 확인한다.
    counts = summary_counts(pipeline.run(FIXED, "-p", "no:cacheprovider").stdout)
    n = len(pipeline.results())
    print("요약:", counts, "/ JSON 행 수:", n)
    assert counts == {"passed": 30}
    assert n == 30
