# 수정본: Metric 예외가 나도 결과 JSON에서 케이스가 사라지지 않게 한다.
# 학습자료 test_llm.py와 달라진 곳은 try/except, errors 필드, passed=None, assert 순서뿐이다.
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
    metrics = build_metrics({})

    scores, failed, errors = {}, [], []
    for name in row["metrics"]:
        if name == "faithfulness" and not case.retrieval_context:
            continue
        m = metrics[name]
        try:
            m.measure(case)
        except Exception as e:                      # 평가 오류는 품질 FAIL과 구분해서 기록
            scores[name] = None
            errors.append(f"{name}: {type(e).__name__}: {e}")
            continue
        scores[name] = m.score
        if m.score is None:
            errors.append(f"{name}: score is None")
        elif m.score < row["threshold"]:
            failed.append(f"{name}={m.score}")

    results_sink.append({"id": row["id"], "category": row["category"],
                         "scores": scores, "threshold": row["threshold"],
                         "passed": None if errors else not failed,   # None = 측정 불가
                         "errors": errors, "actual_output": actual})
    assert not errors, f"{row['id']} EVAL ERROR: {'; '.join(errors)}"   # 오류를 FAIL보다 먼저 검사
    assert not failed, f"{row['id']} FAIL: {', '.join(failed)}"
