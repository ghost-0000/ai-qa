# compare.py
import argparse, sys, yaml
from pathlib import Path
from analyzers.result_store import connect
from analyzers.result_analyzer_ext import compare_runs_ext as compare_runs      # [변경]

def get_baseline(con):
    row = con.execute("SELECT run_id FROM runs WHERE note='baseline' "
                      "ORDER BY created_at DESC LIMIT 1").fetchone()
    return row[0] if row else None

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--base")
    ap.add_argument("--config", default="config/evaluation_config.yaml")
    ap.add_argument("--set-baseline", action="store_true", help="--new run을 기준으로 지정")
    a = ap.parse_args()
    con = connect()
    if a.set_baseline:
        con.execute("UPDATE runs SET note='' WHERE note='baseline'")                    # [추가] 이전 기준 해제
        con.execute("UPDATE runs SET note='baseline' WHERE run_id=?", (a.new,)); con.commit()
        print(f"baseline = {a.new}"); return 0
    base = a.base or get_baseline(con)
    if not base:
        print("기준 run이 없어 비교를 건너뜁니다(처음 실행)"); return 0
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))["regression"]
    r = compare_runs(con, base, a.new, cfg["max_drop"], cfg["max_new_failures"])
    print(r)
    return {"REGRESSION": 3, "INCOMPLETE": 2}.get(r["verdict"], 0)      # [변경] 평가 오류는 2

if __name__ == "__main__":
    sys.exit(main())
