"""Day 10: LLM 없이 도는 검색 지표. 아래 검색 결과 10건은 '연습용 가상 데이터'다(실제 시스템 값이 아님)."""
import ast
from pathlib import Path

import pytest
from evaluators.diagnose import classify_failure
from evaluators.retrieval_metrics import precision_at_k, recall_at_k

# (case_id, 정답 문서 목록, 정답 문서가 검색 결과에서 놓인 순위(1부터)). 나머지 자리는 잡음 문서.
SPEC = [
    ("R-01", ["D-01"], [1]),
    ("R-02", ["D-02"], [2]),
    ("R-03", ["D-03"], [3]),
    ("R-04", ["D-04"], [2]),
    ("R-05", ["D-05"], [5]),
    ("R-06", ["D-06a", "D-06b"], [1, 2]),
    ("R-07", ["D-07a", "D-07b"], [1, 3]),
    ("R-08", ["D-08a", "D-08b"], [2, 3]),
    ("R-09", ["D-09"], []),                 # 정답 문서가 10위 안에 한 번도 안 나옴
    ("R-10", ["D-10a", "D-10b"], [4, 5]),
]


def build(spec, size=10):
    cases = {}
    for cid, rel, ranks in spec:
        ids = [f"N-{cid}-{i}" for i in range(1, size + 1)]
        for doc, rank in zip(rel, ranks):
            ids[rank - 1] = doc
        cases[cid] = (ids, set(rel))
    return cases


CASES = build(SPEC)


def mean_metric(fn, k):
    return round(sum(fn(ids, rel, k) for ids, rel in CASES.values()) / len(CASES), 3)


@pytest.mark.parametrize("k, recall, precision", [(1, 0.2, 0.3), (3, 0.7, 0.333), (5, 0.9, 0.26)])
def test_recall_precision_at_k(k, recall, precision):
    # 목표: 상위 k개(1, 3, 5)에서 10건 평균 Recall@k·Precision@k가 기대 값과 같은지 확인한다(k가 커질수록 recall 상승).
    got_recall = mean_metric(recall_at_k, k)
    got_precision = mean_metric(precision_at_k, k)
    print(f"k={k}: recall={got_recall} (기대 {recall}), precision={got_precision} (기대 {precision})")
    assert got_recall == recall
    assert got_precision == precision


def test_r09_never_recovered_by_larger_k():
    # 목표: 정답이 검색 결과에 아예 없는 R-09는 k를 10까지 늘려도 recall이 계속 0임을 확인한다(k 조정으로는 해결 불가).
    ids, rel = CASES["R-09"]
    got = [recall_at_k(ids, rel, k) for k in (1, 3, 5, 10)]
    print("R-09 recall (k=1,3,5,10):", got)
    assert got == [0.0, 0.0, 0.0, 0.0]


def test_precision_at_5_upper_bound_with_single_relevant_doc():
    # 목표: 정답 문서가 1개뿐이면 Precision@5의 최댓값이 1/5=0.2를 넘을 수 없음을 확인한다.
    for cid, rel, _ in SPEC:
        if len(rel) == 1:
            ids, relset = CASES[cid]
            p = precision_at_k(ids, relset, 5)
            print(f"{cid}: precision@5={p}")
            assert p <= 0.2


def test_edge_cases_of_the_given_functions():
    # 목표: 경계 상황(정답 없음, 검색 결과 없음, 결과가 k보다 적음)에서 함수가 에러 없이 약속된 값을 내는지 확인한다.
    a = recall_at_k(["a"], set(), 5)
    b = precision_at_k([], {"a"}, 5)
    c = precision_at_k(["a", "b"], {"a"}, 5)
    print("정답 없음 recall:", a, "/ 결과 없음 precision:", b, "/ 결과<k precision:", c)
    assert a == 1.0            # 정답이 없으면 1.0(주의: 비어 있는 정답 데이터는 항상 통과)
    assert b == 0.0            # 검색 결과가 비어도 0으로 나눗셈 오류 없음
    assert c == 0.5            # k보다 결과가 적으면 실제 개수로 나눔


def test_failure_split_between_retrieval_and_generation():
    # 목표: context_recall·faithfulness 값에 따라 실패 원인을 '검색 문제 / 생성 문제 / 정상 또는 기타'로 올바르게 나누는지 확인한다.
    r1 = classify_failure(context_recall=0.0, faithfulness=0.9)
    r2 = classify_failure(context_recall=1.0, faithfulness=0.4)
    r3 = classify_failure(context_recall=1.0, faithfulness=0.9)
    print("recall=0.0, faith=0.9 ->", r1)
    print("recall=1.0, faith=0.4 ->", r2)
    print("recall=1.0, faith=0.9 ->", r3)
    assert r1 == "검색 문제"
    assert r2 == "생성 문제"
    assert r3 == "정상 또는 기타"


def test_ragas_module_is_syntax_checked_only():
    """ragas·langchain_openai는 설치/호출하지 않는다 -> import 없이 구문만 확인(미검증 표시 근거)."""
    # 목표: ragas 모듈은 실행하지 않고 구문만 파싱해, run_rag_eval 함수가 정의되어 있는지만 확인한다.
    src = (Path(__file__).resolve().parents[1] / "evaluators/rag_evaluator.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    print("정의된 함수:", funcs)
    assert "run_rag_eval" in funcs
