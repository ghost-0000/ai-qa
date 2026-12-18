"""Day 28~29: compare.py(학습자료 그대로) 종료 코드, last_run_id 연결, Jenkinsfile 정적 확인.
Jenkins 실제 실행은 이 환경에서 못 하므로 Jenkinsfile은 '문자열 구조 확인'만 한다(미검증)."""
import re

from analyzers.result_store import connect
from conftest import W4, case


def run_eval(proj, cases, script="main_integrated.py"):
    proj.write_dataset("llm", cases)
    r = proj.main("--type", "llm", script=script)
    run_id = (proj.cwd / "results/last_run_id.txt").read_text()
    return r, run_id


GOOD = [case(f"L{i}", {"correctness": 0.9}) for i in range(1, 6)]


def test_compare_without_baseline_skips_with_exit_0(proj):
    _, rid = run_eval(proj, GOOD)
    r = proj.compare("--new", rid)
    assert r.returncode == 0 and "기준 run이 없어 비교를 건너뜁니다" in r.stdout


def test_set_baseline_exit_0_and_marks_note(proj):
    _, rid = run_eval(proj, GOOD)
    r = proj.compare("--new", rid, "--set-baseline")
    assert r.returncode == 0 and f"baseline = {rid}" in r.stdout
    con = connect(str(proj.cwd / "results/aiqa.db"))
    assert con.execute("SELECT note FROM runs WHERE run_id=?", (rid,)).fetchone()[0] == "baseline"


def test_same_score_comparison_exit_0(proj):
    _, base = run_eval(proj, GOOD)
    proj.compare("--new", base, "--set-baseline")
    _, new = run_eval(proj, GOOD)
    r = proj.compare("--new", new)
    assert r.returncode == 0 and "'verdict': 'OK'" in r.stdout


def test_regression_comparison_exit_3(proj):
    _, base = run_eval(proj, GOOD)
    proj.compare("--new", base, "--set-baseline")
    worse = [case("L1", {"correctness": 0.5})] + GOOD[1:]            # '프롬프트를 망가뜨린' 변경을 점수로 흉내
    r_eval, new = run_eval(proj, worse)
    assert r_eval.returncode == 1                                    # 평가 단계: 품질 미달(UNSTABLE 후보)
    r = proj.compare("--new", new)
    assert r.returncode == 3 and "'verdict': 'REGRESSION'" in r.stdout
    assert "('L1', 'correctness')" in r.stdout                       # new_failures에 케이스 ID가 나온다


def test_explicit_base_option(proj):
    _, base = run_eval(proj, GOOD)
    _, new = run_eval(proj, GOOD)
    assert proj.compare("--new", new, "--base", base).returncode == 0


def test_jenkins_step_cat_last_run_id_works_only_with_integrated_main(proj):
    """Jenkinsfile: python compare.py --new $(cat results/last_run_id.txt) — 원본 main.py는 이 파일을 만들지 않는다."""
    proj.write_dataset("llm", GOOD)
    proj.main("--type", "llm", script="main.py")
    assert not (proj.cwd / "results/last_run_id.txt").exists()
    proj.main("--type", "llm", script="main_integrated.py")
    assert (proj.cwd / "results/last_run_id.txt").exists()


def test_compare_ext_returns_2_when_new_run_has_evaluation_errors(proj):
    _, base = run_eval(proj, GOOD)
    proj.compare("--new", base, "--set-baseline")
    broken = GOOD[:4] + [case("L5", {"correctness": 0.9}, fake_raise="Judge 키 만료")]
    r_eval, new = run_eval(proj, broken)
    assert r_eval.returncode == 2
    assert proj.compare("--new", new).returncode == 0                          # 원본 compare.py: 오류를 못 보고 통과(함정 1)
    r = proj.compare("--new", new, script="compare_ext.py")
    assert r.returncode == 2 and "'verdict': 'INCOMPLETE'" in r.stdout


# ---- Jenkinsfile 정적 확인(실행 미검증) -----------------------------------------------
JF = (W4 / "Jenkinsfile").read_text(encoding="utf-8")


def test_jenkinsfile_stage_order_and_exit_code_mapping_text():
    stages = re.findall(r"stage\('([^']+)'\)", JF)
    assert stages == ["Setup", "Validator Tests", "Evaluate", "Regression Compare"]
    assert "returnStatus: true" in JF
    assert "if (rc == 1) { unstable(" in JF and "else if (rc != 0) { error(" in JF       # 1=UNSTABLE, 그 외=FAILURE
    assert "results/last_run_id.txt" in JF and "compare.py --new" in JF
    assert JF.count("{") == JF.count("}")
    assert "archiveArtifacts artifacts: 'results/**'" in JF and "junit testResults" in JF


def test_jenkinsfile_does_not_print_the_secret():
    assert "LLM_API_KEY = credentials(" in JF
    assert not re.search(r"echo[^\n]*LLM_API_KEY|println[^\n]*LLM_API_KEY", JF)


def test_jenkinsfile_references_tests_unit_dir_that_must_exist():
    """주의: Validator Tests 단계는 tests/unit 폴더를 가정한다. 없으면 pytest가 오류로 끝난다(환경에서 폴더 준비 필요)."""
    assert "pytest tests/unit" in JF


# ---- 기준(baseline) 관리 결함: 이전 기준이 해제되지 않아 '되돌리기'가 안 된다 ------------------
def test_defect_old_baseline_is_never_cleared_so_rollback_fails(proj):
    from compare import get_baseline
    _, a = run_eval(proj, GOOD)
    _, b = run_eval(proj, GOOD)
    con = connect(str(proj.cwd / "results/aiqa.db"))
    con.execute("UPDATE runs SET created_at='2026-12-29T09:00:00' WHERE run_id=?", (a,))     # a가 더 오래됨
    con.execute("UPDATE runs SET created_at='2026-12-29T10:00:00' WHERE run_id=?", (b,))
    con.commit()
    proj.compare("--new", b, "--set-baseline")
    proj.compare("--new", a, "--set-baseline")                          # 오래된 a로 되돌리려 함
    notes = dict(con.execute("SELECT run_id, note FROM runs"))
    assert notes[a] == notes[b] == "baseline"                          # 둘 다 baseline으로 남음
    assert get_baseline(con) == b                                      # 가장 최근 '생성' run이 선택됨(되돌리기 실패)


def test_fix_set_baseline_clears_previous_one(proj):
    from compare import get_baseline
    _, a = run_eval(proj, GOOD)
    _, b = run_eval(proj, GOOD)
    con = connect(str(proj.cwd / "results/aiqa.db"))
    con.execute("UPDATE runs SET created_at='2026-12-29T09:00:00' WHERE run_id=?", (a,))
    con.execute("UPDATE runs SET created_at='2026-12-29T10:00:00' WHERE run_id=?", (b,))
    con.commit()
    proj.compare("--new", b, "--set-baseline", script="compare_ext.py")
    proj.compare("--new", a, "--set-baseline", script="compare_ext.py")
    assert dict(con.execute("SELECT run_id, note FROM runs"))[b] == ""
    assert get_baseline(con) == a
