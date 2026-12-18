"""검증용 스텁 평가기. 실제 LLM/RAG/Agent 평가기를 대신해 evaluate_case(case, run) 계약만 지킨다.
케이스의 fake_scores({metric: score|None})를 점수로 쓰고 임계값은 run["thresholds"]에서 읽는다.
fake_raise가 있으면 예외를 던진다. case["input"]이 없으면 KeyError(= 잘못된 데이터 흉내)."""
from evaluators.records import ResultRecord


def make_evaluate_case(eval_type: str):
    def evaluate_case(case: dict, run: dict) -> list[ResultRecord]:
        _ = case["input"]
        if case.get("fake_raise"):
            raise RuntimeError(case["fake_raise"])
        out = []
        for metric, score in case["fake_scores"].items():
            th = run["thresholds"][metric]
            passed = None if score is None else score >= th
            reason = case.get("fake_reason", "" if passed else f"stub: {metric}={score} < {th}")
            out.append(ResultRecord(run_id=run["run_id"], case_id=case["id"], eval_type=eval_type, metric=metric,
                                    score=score, threshold=th, passed=passed, reason=reason,
                                    model=run["model"], prompt_version=run["prompt_version"],
                                    judge_model=run["judge_model"]))
        return out
    return evaluate_case
