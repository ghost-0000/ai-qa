# main.py
import argparse, json, sys, yaml           # PyYAML 필요
from pathlib import Path
from executor.test_executor import run_all

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/evaluation_config.yaml")
    ap.add_argument("--type", nargs="+", default=["llm", "rag", "agent"])
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    records = run_all(config, args.type, args.limit)

    out = Path("results") / f"run_{records[0].run_id}.json" if records else None
    if out:
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps([r.to_dict() for r in records], ensure_ascii=False, indent=2),
                       encoding="utf-8")
    errors = [r for r in records if r.passed is None]
    failures = [r for r in records if r.passed is False]
    print(f"총 {len(records)}건 / FAIL {len(failures)} / 평가 오류 {len(errors)}")
    if errors:   return 2      # 평가 자체가 실패 (인프라·키·데이터 문제)
    if failures: return 1      # 품질 기준 미달
    return 0

if __name__ == "__main__":
    sys.exit(main())
