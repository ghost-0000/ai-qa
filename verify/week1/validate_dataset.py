# validate_dataset.py — 사용법: python validate_dataset.py datasets/llm_dataset.jsonl
import json, sys
from collections import Counter

REQUIRED = {"id": str, "category": str, "input": str, "expected_output": str,
            "must_include": list, "must_not_include": list,
            "metrics": list, "threshold": (int, float)}
CATEGORIES = {"normal", "boundary", "invalid"}

def validate(path):
    errors, ids, cats = [], set(), Counter()
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"{n}행: JSON 형식 오류 ({e})")
                continue
            for key, typ in REQUIRED.items():
                if key not in row:
                    errors.append(f"{n}행: 필수 필드 누락 '{key}'")
                elif not isinstance(row[key], typ):
                    errors.append(f"{n}행: '{key}' 타입 오류")
            if row.get("id") in ids:
                errors.append(f"{n}행: id 중복 {row['id']}")
            ids.add(row.get("id"))
            if row.get("category") not in CATEGORIES:
                errors.append(f"{n}행: category 값 오류")
            t = row.get("threshold")
            if isinstance(t, (int, float)) and not 0 <= t <= 1:
                errors.append(f"{n}행: threshold는 0~1")
            cats[row.get("category")] += 1
    return errors, cats

if __name__ == "__main__":
    errs, cats = validate(sys.argv[1])
    print("유형별 건수:", dict(cats), "/ 총", sum(cats.values()))
    print("\n".join(errs) if errs else "검증 통과")
    sys.exit(1 if errs else 0)
