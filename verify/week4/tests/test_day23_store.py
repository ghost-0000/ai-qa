"""Day 23: result_store.py (학습자료 코드 그대로) — 저장·조회·SQL."""
import json
import sqlite3

import pytest
from analyzers.result_store import connect, recent_runs, save_run, summary
from conftest import case
from evaluators.records import ResultRecord


def rec(run, case_id, metric, score, passed, **kw):
    kw.setdefault("created_at", "2026-12-23T10:00:00")
    return ResultRecord(run_id=run, case_id=case_id, eval_type="llm", metric=metric, score=score,
                        threshold=0.8, passed=passed, model="m1", prompt_version="p1", judge_model="j1", **kw)


RUN1 = [rec("run1", "TC-N-001", "correctness", 0.9, True),
        rec("run1", "TC-N-002", "correctness", 0.7, False, reason="핵심 요소 누락"),
        rec("run1", "TC-N-003", "correctness", 0.85, True),
        rec("run1", "TC-I-001", "faithfulness", 0.9, True),
        rec("run1", "TC-I-002", "evaluation_error", None, None, reason="TimeoutError: down")]
RUN2 = [rec("run2", "TC-N-001", "correctness", 0.95, True, created_at="2026-12-23T11:00:00"),
        rec("run2", "TC-N-002", "correctness", 0.9, True, created_at="2026-12-23T11:00:00")]


@pytest.fixture
def con(tmp_path):
    c = connect(str(tmp_path / "db" / "aiqa.db"))
    save_run(c, RUN1)
    save_run(c, RUN2)
    return c


def test_schema_and_two_runs_saved(con):
    assert {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")} >= {"runs", "results"}
    assert con.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 2
    assert con.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 7


def test_summary_excludes_unmeasurable_rows(con):
    # correctness: 점수 평균 0.9, 0.7, 0.85 -> 0.817, PASS율 2/3 -> 0.667, 3건. 평가 오류 행은 제외.
    assert summary(con, "run1") == [("correctness", 0.817, 0.667, 3), ("faithfulness", 0.9, 1.0, 1)]
    assert summary(con, "run2") == [("correctness", 0.925, 1.0, 2)]


def test_recent_runs_newest_first(con):
    assert recent_runs(con) == [("run2", "m1", "p1", "2026-12-23T11:00:00"),
                                ("run1", "m1", "p1", "2026-12-23T10:00:00")]
    assert recent_runs(con, limit=1)[0][0] == "run2"


def test_null_is_stored_as_null_not_zero(con):
    row = con.execute("SELECT score, passed FROM results WHERE metric='evaluation_error'").fetchone()
    assert row == (None, None)


def test_practice_sql_failed_cases(con):
    """실습 3-1: 실패한 케이스 목록"""
    rows = con.execute("SELECT case_id, score FROM results WHERE run_id=? AND passed=0", ("run1",)).fetchall()
    assert rows == [("TC-N-002", 0.7)]


def test_practice_sql_pass_rate_by_metric(con):
    """실습 3-2: 지표별 PASS율(측정 불가 제외)"""
    rows = con.execute("SELECT metric, ROUND(AVG(passed),2) FROM results "
                       "WHERE run_id=? AND passed IS NOT NULL GROUP BY metric", ("run1",)).fetchall()
    assert rows == [("correctness", 0.67), ("faithfulness", 1.0)]


def test_passed_equals_zero_does_not_match_null(con):
    """주의: 'passed=0'은 FAIL만, 평가 오류(NULL)는 따로 'IS NULL'로 조회해야 한다."""
    assert con.execute("SELECT COUNT(*) FROM results WHERE run_id='run1' AND passed=0").fetchone()[0] == 1
    assert con.execute("SELECT COUNT(*) FROM results WHERE run_id='run1' AND passed IS NULL").fetchone()[0] == 1


def test_special_characters_are_safe_with_placeholders(tmp_path):
    c = connect(str(tmp_path / "a.db"))
    nasty = "'); DROP TABLE results; -- <script>alert(1)</script> \"따옴표\""
    save_run(c, [rec("r'1", "TC-X'1", "correctness", 0.5, False, reason=nasty)])
    assert c.execute("SELECT reason FROM results WHERE run_id=?", ("r'1",)).fetchone()[0] == nasty
    assert c.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 1                  # 테이블이 살아 있음


def test_string_concatenation_is_the_bad_pattern(tmp_path):
    """반면교사: 문자열로 이어 붙이면 아이디의 따옴표 하나로 질의가 깨진다."""
    c = connect(str(tmp_path / "a.db"))
    save_run(c, [rec("r'1", "C", "m", 1.0, True)])
    with pytest.raises(sqlite3.OperationalError):
        c.execute("SELECT * FROM results WHERE run_id='" + "r'1" + "'")


def test_save_run_with_empty_records_raises_indexerror(tmp_path):
    """결함 후보: records가 비면 records[0] 접근에서 IndexError. 호출 전에 비어 있는지 확인해야 한다."""
    with pytest.raises(IndexError):
        save_run(connect(str(tmp_path / "a.db")), [])


def test_same_run_id_saved_twice_replaces_run_row_but_duplicates_results(tmp_path):
    """주의: runs는 INSERT OR REPLACE지만 results는 INSERT라서, 같은 run_id를 두 번 저장하면 결과 행이 중복된다."""
    c = connect(str(tmp_path / "a.db"))
    save_run(c, RUN1)
    save_run(c, RUN1)
    assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 1
    assert c.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 10


def test_defect_original_main_does_not_write_db_or_last_run_id(proj):
    """함정 2: 학습자료 main.py는 JSON만 저장한다. DB(results/aiqa.db)도 last_run_id.txt도 만들지 않는다."""
    proj.write_dataset("llm", [case("L1", {"correctness": 0.9})])
    assert proj.main("--type", "llm").returncode == 0
    assert len(proj.result_files()) == 1
    assert not (proj.cwd / "results/aiqa.db").exists()
    assert not (proj.cwd / "results/last_run_id.txt").exists()


def test_integrated_main_writes_json_db_and_last_run_id_together(proj):
    proj.write_dataset("llm", [case("L1", {"correctness": 0.9}), case("L2", {"correctness": 0.95})])
    for _ in range(2):                                              # 같은 데이터 2회 실행
        assert proj.main("--type", "llm", script="main_integrated.py").returncode == 0
    con = connect(str(proj.cwd / "results/aiqa.db"))
    assert con.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 2
    run_ids = [r[0] for r in con.execute("SELECT run_id FROM runs")]
    for rid in run_ids:
        assert summary(con, rid) == [("correctness", 0.925, 1.0, 2)]
    last = (proj.cwd / "results/last_run_id.txt").read_text()
    assert last in run_ids and f"run_{last}.json" in {p.name for p in proj.result_files()}
    assert len(proj.result_files()) == 2
