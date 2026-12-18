"""학습자료 마크다운의 코드 블록을 가공 없이 파일로 옮긴다(복사만 하고 수정하지 않음).

사용: python verify/extract_code.py
각 블록의 첫 줄 주석(# path / // path)을 경로로 쓰고, 경로 주석이 없는 블록은 FIRST_LINE_MAP으로 지정한다.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "verify"

# (학습자료 파일 접두, 블록 첫 줄 주석 경로) -> 저장 위치(verify 기준)
PLAN = {
    "AIQA 1주": {
        "metrics_demo.py": "week1/metrics_demo.py",
        "validate_dataset.py": "week1/validate_dataset.py",
    },
    "AIQA 2주": {
        "tests/test_first.py": "week2/material/tests/test_first.py",
        "evaluators/llm_evaluator.py": "week2/evaluators/llm_evaluator.py",
        "evaluators/judge.py": "week2/evaluators/judge.py",
        "evaluators/rag_evaluator.py": "week2/evaluators/rag_evaluator.py",
        "tests/conftest.py": "week2/material/tests/conftest.py",
        "tests/test_llm.py": "week2/material/tests/test_llm.py",
        "def recall_at_k": "week2/evaluators/retrieval_metrics.py",
    },
    "AIQA 3주": {
        "analyzers/trace_collector.py": "week3/analyzers/trace_collector.py",
        "analyzers/path_validator.py": "week3/analyzers/path_validator.py",
        "analyzers/tool_validator.py": "week3/analyzers/tool_validator.py",
        "tests/test_tool_validator.py": "week3/tests/test_tool_validator.py",
        "analyzers/state_validator.py": "week3/analyzers/state_validator.py",
        "tests/test_agent_exceptions.py": "week3/tests/test_agent_exceptions.py",
    },
    "AIQA 4주": {
        "config/evaluation_config.yaml": "week4/config/evaluation_config.yaml",
        "evaluators/records.py": "week4/evaluators/records.py",
        "executor/test_executor.py": "week4/executor/test_executor.py",
        "main.py": "week4/main.py",
        "analyzers/result_store.py": "week4/analyzers/result_store.py",
        "analyzers/result_analyzer.py": "week4/analyzers/result_analyzer.py",
        "Jenkinsfile": "week4/Jenkinsfile",
        "compare.py": "week4/compare.py",
        "reports/report_generator.py": "week4/reports/report_generator.py",
    },
}
FENCE = re.compile(r"```(\w+)\n(.*?)```", re.S)

def key_of(code: str):
    first = code.splitlines()[0].strip()
    m = re.match(r"^(?:#|//)\s*(\S+)", first)
    if m:
        return m.group(1)
    return first

def main():
    for md in sorted(DATA.glob("*.md")):
        for prefix, plan in PLAN.items():
            if not md.name.startswith(prefix):
                continue
            found = set()
            for lang, code in FENCE.findall(md.read_text(encoding="utf-8")):
                k = key_of(code)
                if k.startswith("def recall_at_k"):
                    k = "def recall_at_k"
                if k in plan:
                    dest = OUT / plan[k]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(code, encoding="utf-8", newline="\n")
                    found.add(k)
                    print(f"{md.name[:8]} {k:35s} -> {plan[k]}")
            missing = set(plan) - found
            assert not missing, f"추출 실패: {missing}"

def extract_week1_dataset():
    """1주차 정답지의 30건 JSONL 블록(한 줄에 JSON 하나, 30줄)을 datasets/llm_dataset.jsonl로 옮긴다."""
    src = ROOT / "answers" / "AIQA 1주차 오늘의 실습 정답지.md"
    for lang, code in FENCE.findall(src.read_text(encoding="utf-8")):
        lines = [l for l in code.splitlines() if l.strip()]
        if lang == "json" and len(lines) == 30:
            dest = OUT / "week1/datasets/llm_dataset.jsonl"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            print(f"1주 정답지 30건 -> {dest.relative_to(OUT)}")
            return
    raise AssertionError("30건 JSONL 블록을 찾지 못함")

if __name__ == "__main__":
    main()
    extract_week1_dataset()
