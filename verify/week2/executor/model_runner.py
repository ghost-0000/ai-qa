"""대상 AI 호출 함수의 가짜 구현(검증용). 실제 시스템 호출로 교체해야 하는 자리.

모드(환경변수 AIQA_FAKE_MODE):
  ok            : 1주차 기준 답안을 그대로 돌려주는 '완벽한 모델'
  fail:ID1,ID2  : 해당 케이스의 응답에 Judge 실패 표식을 넣어 Metric이 예외를 던지게 함
"""
import json
import os
from pathlib import Path

_DEFAULT = Path(__file__).resolve().parents[2] / "week2" / "datasets" / "llm_dataset.jsonl"


def _original_rows():
    path = Path(os.environ.get("AIQA_ORIGINAL_DATASET", _DEFAULT))
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def run_model(question: str) -> str:
    mode = os.environ.get("AIQA_FAKE_MODE", "ok")
    row = next(r for r in _original_rows() if r["input"] == question)
    answer = row["expected_output"]
    if mode.startswith("fail:") and row["id"] in mode[5:].split(","):
        return "__JUDGE_FAIL__ " + answer
    return answer
