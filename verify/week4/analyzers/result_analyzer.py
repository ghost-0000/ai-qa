# analyzers/result_analyzer.py
def compare_runs(con, base_run: str, new_run: str, max_drop: float, max_new_failures: int) -> dict:
    q = ("SELECT case_id, metric, score, passed FROM results "
         "WHERE run_id=? AND passed IS NOT NULL")
    base = {(c, m): (s, p) for c, m, s, p in con.execute(q, (base_run,))}
    new  = {(c, m): (s, p) for c, m, s, p in con.execute(q, (new_run,))}
    common = base.keys() & new.keys()                       # 두 run에 모두 있는 항목만 비교

    by_metric: dict[str, list[float]] = {}
    new_failures = []
    for key in sorted(common):
        (bs, bp), (ns, np_) = base[key], new[key]
        if bs is not None and ns is not None:
            by_metric.setdefault(key[1], []).append(ns - bs)
        if bp == 1 and np_ == 0:
            new_failures.append(key)                      # PASS → FAIL

    deltas = {m: sum(v) / len(v) for m, v in by_metric.items()}
    regressed = {m: d for m, d in deltas.items() if d < -max_drop}
    verdict = "REGRESSION" if regressed or len(new_failures) > max_new_failures else "OK"
    return {"verdict": verdict, "metric_delta": deltas, "regressed_metrics": regressed,
            "new_failures": new_failures, "compared": len(common),
            "only_in_base": len(base.keys() - new.keys()),
            "only_in_new": len(new.keys() - base.keys())}
