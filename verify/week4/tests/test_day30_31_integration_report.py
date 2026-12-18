"""Day 30(통합 검증 시나리오 7개) · Day 31(HTML 리포트). 가짜 모델·가짜 Judge(스텁 평가기)만 쓴다."""
import json
import re

import pytest
from analyzers.result_analyzer import compare_runs
from analyzers.result_store import connect, summary
from conftest import case
from reports.report_generator import generate

XSS_IDS = ["<script>alert(1)</script>", '"><img onerror=1>']


def eval_run(proj, cases, **kw):
    proj.write_dataset("llm", cases)
    r = proj.main("--type", "llm", script="main_integrated.py")
    return r, (proj.cwd / "results/last_run_id.txt").read_text()


def db(proj):
    return connect(str(proj.cwd / "results/aiqa.db"))


# ① 정상 실행 ---------------------------------------------------------------------------
def test_s1_normal_exit_0_and_all_rows_in_db(proj):
    r, rid = eval_run(proj, [case("L1", {"correctness": 0.9, "relevance": 0.9}), case("L2", {"correctness": 0.95})])
    assert r.returncode == 0
    assert db(proj).execute("SELECT COUNT(*) FROM results WHERE run_id=?", (rid,)).fetchone()[0] == 3
    assert len(proj.last_run_json()) == 3


# ② 품질 미달 -----------------------------------------------------------------------------
def test_s2_below_threshold_exit_1_only_that_case_fails(proj):
    r, rid = eval_run(proj, [case("L1", {"correctness": 0.9}), case("L2", {"correctness": 0.7}),
                             case("L3", {"correctness": 0.9})])
    assert r.returncode == 1
    fails = db(proj).execute("SELECT case_id FROM results WHERE run_id=? AND passed=0", (rid,)).fetchall()
    assert fails == [("L2",)]


# ③ 평가 오류 -----------------------------------------------------------------------------
def test_s3_evaluator_exception_exit_2_rest_continues(proj):
    r, rid = eval_run(proj, [case("L1", {"correctness": 0.9}), case("L2", {"correctness": 0.9}, fake_raise="boom"),
                             case("L3", {"correctness": 0.9})])
    assert r.returncode == 2
    con = db(proj)
    assert con.execute("SELECT COUNT(*) FROM results WHERE run_id=? AND passed=1", (rid,)).fetchone()[0] == 2
    assert con.execute("SELECT case_id FROM results WHERE run_id=? AND passed IS NULL", (rid,)).fetchall() == [("L2",)]


# ④ 회귀 · ⑤ 동일 조건 · ⑥ 사례 누락 -----------------------------------------------------------
def test_s4_s5_s6_comparison_scenarios(proj):
    _, base = eval_run(proj, [case(f"L{i}", {"correctness": 0.9}) for i in range(1, 6)])
    _, same = eval_run(proj, [case(f"L{i}", {"correctness": 0.9}) for i in range(1, 6)])
    _, worse = eval_run(proj, [case("L1", {"correctness": 0.5})] + [case(f"L{i}", {"correctness": 0.9}) for i in range(2, 6)])
    _, shifted = eval_run(proj, [case(f"L{i}", {"correctness": 0.9}) for i in range(2, 7)])        # L1 빠지고 L6 추가
    con = db(proj)
    assert compare_runs(con, base, base, 0.05, 0)["verdict"] == "OK"                                 # ⑤ 자기 자신
    assert compare_runs(con, base, same, 0.05, 0)["verdict"] == "OK"                                 # ⑤ 같은 점수 다른 run
    r4 = compare_runs(con, base, worse, 0.05, 0)
    assert r4["verdict"] == "REGRESSION" and r4["new_failures"] == [("L1", "correctness")]           # ④
    r6 = compare_runs(con, base, shifted, 0.05, 0)
    assert (r6["only_in_base"], r6["only_in_new"], r6["compared"]) == (1, 1, 4)                      # ⑥


# ⑦ 특수 문자 ------------------------------------------------------------------------------
NASTY = "<script>alert(1)</script> \"따옴표\" 'single' & <b>굵게</b>"


def test_s7_special_characters_survive_json_db_and_html(proj):
    cases = [case(XSS_IDS[0], {"correctness": 0.5}, fake_reason=NASTY),
             case(XSS_IDS[1], {"correctness": 0.9, "relevance": 0.4}, fake_reason=NASTY)]
    r, rid = eval_run(proj, cases)
    assert r.returncode == 1
    # JSON: 그대로 왕복
    assert {x["case_id"] for x in proj.last_run_json()} == set(XSS_IDS)
    assert all(x["reason"] == NASTY for x in proj.last_run_json())
    # DB: 그대로 저장
    con = db(proj)
    assert con.execute("SELECT DISTINCT reason FROM results WHERE run_id=?", (rid,)).fetchall() == [(NASTY,)]
    # HTML: 이스케이프
    out = generate(con, rid, out=str(proj.cwd / "results/report.html"))
    html_text = open(out, encoding="utf-8").read()
    assert "<script>" not in html_text and "<img" not in html_text and "<b>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text
    assert "&quot;&gt;&lt;img onerror=1&gt;" in html_text
    assert "&quot;따옴표&quot;" in html_text and "&#x27;single&#x27;" in html_text and "&amp;" in html_text


# ---- Day 31: HTML 리포트 ----------------------------------------------------------------
def test_report_structure_and_row_order(proj):
    cases = [case("L1", {"correctness": 0.9}), case("L2", {"correctness": 0.5}),
             case("L3", {"correctness": None}), case("L4", {"correctness": 0.95})]
    _, rid = eval_run(proj, cases)
    html_text = open(generate(db(proj), rid, out=str(proj.cwd / "r.html")), encoding="utf-8").read()
    assert f"<title>AIQA Report {rid}</title>" in html_text and "지표 요약" in html_text
    # 측정 불가(ERROR) -> FAIL -> PASS 순서
    pos = {k: html_text.index(f"<td>{k}</td>") for k in ["L3", "L2", "L1", "L4"]}
    assert pos["L3"] < pos["L2"] < pos["L1"] < pos["L4"]
    assert html_text.count(">ERROR<") == 1 and html_text.count(">FAIL<") == 1 and html_text.count(">PASS<") == 2
    # 지표 요약 행: 측정 가능한 3건만(평균 0.783 = (0.9+0.5+0.95)/3, PASS율 0.667)
    assert "<tr><td>correctness</td><td>0.783</td><td>0.667</td><td>3</td></tr>" in html_text


def test_report_compare_section_is_escaped(proj):
    _, rid = eval_run(proj, [case("L1", {"correctness": 0.9})])
    cmp = {"verdict": "REGRESSION<x>", "new_failures": [("L1", "m")], "regressed_metrics": {"<b>m</b>": -0.1}}
    html_text = open(generate(db(proj), rid, out=str(proj.cwd / "r.html"), compare=cmp), encoding="utf-8").read()
    assert "기준 대비 판정: REGRESSION&lt;x&gt;" in html_text
    assert "신규 실패 1건" in html_text and "&lt;b&gt;m&lt;/b&gt;" in html_text and "<b>m</b>" not in html_text


def test_report_for_empty_run_id_still_renders(proj):
    eval_run(proj, [case("L1", {"correctness": 0.9})])
    html_text = open(generate(db(proj), "없는-run", out=str(proj.cwd / "r.html")), encoding="utf-8").read()
    assert "<table>" in html_text and "AIQA Report 없는-run" in html_text


def test_final_checklist_artifacts_exist_after_a_full_run(proj):
    """최종 완료 체크리스트 중 '평가 결과 JSON 저장 · HTML 리포트 생성'을 한 번에 확인."""
    _, rid = eval_run(proj, [case("L1", {"correctness": 0.9})])
    generate(db(proj), rid, out=str(proj.cwd / "results/report.html"))
    assert (proj.cwd / f"results/run_{rid}.json").exists() and (proj.cwd / "results/report.html").exists()
