"""Day 16 실습 3번: 학습자료 validate_tools는 호출 '총 횟수'만 세므로 같은 호출의 반복을 못 잡는다.
forbid_duplicates 옵션으로 '같은 이름 + 같은 인자'의 반복을 오류로 잡도록 확장한다(학습자료 코드는 수정하지 않고 감싼다)."""
import json
from collections import Counter

from analyzers.tool_validator import extract_tool_calls
from analyzers.tool_validator import validate_tools as _validate_tools_base


def find_duplicates(calls: list[dict]) -> list[tuple]:
    counter = Counter((c["name"], json.dumps(c["args"], sort_keys=True, ensure_ascii=False, default=str))
                      for c in calls)
    return [(name, args, n) for (name, args), n in counter.items() if n > 1]


def validate_tools(trace: dict, expected_tools: list[str], max_calls: int = 10,
                   forbid_duplicates: bool = False) -> list[str]:
    errs = _validate_tools_base(trace, expected_tools, max_calls)
    if forbid_duplicates:
        for name, args, n in find_duplicates(extract_tool_calls(trace)):
            errs.append(f"중복 호출: {name}({args}) {n}회")
    return errs
