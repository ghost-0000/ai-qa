"""Day 8 실제 모델 버전: Gemini 심판으로 5건을 지표별로 채점해 점수/이유를 눈으로 확인한다."""
import json
import os
from pathlib import Path

import pytest
from deepeval.models import GeminiModel
from deepeval.models import OllamaModel
from evaluators.judge import judge, save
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

judge_model = judge_O   # DeepEval 지표용(아래 주석 처리된 테스트에서 사용)


def test_judge_and_save():
    # 목표: judge.py의 Gemini 심판으로 각 행을 채점하고, 결과를 JSON 파일로 저장한다.
    results = []
    for r in ROWS:
        res = judge(r["input"], r["expected_output"], run_model(r["input"]),
                    criteria="핵심 요소 포함 여부와 사실 일치")
        results.append({"id": r["id"], **res})
    out = Path(__file__).resolve().parents[1] / "results/judge_results.json"
    save(results, str(out))

    saved = json.loads(out.read_text(encoding="utf-8"))
    assert len(saved) == len(ROWS)
    for item in saved:
        print(item["id"], item["score"], item["reason"])
        assert item["score"] is None or 1 <= item["score"] <= 5
