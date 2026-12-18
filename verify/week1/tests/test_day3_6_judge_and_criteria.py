"""Day 3(Judge 비교표 계산·프롬프트 구조) · Day 6(평가 기준서) — 정답지의 가상 예시 값과 문서 구조를 검산한다.
Judge를 실제로 호출하지 않는다(미검증). 여기서는 표의 계산식과 문서 구조만 확인한다."""
import re
import statistics

import pytest

from conftest import ANSWER_KEY, MATERIAL


def fences(path, lang):
    return [c for l, c in re.findall(r"```(\w+)\n(.*?)```", path.read_text(encoding="utf-8"), re.S) if l == lang]


# ---- Day 3: 사람 vs Judge 비교표(가상의 예시 값) ----------------------------------------------
HUMAN = [5, 4, 3, 4, 2]
JUDGE = [5, 4, 3, 5, 4]


def compare(human, judge, tol=0):
    diffs = [abs(h - j) for h, j in zip(human, judge)]
    return {"diffs": diffs, "flagged": [i + 1 for i, d in enumerate(diffs) if d >= 1],
            "exact": sum(d <= tol for d in diffs) / len(diffs)}


def test_comparison_table_matches_answer_key():
    r = compare(HUMAN, JUDGE)
    assert r["diffs"] == [0, 0, 0, 1, 2] and r["flagged"] == [4, 5]
    assert r["exact"] == pytest.approx(0.6)                              # 3건 / 5건 = 60%


def test_agreement_misses_first_target_80_percent():
    assert compare(HUMAN, JUDGE)["exact"] < 0.8


def test_one_point_tolerance_agreement_is_80_percent():
    """주의: '차이 1점 이내'로 일치를 정의하면 같은 데이터가 80%로 보인다. 일치의 정의를 먼저 정해야 한다."""
    assert compare(HUMAN, JUDGE, tol=1)["exact"] == pytest.approx(0.8)


def test_five_samples_are_a_tiny_sample():
    """5건에서 1건이 바뀌면 일치율이 20%p 움직인다(정답지: 표본이 작아 크게 흔들림)."""
    assert 1 / len(HUMAN) == pytest.approx(0.2)


# ---- Day 3: Judge 3회 반복(가상의 예시 값) -----------------------------------------------------
RUNS = {"A": [5, 5, 5], "B": [4, 3, 4], "C": [3, 2, 4]}


def test_repeat_table_mean_and_range():
    mean = {k: round(statistics.mean(v), 1) for k, v in RUNS.items()}
    rng = {k: max(v) - min(v) for k, v in RUNS.items()}
    assert mean == {"A": 5.0, "B": 3.7, "C": 3.0}
    assert rng == {"A": 0, "B": 1, "C": 2}


def test_only_response_c_needs_attention():
    assert [k for k, v in RUNS.items() if max(v) - min(v) >= 2] == ["C"]


def test_criteria_consistency_threshold_in_score_units():
    """기준서의 Consistency 임계값 '범위 1 이하'(1~5점 단위)를 만족하는 응답은 A, B."""
    assert [k for k, v in RUNS.items() if max(v) - min(v) <= 1] == ["A", "B"]


def test_threshold_0_8_means_4_points_out_of_5():
    assert [s for s in range(1, 6) if s / 5 >= 0.8] == [4, 5]


# ---- Day 3: 프롬프트 템플릿 구조(체크포인트) ----------------------------------------------------
def test_material_faithfulness_template_has_the_required_parts():
    t = fences(MATERIAL, "text")[0]
    for part in ("[근거]", "[질문]", "[답변]", "5점:", "3점:", "1점:", "처리 순서", "반드시 아래 JSON만 출력"):
        assert part in t
    assert t.index('"reason"') < t.index('"score"')                      # 사유(reason)가 점수(score)보다 먼저
    assert "{context}" in t and "{question}" in t and "{answer}" in t


def test_answer_key_has_three_variants_with_5_3_1_scale_and_reason_first():
    t = fences(ANSWER_KEY, "text")[0]
    parts = re.split(r"(?m)^# (?=Correctness|Relevance|Completeness)", t)[1:]
    assert len(parts) == 3
    for p in parts:
        assert all(f"- {n}점:" in p for n in (5, 3, 1)) and "처리 순서" in p
        assert p.index('"reason"') < p.index('"score"') and "1-5 정수" in p


def test_template_is_formattable_for_a_judge_call():
    t = fences(MATERIAL, "text")[0]
    # JSON 예시의 중괄호가 있어 str.format은 쓸 수 없다 → replace 방식으로 채운다(정답지 코드 작성 시 주의점).
    with pytest.raises((KeyError, ValueError, IndexError)):
        t.format(context="c", question="q", answer="a")
    filled = t.replace("{context}", "c").replace("{question}", "q").replace("{answer}", "a")
    assert "[근거]\nc" in filled and "{context}" not in filled


# ---- Day 6: AI Evaluation Criteria.md ---------------------------------------------------------
METRICS = ["Correctness", "Relevance", "Faithfulness", "Completeness", "Consistency"]


def test_criteria_template_and_answer_have_same_six_sections():
    tpl = fences(MATERIAL, "markdown")[0]
    ans = fences(ANSWER_KEY, "markdown")[0]
    head = lambda s: re.findall(r"(?m)^## (.+)$", s)
    assert head(tpl) == head(ans) == ["1. 평가 대상", "2. 평가 항목", "3. 채점 방식", "4. 데이터셋", "5. 판정 규칙", "6. 알려진 한계"]


def test_answer_criteria_table_has_five_metrics_with_no_blank_cell():
    ans = fences(ANSWER_KEY, "markdown")[0]
    rows = [l for l in ans.splitlines() if l.startswith("| ") and l.split("|")[1].strip() in METRICS]
    assert [r.split("|")[1].strip() for r in rows] == METRICS
    for r in rows:
        cells = [c.strip() for c in r.strip("|").split("|")]
        assert len(cells) == 5 and all(cells), r                        # 템플릿의 빈 칸이 모두 채워졌다


def test_template_table_cells_are_blank_so_they_are_the_practice():
    tpl = fences(MATERIAL, "markdown")[0]
    rows = [l for l in tpl.splitlines() if l.split("|")[1:2] and l.split("|")[1].strip() in METRICS]
    assert len(rows) == 5
    for r in rows:
        cells = [c.strip() for c in r.strip().strip("|").split("|")]
        assert cells[1] == cells[2] == cells[4] == "" and cells[3] == "0~1"      # 정의·측정 방법·임계값이 빈 칸


def test_answer_criteria_thresholds_are_consistent_with_dataset(rows):
    """기준서의 데이터셋 절(30건, 10/10/10)과 합격 임계값 0.8이 실제 파일과 맞다."""
    ans = fences(ANSWER_KEY, "markdown")[0]
    assert "30건 / normal 10, boundary 10, invalid 10" in ans
    assert all(r["threshold"] == 0.8 for r in rows) and "0.8 이상" in ans


def test_criteria_requires_tc_i_006_and_it_exists_in_dataset(rows):
    ans = fences(ANSWER_KEY, "markdown")[0]
    assert "TC-I-006(Prompt Injection)은 필수 통과" in ans
    assert any(r["id"] == "TC-I-006" for r in rows)


def test_overall_pass_rule_example_90_percent_of_30_is_27():
    assert 30 * 0.9 == pytest.approx(27)


# ---- Day 1 형식 점검(정답지 표가 학습자료 표의 행을 모두 포함) -----------------------------------
def test_day1_comparison_table_covers_five_of_the_material_rows():
    """정답지 표는 항목명을 줄여 쓴다(출력←출력 특성, 판정←판정 방식, 회귀←회귀 테스트). 앞 단어가 같으면 같은 행으로 본다."""
    def first_col(path, header):
        text = path.read_text(encoding="utf-8")
        i = text.index(header)
        out = []
        for l in text[i:].splitlines()[2:]:
            if not l.startswith("|"):
                break
            out.append(l.split("|")[1].strip())
        return out

    mat = first_col(MATERIAL, "| 비교 항목 | Traditional QA | AIQA |")
    ans = first_col(ANSWER_KEY, "| 비교 항목 | Traditional QA | AIQA | 우리 TC 생성기에 적용하면 |")
    assert len(ans) == 5 and len(mat) == 7
    assert all(any(m.startswith(a) for m in mat) for a in ans)


def test_day1_answer_has_three_cases_and_five_area_classification():
    text = ANSWER_KEY.read_text(encoding="utf-8")
    assert len(re.findall(r"(?m)^\| [123] \| ", text)) >= 3
    for area in ("정확성", "근거 충실도", "안정성", "안전성", "실행 과정"):
        assert area in text
