"""Day 8 실제 모델 버전: Gemini 심판으로 5건을 지표별로 채점해 점수/이유를 눈으로 확인한다."""
import json
import os
from pathlib import Path

import pytest
from deepeval.models import GeminiModel
from deepeval.models import OllamaModel
from evaluators.llm_evaluator import build_metrics, to_test_case
from executor.model_runner import run_model 

DATASET = Path(__file__).resolve().parents[1] / "datasets/llm_dataset.jsonl"
ALLROWS = [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()]
# ROWS = [r for r in ALLROWS if r["id"] in {"TC-N-001", "TC-N-002", "TC-B-001", "TC-B-002", "TC-I-001"}]
ROWS = [r for r in ALLROWS if r["id"] in {"TC-N-001", "TC-I-001"}]

judge_g = GeminiModel(
    model="gemini-3.5-flash-lite",
    api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0,
)

judge_O = OllamaModel(
    model="qwen3:8b",
    base_url="http://localhost:11434",
    temperature=0,
)

judge = judge_O

metrics = build_metrics({}, model=judge)
for r in ROWS:
    case = to_test_case(r, run_model(r["input"]))
    for name in r["metrics"]:
        if name == "faithfulness" and not case.retrieval_context:
            continue                        # context가 없으면 생략
        m = metrics[name]
        m.measure(case)
        print(r["id"], name, m.score, m.reason)



# @pytest.mark.parametrize("row", ROWS, ids=lambda r: r["id"])
# def test_relevancy_real_model(row):
#     # 목표: 기대 답안을 실제 답변으로 넣었을 때 Gemini가 관련성 점수를 내고 reason을 채우는지 확인한다.
#     #       (스텁처럼 1.0 고정을 단정하지 않고, 범위와 reason 존재만 단정한다.)
#     metric = build_metrics({}, model=judge)["relevancy"]
#     case = to_test_case(row, row["expected_output"])
#     metric.measure(case)
#     print(f"{row['id']} relevancy: score={metric.score}, success={metric.is_successful()}")
#     print("reason:", metric.reason)
#     assert 0.0 <= metric.score <= 1.0
#     assert metric.reason


# @pytest.mark.parametrize("row", ROWS, ids=lambda r: r["id"])
# def test_correctness_real_model(row):
#     # 목표: 기대 답안과 동일한 답변이면 GEval(정확성) 점수가 임계값을 넘는지 확인한다.
#     metric = build_metrics({}, model=judge)["correctness"]
#     case = to_test_case(row, row["expected_output"])
#     metric.measure(case)
#     print(f"{row['id']} correctness: score={metric.score}, threshold={metric.threshold}")
#     print("reason:", metric.reason)
#     assert 0.0 <= metric.score <= 1.0