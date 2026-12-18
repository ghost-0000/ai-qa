"""Day 17: 테스트 설계 표의 5개 케이스를 Mock Trace로 구현 (학습자료 state_validator·path_validator 그대로)."""
import pytest
from analyzers.path_validator import validate_path
from analyzers.state_validator import check_no_state_loss, check_order, merge_state, validate_final_state
from analyzers.trace_collector import collect_trace, node_path

FULL = ["parse_srs", "generate_tc", "validate_tc", "save"]
REQUIRED = ["requirements", "test_cases"]
CASES3 = ["TC-1", "TC-2", "TC-3"]


def step(node, **update):
    return {"node": node, "update": update, "ts": 0.0}


def trace(*steps):
    return {"steps": list(steps), "error": None, "duration_sec": 0.0}


def check_all(t):
    """5가지 검사를 모두 돌려 오류를 합친다."""
    path = node_path(t)
    errs = validate_path(path, FULL, max_steps=8)
    errs += validate_final_state(merge_state(t), REQUIRED)
    errs += check_no_state_loss(t, "test_cases")
    errs += check_order(path, "validate_tc", "save")
    return errs


# ① 정상 경로 -----------------------------------------------------------------
def test_1_normal_path_has_zero_errors():
    t = trace(step("parse_srs", requirements=["로그인"]), step("generate_tc", test_cases=CASES3),
              step("validate_tc", valid=True), step("save", saved=True))
    assert check_all(t) == []


# ② 필수 State 누락 -----------------------------------------------------------
def test_2_missing_required_state():
    t = trace(step("parse_srs", requirements=["로그인"]), step("generate_tc"),            # test_cases 없음
              step("validate_tc", valid=False), step("save", saved=True))
    assert check_all(t) == ["필수 State 누락: test_cases"]


# ③ State 유실 ----------------------------------------------------------------
def test_3_state_loss():
    t = trace(step("parse_srs", requirements=["로그인"]), step("generate_tc", test_cases=CASES3),
              step("validate_tc", test_cases=[]), step("save", saved=True))
    errs = check_all(t)
    assert "State 유실: 'test_cases'가 generate_tc에서 채워졌으나 validate_tc에서 비워짐" in errs
    assert "필수 State가 비어 있음: test_cases" in errs                                      # 최종 State 검사도 같이 잡음
    assert len(errs) == 2


# ④ 순서 위반 -----------------------------------------------------------------
def test_4_order_violation_save_before_validate():
    t = trace(step("parse_srs", requirements=["로그인"]), step("save", test_cases=CASES3),
              step("validate_tc", valid=True))
    assert check_order(node_path(t), "validate_tc", "save") == ["순서 위반: validate_tc가 save보다 먼저 실행되어야 함"]


# ⑤ 필수 노드 생략 ------------------------------------------------------------
def test_5_node_omitted_detected_by_path_validator():
    t = trace(step("parse_srs", requirements=["로그인"]), step("save", saved=True))
    path = node_path(t)
    errs = validate_path(path, FULL, max_steps=8)
    assert len(errs) == 1 and errs[0].startswith("기대 경로 불일치")
    # before(validate_tc)가 아예 없으면 check_order도 위반으로 본다
    assert check_order(path, "validate_tc", "save") == ["순서 위반: validate_tc가 save보다 먼저 실행되어야 함"]


# ---- check_order 경계 -----------------------------------------------------------
def test_check_order_when_after_node_absent_is_not_applicable():
    assert check_order(["parse_srs", "generate_tc"], "validate_tc", "save") == []


def test_check_order_ok_when_before_precedes_after():
    assert check_order(["validate_tc", "save"], "validate_tc", "save") == []


def test_check_order_uses_first_occurrence_only():
    """재시도로 validate_tc가 save 뒤에 또 나와도 '첫 등장'만 비교하므로 통과한다(한계)."""
    assert check_order(["validate_tc", "save", "validate_tc"], "validate_tc", "save") == []


# ---- State 헬퍼 -----------------------------------------------------------------
def test_merge_state_accumulates_messages_and_overwrites_others():
    t = trace(step("a", messages=[1], x=1), step("b", messages=2, x=2))
    assert merge_state(t, {"messages": [0]}) == {"messages": [0, 1, 2], "x": 2}


def test_validate_final_state_distinguishes_missing_and_empty():
    errs = validate_final_state({"a": [], "b": 0}, ["a", "b", "c"])
    # 0은 '비어 있음'으로 보지 않는다(b 통과). 빈 리스트(a)와 키 없음(c)은 서로 다른 메시지다.
    assert errs == ["필수 State가 비어 있음: a", "필수 State 누락: c"]


def test_state_loss_of_never_filled_key_is_not_reported():
    t = trace(step("a", test_cases=[]), step("b", test_cases=[]))
    assert check_no_state_loss(t, "test_cases") == []


# ---- merge_state는 근사치: 실제 그래프 최종 State와 비교 ------------------------------
def test_merge_state_matches_real_final_state_on_toy_graph(graph, inputs):
    t = collect_trace(graph, inputs)
    merged = merge_state(t, inputs)
    real = graph.final_state
    assert merged == real                                        # 이 ToyGraph에서는 완전 일치
