# evaluators/rag_evaluator.py
# pip install ragas langchain-openai
from ragas import EvaluationDataset, SingleTurnSample, evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import (LLMContextPrecisionWithReference, LLMContextRecall,
                           Faithfulness)
from langchain_openai import ChatOpenAI

def run_rag_eval(rows: list[dict]):
    """rows: question, answer, contexts(list[str]), reference(기준 답안)"""
    samples = [SingleTurnSample(
        user_input=r["question"],
        response=r["answer"],
        retrieved_contexts=r["contexts"],
        reference=r["reference"],
    ) for r in rows]
    llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o-mini", temperature=0))
    result = evaluate(
        dataset=EvaluationDataset(samples=samples),
        metrics=[LLMContextPrecisionWithReference(), LLMContextRecall(), Faithfulness()],
        llm=llm,
    )
    return result.to_pandas()      # 행별 점수 DataFrame
