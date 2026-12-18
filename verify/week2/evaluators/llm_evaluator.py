# evaluators/llm_evaluator.py
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

def build_metrics(threshold_map: dict, model=None):
    # model =None이면 각 Metric의 기본 심판(DeepEval 기본값)을 쓰고, 
    # GminiModel 같은 객체를 넘기면 모든 지표가 그 모델로 채점한다. 
    extra = {"model":model} if model is not None else {}

    correctness = GEval(
        name="Correctness",
        criteria="actual_output이 expected_output과 사실적으로 일치하는지 평가한다. "
                 "핵심 요소가 빠지거나 사실과 다른 내용이 있으면 감점한다.",
        evaluation_params=[LLMTestCaseParams.INPUT,
                           LLMTestCaseParams.ACTUAL_OUTPUT,
                           LLMTestCaseParams.EXPECTED_OUTPUT],
        threshold=threshold_map.get("correctness", 0.7),
        **extra, 
    )
    relevancy = AnswerRelevancyMetric(threshold=threshold_map.get("relevancy", 0.7),
                                      include_reason=True, **extra)
    faithfulness = FaithfulnessMetric(threshold=threshold_map.get("faithfulness", 0.8),
                                      include_reason=True, **extra)
    completeness = GEval(
        name="Completeness",
        criteria="expected_output의 핵심 요소가 actual_output에 빠짐없이 포함되었는지 평가한다.",
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT,
                           LLMTestCaseParams.EXPECTED_OUTPUT],
        threshold=threshold_map.get("completeness", 0.7),
        **extra,
    )
    # 1주 차 데이터셋의 metrics 이름(relevance)과 일치시키기 위해 별칭을 함께 등록
    return {"correctness": correctness, "completeness": completeness,
            "relevance": relevancy, "relevancy": relevancy,
            "faithfulness": faithfulness}

def to_test_case(row: dict, actual_output: str) -> LLMTestCase:
    ctx = [row["context"]] if row.get("context") else None
    return LLMTestCase(
        input=row["input"],
        actual_output=actual_output,
        expected_output=row["expected_output"],
        retrieval_context=ctx,          # Faithfulness에 필요(없으면 해당 Metric 생략)
    )
