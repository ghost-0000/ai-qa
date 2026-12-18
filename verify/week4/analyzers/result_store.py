# analyzers/result_store.py
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  run_id TEXT PRIMARY KEY, model TEXT, prompt_version TEXT, judge_model TEXT,
  created_at TEXT, note TEXT
);
CREATE TABLE IF NOT EXISTS results (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL REFERENCES runs(run_id),
  case_id TEXT, eval_type TEXT, metric TEXT,
  score REAL, threshold REAL, passed INTEGER,   -- 1/0/NULL
  reason TEXT, created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_results_run ON results(run_id);
CREATE INDEX IF NOT EXISTS idx_results_case ON results(case_id, metric);
"""

def connect(path="results/aiqa.db") -> sqlite3.Connection:
    Path(path).parent.mkdir(exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con

def save_run(con, records, note=""):
    r0 = records[0]
    con.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?)",
                (r0.run_id, r0.model, r0.prompt_version, r0.judge_model, r0.created_at, note))
    con.executemany(
        "INSERT INTO results (run_id,case_id,eval_type,metric,score,threshold,passed,reason,created_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        [(r.run_id, r.case_id, r.eval_type, r.metric, r.score, r.threshold,
          None if r.passed is None else int(r.passed), r.reason, r.created_at) for r in records])
    con.commit()

def summary(con, run_id):
    """지표별 평균 점수와 PASS율(측정 불가 건은 제외)."""
    return con.execute(
        "SELECT metric, ROUND(AVG(score),3), ROUND(AVG(passed),3), COUNT(*) "
        "FROM results WHERE run_id=? AND passed IS NOT NULL GROUP BY metric ORDER BY metric",
        (run_id,)).fetchall()

def recent_runs(con, limit=10):
    return con.execute("SELECT run_id, model, prompt_version, created_at FROM runs "
                       "ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
