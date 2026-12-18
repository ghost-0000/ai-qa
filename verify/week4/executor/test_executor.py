# executor/test_executor.py
import json, uuid
from pathlib import Path
from evaluators.records import ResultRecord
# 각 평가기 함수 시그니처: evaluate_case(case: dict, run: dict) -> list[ResultRecord]
from evaluators.llm_evaluator import evaluate_case as eval_llm
from evaluators.rag_evaluator import evaluate_case as eval_rag
from evaluators.agent_evaluator import evaluate_case as eval_agent

REGISTRY = {"llm": eval_llm, "rag": eval_rag, "agent": eval_agent}

def load_jsonl(path: str) -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(l) for l in lines if l.strip()]

def run_all(config: dict, types: list[str], limit: int | None = None) -> list[ResultRecord]:
    run = {**config["run"], "run_id": uuid.uuid4().hex[:12], "thresholds": config["thresholds"]}
    records: list[ResultRecord] = []
    for t in types:
        cases = load_jsonl(config["datasets"][t])[:limit]
        for case in cases:
            try:
                records += REGISTRY[t](case, run)
            except Exception as e:      # 한 건의 평가 실패가 전체를 멈추지 않게
                records.append(ResultRecord(
                    run_id=run["run_id"], case_id=case.get("id", "?"), eval_type=t,
                    metric="evaluation_error", score=None, threshold=0.0, passed=None,
                    reason=f"{type(e).__name__}: {e}", model=run["model"],
                    prompt_version=run["prompt_version"], judge_model=run["judge_model"]))
    return records
