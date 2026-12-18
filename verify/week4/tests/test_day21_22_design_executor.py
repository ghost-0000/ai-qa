"""Day 21(공통 결과 레코드) · Day 22(실행기 통합, 종료 코드 0/1/2)."""
import dataclasses
import json
import re

import pytest
import yaml
from conftest import CONFIG, W4, case
from evaluators.records import ResultRecord

FIELDS = ["run_id", "case_id", "eval_type", "metric", "score", "threshold", "passed", "reason",
          "model", "prompt_version", "judge_model", "created_at"]


# ---- Day 21 --------------------------------------------------------------------
def test_record_has_the_12_common_fields_in_table_order():
    assert [f.name for f in dataclasses.fields(ResultRecord)] == FIELDS


def test_record_defaults_and_created_at_autofill():
    r = ResultRecord(run_id="r1", case_id="TC-N-001", eval_type="llm", metric="correctness",
                     score=None, threshold=0.8, passed=None)
    assert r.reason == "" and r.model == ""
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", r.created_at)
    assert r.to_dict()["score"] is None and r.to_dict()["passed"] is None        # 측정 불가는 0이 아니라 None


def test_explicit_created_at_is_kept():
    r = ResultRecord("r", "c", "llm", "m", 1.0, 0.8, True, created_at="2026-12-21T00:00:00")
    assert r.created_at == "2026-12-21T00:00:00"


def test_config_yaml_loads_with_expected_keys():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert set(cfg) == {"run", "thresholds", "regression", "datasets"}
    assert cfg["thresholds"] == {"correctness": 0.80, "relevance": 0.80, "faithfulness": 0.80,
                                 "tool_correctness": 0.85, "task_completion": 0.85}
    assert cfg["regression"] == {"max_drop": 0.05, "max_new_failures": 0}


# ---- Day 22: run_all / main 종료 코드 ------------------------------------------------
def test_exit_0_when_all_pass_and_json_is_written(proj):
    proj.write_dataset("llm", [case("L1", {"correctness": 0.9}), case("L2", {"correctness": 0.85, "relevance": 0.9})])
    r = proj.main("--type", "llm")
    assert r.returncode == 0 and "총 3건 / FAIL 0 / 평가 오류 0" in r.stdout
    rows = proj.last_run_json()
    assert len(rows) == 3 and all(x["passed"] is True for x in rows)
    assert set(rows[0]) == set(FIELDS)


def test_exit_1_when_one_case_fails(proj):
    proj.write_dataset("llm", [case("L1", {"correctness": 0.9}), case("L2", {"correctness": 0.5})])
    r = proj.main("--type", "llm")
    assert r.returncode == 1 and "FAIL 1 / 평가 오류 0" in r.stdout
    assert [x["case_id"] for x in proj.last_run_json() if x["passed"] is False] == ["L2"]


def test_exit_2_when_one_case_errors_and_others_still_run(proj):
    proj.write_dataset("llm", [case("L1", {"correctness": 0.9}),
                               case("L2", {"correctness": 0.9}, fake_raise="API key expired"),
                               case("L3", {"correctness": 0.9})])
    r = proj.main("--type", "llm")
    assert r.returncode == 2 and "평가 오류 1" in r.stdout
    rows = proj.last_run_json()
    assert [x["case_id"] for x in rows] == ["L1", "L2", "L3"]                      # 나머지 케이스는 계속 실행됨
    err = rows[1]
    assert err["metric"] == "evaluation_error" and err["passed"] is None and err["score"] is None
    assert err["reason"] == "RuntimeError: API key expired"


def test_exit_2_beats_exit_1_when_both_fail_and_error(proj):
    proj.write_dataset("llm", [case("L1", {"correctness": 0.1}), case("L2", {"correctness": 0.9}, fake_raise="x")])
    assert proj.main("--type", "llm").returncode == 2


def test_bad_row_missing_required_field_gives_exit_2(proj):
    """Day 22 실습 3: '잘못된 데이터'는 JSON은 유효하지만 필수 필드(input)가 없는 행이어야 종료 코드 2가 된다."""
    bad = {"id": "BAD-1", "fake_scores": {"correctness": 0.9}}                      # input 없음 -> KeyError
    proj.write_dataset("llm", [case("L1", {"correctness": 0.9}), bad])
    r = proj.main("--type", "llm")
    assert r.returncode == 2
    assert proj.last_run_json()[1]["reason"] == "KeyError: 'input'"


def test_defect_broken_json_line_crashes_with_exit_1_not_2(proj):
    """결함: JSON 문법이 깨진 줄은 try 밖(load_jsonl)에서 터져 traceback + 종료 코드 1(= '품질 미달'로 오인)."""
    proj.write_dataset("llm", [], raw_lines=[json.dumps(case("L1", {"correctness": 0.9})), "{깨진 json"])
    r = proj.main("--type", "llm")
    assert r.returncode == 1 and "JSONDecodeError" in r.stderr
    assert proj.result_files() == []                                                # 결과 파일도 없음


def test_defect_missing_dataset_file_also_exits_1(proj):
    r = proj.main("--type", "rag")                                                  # rag_dataset.jsonl 없음
    assert r.returncode == 1 and "FileNotFoundError" in r.stderr


def test_defect_empty_dataset_exits_0_silently(proj):
    """결함 후보: 케이스가 0건이면 '총 0건' 출력 후 종료 코드 0(성공). 데이터 누락이 성공으로 보인다."""
    proj.write_dataset("llm", [], raw_lines=[""])
    r = proj.main("--type", "llm")
    assert r.returncode == 0 and "총 0건 / FAIL 0 / 평가 오류 0" in r.stdout
    assert proj.result_files() == []


def test_limit_and_type_selection(proj):
    proj.write_dataset("llm", [case(f"L{i}", {"correctness": 0.9}) for i in range(1, 6)])
    proj.write_dataset("agent", [case("A1", {"tool_correctness": 0.9}), case("A2", {"tool_correctness": 0.9})])
    r = proj.main("--type", "llm", "--limit", "3")
    assert r.returncode == 0 and "총 3건" in r.stdout
    r = proj.main("--type", "llm", "agent", "--limit", "2")
    assert "총 4건" in r.stdout                                                      # --limit은 유형마다 적용


def test_unknown_type_raises_keyerror_exit_1(proj):
    r = proj.main("--type", "video")
    assert r.returncode == 1 and "KeyError" in r.stderr


def test_registry_has_three_evaluation_types():
    from executor.test_executor import REGISTRY
    assert set(REGISTRY) == {"llm", "rag", "agent"}


def test_defect_threshold_key_missing_in_config_becomes_evaluation_error(proj):
    """설정 파일 thresholds에 없는 지표(completeness 등)는 평가기가 KeyError -> 평가 오류(종료 코드 2).
    1주차 데이터의 completeness, RAG의 context_recall 같은 지표는 4주차 설정 파일에 키가 없다."""
    proj.write_dataset("llm", [case("L1", {"completeness": 0.9})])
    r = proj.main("--type", "llm")
    assert r.returncode == 2
    assert proj.last_run_json()[0]["reason"] == "KeyError: 'completeness'"


# ---- 보강안(main_integrated.py): 데이터 로딩 실패·0건을 종료 코드 2로 ------------------------
def test_fix_broken_json_line_gives_exit_2(proj):
    proj.write_dataset("llm", [], raw_lines=[json.dumps(case("L1", {"correctness": 0.9})), "{깨진 json"])
    r = proj.main("--type", "llm", script="main_integrated.py")
    assert r.returncode == 2 and "평가 실행 실패: JSONDecodeError" in r.stderr and "Traceback" not in r.stderr


def test_fix_missing_dataset_file_gives_exit_2(proj):
    r = proj.main("--type", "rag", script="main_integrated.py")
    assert r.returncode == 2 and "FileNotFoundError" in r.stderr


def test_fix_empty_dataset_gives_exit_2(proj):
    proj.write_dataset("llm", [], raw_lines=[""])
    r = proj.main("--type", "llm", script="main_integrated.py")
    assert r.returncode == 2 and "0건" in r.stderr
