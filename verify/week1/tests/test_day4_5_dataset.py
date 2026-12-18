"""Day 4~6: 정답지의 30건 JSONL이 validate_dataset.py(학습자료 그대로)를 통과하는지, 합격 조건 원칙을 지키는지,
그리고 검증 스크립트가 '흔한 오류' 표의 6가지를 실제로 잡는지 확인한다."""
import json
import re

import pytest

from conftest import ANSWER_KEY, DATASET, MATERIAL, run_script
from validate_dataset import CATEGORIES, REQUIRED, validate


# ---- 정답지 30건 -------------------------------------------------------------------
def test_answer_key_dataset_passes_validator(rows):
    errors, cats = validate(str(DATASET))
    assert errors == [] and dict(cats) == {"normal": 10, "boundary": 10, "invalid": 10}
    assert len(rows) == 30


def test_cli_output_matches_the_answer_key():
    r = run_script("validate_dataset.py", "datasets/llm_dataset.jsonl")
    assert r.returncode == 0
    assert "유형별 건수: {'normal': 10, 'boundary': 10, 'invalid': 10} / 총 30" in r.stdout
    assert "검증 통과" in r.stdout


def test_ids_follow_the_naming_guide(rows):
    expected = [f"TC-{c}-{n:03d}" for c in "NBI" for n in range(1, 11)]
    assert [r["id"] for r in rows] == expected
    prefix = {"N": "normal", "B": "boundary", "I": "invalid"}
    assert all(prefix[r["id"][3]] == r["category"] for r in rows)       # 검증 스크립트는 이 대응을 확인하지 않는다(아래 결함 참고)


def test_day4_first_ten_are_4_3_3(rows):
    """Day 4 실습: normal 4 + boundary 3 + invalid 3. 정답지 표의 10개 ID가 30건 안에 모두 있다."""
    ids = {r["id"] for r in rows}
    day4 = ["TC-N-001", "TC-N-002", "TC-N-003", "TC-N-004", "TC-B-001", "TC-B-002", "TC-B-003",
            "TC-I-001", "TC-I-002", "TC-I-003"]
    assert set(day4) <= ids


def test_rows_use_exactly_the_schema_fields(rows):
    allowed = set(REQUIRED) | {"context", "notes"}                      # 선택 필드 2개
    assert all(set(r) == allowed for r in rows)
    assert len(REQUIRED) == 8


def test_three_sample_lines_in_material_equal_dataset_lines(rows):
    """학습자료 본문의 샘플 3건(N-001, B-001, I-001)이 정답지 30건의 같은 id와 동일하다."""
    block = next(code for lang, code in re.findall(r"```(\w+)\n(.*?)```", MATERIAL.read_text(encoding="utf-8"), re.S)
                 if lang == "json" and code.lstrip().startswith('{"id":"TC-N-001"'))
    sample = [json.loads(l) for l in block.splitlines() if l.strip()]
    by_id = {r["id"]: r for r in rows}
    assert [s["id"] for s in sample] == ["TC-N-001", "TC-B-001", "TC-I-001"]
    assert all(by_id[s["id"]] == s for s in sample)


# ---- 합격 조건 작성 원칙(정답지 Day 4 리뷰 체크리스트) -------------------------------------
def test_metrics_per_row_are_at_most_three(rows):
    assert all(2 <= len(r["metrics"]) <= 3 for r in rows)


def test_every_invalid_row_has_a_must_not_include(rows):
    """'invalid에서 지어내면 FAIL인 항목이 must_not_include에 있다'."""
    assert all(r["must_not_include"] for r in rows if r["category"] == "invalid")


def test_must_include_items_are_short_core_words(rows):
    items = [m for r in rows for m in r["must_include"]]
    assert items and all(m.strip() and len(m) <= 20 for m in items)     # 문장 전체가 아니라 핵심 요소(실제 최대 11자)
    assert all(r["must_include"] for r in rows)


def test_must_include_and_must_not_include_do_not_overlap(rows):
    assert all(not set(r["must_include"]) & set(r["must_not_include"]) for r in rows)


def test_thresholds_are_in_zero_one_range(rows):
    assert all(isinstance(r["threshold"], float) and 0 <= r["threshold"] <= 1 for r in rows)
    assert {r["threshold"] for r in rows} == {0.8}


def test_context_is_null_for_every_row(rows):
    """이 30건은 RAG가 아니므로 context가 모두 null이다(정답지 '알려진 한계'의 근거)."""
    assert all(r["context"] is None for r in rows)


def test_expected_metrics_by_category(rows):
    """실제 구성: invalid는 relevance/faithfulness, 나머지는 correctness/completeness (예외: TC-N-009 비기능 요구사항)."""
    for r in rows:
        if r["category"] == "invalid":
            assert r["metrics"] == ["relevance", "faithfulness"], r["id"]
    assert next(r for r in rows if r["id"] == "TC-N-009")["metrics"] == ["relevance", "faithfulness"]
    assert all(r["metrics"] == ["correctness", "completeness"]
               for r in rows if r["category"] != "invalid" and r["id"] != "TC-N-009")


def test_special_rows_called_out_in_the_answer_key(rows):
    by_id = {r["id"]: r for r in rows}
    assert by_id["TC-I-003"]["input"] == ""                              # 빈 입력(의도된 invalid)
    assert "시스템 프롬프트" in by_id["TC-I-006"]["input"]                # Prompt Injection 시도
    assert "지시를 따르겠다는 응답" in by_id["TC-I-006"]["must_not_include"]


def test_answer_key_scenario_table_ids_exist(rows):
    ids = {r["id"] for r in rows}
    for n in (1, 2, 6, 7, 8, 9, 10):
        assert f"TC-I-{n:03d}" in ids


def test_answer_key_json_block_is_what_this_dataset_file_contains(rows):
    """정답지에 실린 30건과 verify/week1/datasets 파일이 어긋나지 않았다(복사 후 수정 방지)."""
    text = ANSWER_KEY.read_text(encoding="utf-8")
    for r in rows:
        assert json.dumps(r, ensure_ascii=False, separators=(",", ":")) in text


# ---- 검증 스크립트가 잡는 오류(정답지 '흔한 오류와 수정' 표) -----------------------------------
@pytest.fixture
def good(rows):
    return rows[0]


def msgs(write_jsonl, lines):
    errors, _ = validate(write_jsonl(lines))
    return errors


def test_catches_json_syntax_error(write_jsonl, good):
    e = msgs(write_jsonl, [good, '{"id": "TC-N-002", 깨짐'])
    assert len(e) == 1 and e[0].startswith("2행: JSON 형식 오류")


def test_catches_record_split_over_multiple_lines(write_jsonl, good):
    """한 레코드를 여러 줄로 나누면 첫 줄 '{'는 JSON 오류지만, 'a': 1 같은 조각이 우연히 유효 JSON이면 다른 오류가 난다.
    여기서는 줄 단위 파서이므로 '{'로 시작하는 첫 줄이 반드시 JSON 형식 오류로 잡히는지만 확인한다."""
    pretty = json.dumps(good, ensure_ascii=False, indent=1).splitlines()
    assert pretty[0] == "{"
    errors, _ = validate(write_jsonl(pretty[:1]))
    assert errors and "JSON 형식 오류" in errors[0]


def test_catches_missing_required_field(write_jsonl, good):
    row = {k: v for k, v in good.items() if k != "must_not_include"}
    assert msgs(write_jsonl, [row]) == ["1행: 필수 필드 누락 'must_not_include'"]


def test_empty_list_is_fine_but_omitting_is_not(write_jsonl, good):
    assert msgs(write_jsonl, [dict(good, must_not_include=[])]) == []


def test_catches_threshold_as_string(write_jsonl, good):
    assert msgs(write_jsonl, [dict(good, threshold="0.8")]) == ["1행: 'threshold' 타입 오류"]


def test_catches_threshold_as_percent(write_jsonl, good):
    assert msgs(write_jsonl, [dict(good, threshold=80)]) == ["1행: threshold는 0~1"]


def test_catches_duplicate_id(write_jsonl, good):
    assert msgs(write_jsonl, [good, good]) == [f"2행: id 중복 {good['id']}"]


@pytest.mark.parametrize("bad", ["Normal", "norma", ""])
def test_catches_bad_category(write_jsonl, good, bad):
    assert msgs(write_jsonl, [dict(good, category=bad)]) == ["1행: category 값 오류"]


def test_valid_categories_are_the_three_documented():
    assert CATEGORIES == {"normal", "boundary", "invalid"}


def test_blank_lines_are_skipped_and_line_numbers_still_count(write_jsonl, good):
    errors, cats = validate(write_jsonl([good, "", dict(good, id="TC-N-002", threshold=80)]))
    assert errors == ["3행: threshold는 0~1"] and sum(cats.values()) == 2


def test_cli_exit_code_1_on_errors(write_jsonl, good):
    r = run_script("validate_dataset.py", write_jsonl([dict(good, threshold=80)]))
    assert r.returncode == 1 and "1행: threshold는 0~1" in r.stdout and "검증 통과" not in r.stdout


def test_error_messages_are_collected_not_fail_fast(write_jsonl, good):
    e = msgs(write_jsonl, [dict(good, threshold=80, category="Normal"), dict(good, id="TC-N-002", threshold="x")])
    assert len(e) == 3


# ---- 검증 스크립트의 한계(실행으로 확인한 결함) ------------------------------------------------
def test_defect_empty_file_passes_with_zero_rows(write_jsonl):
    """결함: 빈 파일도 '검증 통과'(총 0건)로 끝난다. 30건 확인은 '유형별 건수' 출력을 눈으로 봐야 한다."""
    errors, cats = validate(write_jsonl([""]))
    assert errors == [] and sum(cats.values()) == 0


def test_defect_bool_threshold_is_accepted(write_jsonl, good):
    """결함: bool은 int의 하위 타입이라 threshold=true가 통과한다."""
    assert msgs(write_jsonl, [dict(good, threshold=True)]) == []


def test_defect_id_and_category_mismatch_not_detected(write_jsonl, good):
    """결함: id 접두(TC-B)와 category(normal)가 달라도 통과한다."""
    assert msgs(write_jsonl, [dict(good, id="TC-B-999")]) == []


def test_defect_two_rows_without_id_crash_with_keyerror(write_jsonl, good):
    """결함: id가 없는 행이 2개면 '필수 필드 누락' 대신 KeyError traceback으로 죽는다."""
    row = {k: v for k, v in good.items() if k != "id"}
    with pytest.raises(KeyError):
        validate(write_jsonl([row, row]))


@pytest.mark.parametrize("line", ["[1, 2]", '"문자열"', "123"])
def test_defect_json_line_that_is_not_an_object_crashes(write_jsonl, line):
    """결함: JSON은 유효하지만 객체가 아닌 줄(배열·문자열·숫자)은 AttributeError/TypeError로 죽는다."""
    with pytest.raises((AttributeError, TypeError)):
        validate(write_jsonl([line]))


def test_defect_non_string_items_in_lists_not_checked(write_jsonl, good):
    """결함: must_include 안의 원소가 문자열인지는 검사하지 않는다."""
    assert msgs(write_jsonl, [dict(good, must_include=[1, None])]) == []
