# main.py
import argparse, json, sys, yaml           # PyYAML 필요
from pathlib import Path
from executor.test_executor import run_all
from analyzers.result_store import connect, save_run      # [추가] SQLite 저장

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/evaluation_config.yaml")
    ap.add_argument("--type", nargs="+", default=["llm", "rag", "agent"])
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    try:
        records = run_all(config, args.type, args.limit)
    except Exception as e:      # [추가] 데이터 파일 없음·JSON 문법 오류 등 = 평가 자체 실패(종료 코드 2)
        print(f"평가 실행 실패: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if not records:             # [추가] 케이스 0건을 성공(0)으로 보지 않는다
        print("평가할 케이스가 0건입니다", file=sys.stderr)
        return 2

    out = Path("results") / f"run_{records[0].run_id}.json" if records else None
    if out:
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps([r.to_dict() for r in records], ensure_ascii=False, indent=2),
                       encoding="utf-8")
        save_run(connect(), records)                                        # [추가] JSON과 동시에 DB 저장
        Path("results/last_run_id.txt").write_text(records[0].run_id)       # [추가] Jenkinsfile이 읽는 파일
    errors = [r for r in records if r.passed is None]
    failures = [r for r in records if r.passed is False]
    print(f"총 {len(records)}건 / FAIL {len(failures)} / 평가 오류 {len(errors)}")
    if errors:   return 2      # 평가 자체가 실패 (인프라·키·데이터 문제)
    if failures: return 1      # 품질 기준 미달
    return 0

if __name__ == "__main__":
    sys.exit(main())
