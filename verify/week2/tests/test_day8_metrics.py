"""Day 8: build_metrics / to_test_case 배관(학습자료 코드 그대로, deepeval만 스텁)."""
import json
from pathlib import Path

from evaluators.llm_evaluator import build_metrics, to_test_case

ALLROWS = [json.loads(l) for l in (Path(__file__).resolve().parents[1] / "datasets/llm_dataset.jsonl")
        .read_text(encoding="utf-8").splitlines() if l.strip()]

ROWS = [r for r in ALLROWS if r["id"] in {"TC-N-001","TC-N-002","TC-B-001","TC-B-007","TC-I-001"}]

def test_build_metrics_keys_and_thresholds():
    # 목표: build_metrics가 5개 지표 키를 모두 만들고, 지정한 임계값은 우선 적용하며 나머지는 기본값을 쓰는지 확인한다.
    ms = build_metrics({"correctness": 0.6})
    print("키:", sorted(ms))
    print("임계값:", {k: v.threshold for k, v in ms.items()})
    assert set(ms) == {"correctness", "completeness", "relevance", "relevancy", "faithfulness"}
    assert ms["correctness"].threshold == 0.6            # 지정값 우선
    assert ms["completeness"].threshold == 0.7           # 기본값
    assert ms["faithfulness"].threshold == 0.8
    assert ms["relevance"] is ms["relevancy"]            # 별칭은 같은 객체


def test_every_dataset_metric_name_exists_in_build_metrics():
    # 목표: 데이터셋이 쓰는 모든 지표 이름이 build_metrics에 존재해 KeyError가 나지 않는지 확인한다.
    ms = build_metrics({})
    used = {m for r in ROWS for m in r["metrics"]}
    print("데이터셋 지표:", sorted(used))
    print("없는 지표:", used - set(ms))
    assert used <= set(ms), used - set(ms)               # 이름 불일치(KeyError) 방지


def test_dataset_has_no_context_so_faithfulness_is_always_skipped():
    """1주차 데이터 30건은 context가 전부 null이다 -> Faithfulness는 11건 모두 생략된다."""
    # 목표: 선택한 행은 context가 비어 있고, faithfulness를 쓰는 행이 1건뿐임을 확인한다(context 없으면 생략되는 전제).
    print("context 값:", [r["context"] for r in ROWS])
    print("faithfulness 사용 행 수:", sum("faithfulness" in r["metrics"] for r in ROWS))
    assert all(not r["context"] for r in ROWS)
    assert sum("faithfulness" in r["metrics"] for r in ROWS) == 1


def test_to_test_case_context_handling():
    # 목표: to_test_case가 context가 null이면 retrieval_context=None, 값이 있으면 [값] 리스트로 바꾸는지 확인한다.
    row = ROWS[0]
    ctx_none = to_test_case(row, "x").retrieval_context
    row2 = {**row, "context": "근거 문서"}
    ctx_set = to_test_case(row2, "x").retrieval_context
    print("context=null  ->", ctx_none)
    print("context='근거 문서' ->", ctx_set)
    assert ctx_none is None          # context null -> None
    assert ctx_set == ["근거 문서"]


def test_five_mixed_rows_scored():
    """유형 혼합 5건(normal 2, boundary 2, invalid 1)에 적용: 점수·reason이 채워지는 배관 확인."""
    # 목표: 유형이 섞인 5건에 지표를 적용해 모든 점수가 1.0이고 reason이 채워지는지 확인한다(기대=실제 답변일 때 만점).
    picks = ROWS
    print("카테고리:", [r["category"] for r in picks])
    assert [r["category"] for r in picks] == ["normal", "normal", "boundary", "boundary", "invalid"]
    ms = build_metrics({})
    for r in picks:
        case = to_test_case(r, r["expected_output"])
        for name in r["metrics"]:
            if name == "faithfulness" and not case.retrieval_context:
                continue
            ms[name].measure(case)
            print(f"{r['id']} {name}: score={ms[name].score}, reason={ms[name].reason}")
            assert ms[name].score == 1.0 and ms[name].reason


def test_key_name_mismatch_relevance_vs_relevancy_silently_uses_default():
    """결함 후보: 4주차 설정 파일 키는 'relevance'인데 build_metrics는 'relevancy' 키만 읽는다 -> 값이 조용히 무시된다."""
    # 목표: 설정 키 'relevance'가 조용히 무시되고 'relevancy'만 반영되는 결함(키 이름 불일치)을 재현한다.
    both = build_metrics({"relevance": 0.95, "relevancy": 0.6})["relevance"].threshold
    only_relevance = build_metrics({"relevance": 0.95})["relevance"].threshold
    print("둘 다 지정 ->", both, "/ relevance만 지정 ->", only_relevance)
    assert both == 0.6                      # relevancy 값만 반영
    assert only_relevance == 0.7            # relevance만 주면 기본값 0.7(무시됨)
