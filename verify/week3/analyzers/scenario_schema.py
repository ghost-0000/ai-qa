"""Day 19~20: agent_dataset.jsonl 스키마 검증기. 학습자료에 없는 새 코드(필수 5필드 + 보조 필드 검사)."""
import json
import re
from collections import Counter

from analyzers.tool_validator import TOOL_SPECS

KNOWN_NODES = {"parse_srs", "retrieve", "generate_tc", "validate_tc", "save", "fail"}
CATEGORIES = {"normal", "tool", "flow_state", "exception", "hallucination"}
REQUIRED = ["id", "category", "input", "expected_path", "expected_tools", "expected_state_keys",
            "max_steps", "expected_final", "must_not"]          # 학습자료의 필수 5요소 + 식별용 필드


def validate_row(row: dict) -> list[str]:
    errs = []
    for k in REQUIRED:
        if k not in row:
            errs.append(f"필수 필드 누락: {k}")
    if errs:
        return errs
    if not re.fullmatch(r"AG-\d{3}", str(row["id"])):
        errs.append(f"id 형식 오류: {row['id']}")
    if row["category"] not in CATEGORIES:
        errs.append(f"알 수 없는 category: {row['category']}")
    if not isinstance(row["input"], str) or not row["input"].strip():
        errs.append("input이 비어 있음")
    path = row["expected_path"]
    if not isinstance(path, list) or not path or not set(path) <= KNOWN_NODES:
        errs.append(f"expected_path 오류: {path}")
    elif not isinstance(row["max_steps"], int) or row["max_steps"] < len(path):
        errs.append(f"max_steps({row['max_steps']})가 expected_path 길이({len(path)})보다 작음")
    for t in row["expected_tools"]:
        spec = TOOL_SPECS.get(t.get("name"))
        if spec is None:
            errs.append(f"expected_tools에 TOOL_SPECS에 없는 도구: {t.get('name')}")
        elif not set(t.get("required_args", [])) <= set(spec["required"]):
            errs.append(f"expected_tools의 required_args가 스펙과 다름: {t}")
    if not isinstance(row["expected_state_keys"], list):
        errs.append("expected_state_keys는 list여야 함")
    if not isinstance(row["expected_final"], dict) or "schema" not in row["expected_final"]:
        errs.append("expected_final에 schema가 없음")
    if not isinstance(row["must_not"], list):
        errs.append("must_not은 list여야 함")
    return errs


def load_and_validate(path: str) -> tuple[list[dict], dict]:
    rows, report = [], {}
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        rows.append(json.loads(line))
    ids = [r.get("id") for r in rows]
    report["row_errors"] = {r.get("id", f"line{i}"): e for i, r in enumerate(rows, 1) if (e := validate_row(r))}
    report["duplicate_ids"] = sorted(i for i, c in Counter(ids).items() if c > 1)
    report["by_category"] = dict(Counter(r.get("category") for r in rows))
    report["count"] = len(rows)
    return rows, report
