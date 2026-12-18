# tests/test_llm.py
import json, pytest
from pathlib import Path
from deepeval.test_case import LLMTestCase
from evaluators.llm_evaluator import build_metrics, to_test_case
from executor.model_runner import run_model        # 대상 AI 호출 함수(직접 구현)

DATASET = Path("datasets/llm_dataset.jsonl")
ROWS = [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()]

@pytest.mark.parametrize("row", ROWS, ids=[r["id"] for r in ROWS])
def test_llm_quality(row, results_sink):
    actual = run_model(row["input"])
    case = to_test_case(row, actual)
    metrics = build_metrics({})                       # threshold는 설정 파일에서 주입 예정

    scores, failed = {}, []
    for name in row["metrics"]:
        if name == "faithfulness" and not case.retrieval_context:
            continue                       # 근거 문서가 없는 건은 Faithfulness 생략
        m = metrics[name]
        m.measure(case)
        scores[name] = m.score
        if m.score is None or m.score < row["threshold"]:
            failed.append(f"{name}={m.score}")

    results_sink.append({"id": row["id"], "category": row["category"],
                         "scores": scores, "threshold": row["threshold"],
                         "passed": not failed, "actual_output": actual})
    assert not failed, f"{row['id']} FAIL: {', '.join(failed)}"
