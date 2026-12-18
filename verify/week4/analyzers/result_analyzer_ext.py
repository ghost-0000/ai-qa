"""함정 1 보강: 새 run의 '평가 오류(passed IS NULL)'를 verdict에 반영한다. 학습자료 compare_runs는 그대로 두고 감싼다."""
from analyzers.result_analyzer import compare_runs


def compare_runs_ext(con, base_run: str, new_run: str, max_drop: float, max_new_failures: int,
                     max_new_errors: int = 0) -> dict:
    r = compare_runs(con, base_run, new_run, max_drop, max_new_failures)
    q = "SELECT case_id, metric FROM results WHERE run_id=? AND passed IS NULL ORDER BY case_id, metric"
    r["new_errors"] = con.execute(q, (new_run,)).fetchall()
    r["base_errors"] = con.execute(q, (base_run,)).fetchall()
    if r["verdict"] == "OK" and len(r["new_errors"]) > max_new_errors:
        r["verdict"] = "INCOMPLETE"          # 비교가 불완전: OK로 두면 안 된다(REGRESSION이면 그대로 REGRESSION)
    return r
