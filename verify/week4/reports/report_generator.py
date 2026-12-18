# reports/report_generator.py
import html
from pathlib import Path
from analyzers.result_store import summary

STATUS = {1: ("PASS", "#1a7f37"), 0: ("FAIL", "#cf222e"), None: ("ERROR", "#9a6700")}

def generate(con, run_id: str, out: str = "results/report.html", compare: dict | None = None) -> str:
    rows = con.execute(
        "SELECT case_id, eval_type, metric, score, threshold, passed, reason FROM results "
        "WHERE run_id=? ORDER BY CASE WHEN passed IS NULL THEN 0 WHEN passed=0 THEN 1 ELSE 2 END, case_id",
        (run_id,)).fetchall()
    e = lambda v: html.escape(str(v if v is not None else ""))      # 모든 값 이스케이프

    sum_rows = "".join(
        f"<tr><td>{e(m)}</td><td>{e(avg)}</td><td>{e(rate)}</td><td>{e(n)}</td></tr>"
        for m, avg, rate, n in summary(con, run_id))
    detail = "".join(
        f"<tr><td>{e(c)}</td><td>{e(t)}</td><td>{e(m)}</td><td>{e(s)}</td><td>{e(th)}</td>"
        f"<td style='color:{STATUS[p][1]};font-weight:600'>{STATUS[p][0]}</td><td>{e(r)}</td></tr>"
        for c, t, m, s, th, p, r in rows)
    cmp_html = ""
    if compare:
        cmp_html = (f"<h2>기준 대비 판정: {e(compare['verdict'])}</h2>"
                    f"<p>신규 실패 {len(compare['new_failures'])}건, "
                    f"하락 지표 {e(', '.join(compare['regressed_metrics']) or '없음')}</p>")
    page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>AIQA Report {e(run_id)}</title>
<style>body{{font-family:sans-serif;margin:2rem}}table{{border-collapse:collapse;margin:1rem 0}}
th,td{{border:1px solid #ccc;padding:4px 8px;text-align:left}}th{{background:#f6f8fa}}</style>
<h1>AIQA 평가 리포트 <small>run {e(run_id)}</small></h1>{cmp_html}
<h2>지표 요약</h2><table><tr><th>Metric</th><th>평균 점수</th><th>PASS율</th><th>건수</th></tr>{sum_rows}</table>
<h2>케이스별 결과 (실패·오류 우선)</h2>
<table><tr><th>Case</th><th>Type</th><th>Metric</th><th>Score</th><th>Threshold</th><th>판정</th><th>사유</th></tr>{detail}</table></html>"""
    Path(out).parent.mkdir(exist_ok=True)
    Path(out).write_text(page, encoding="utf-8")
    return out
