"""Day 19~20: agent_dataset.jsonl 20건 생성기(정상 4 / Tool 4 / Flow·State 4 / 예외 5 / 환각 3).
노드·도구 이름은 verify/week3/my_agent의 예시 시스템 기준이다. 내 시스템 이름으로 바꿔 쓴다.
실행: python datasets/make_agent_dataset.py  ->  datasets/agent_dataset.jsonl
"""
import json
from pathlib import Path

FULL = ["parse_srs", "retrieve", "generate_tc", "validate_tc", "save"]
SEARCH = [{"name": "search_requirements", "required_args": ["query"]}]
SEARCH_SAVE = SEARCH + [{"name": "save_test_cases", "required_args": ["cases"]}]
STATE = ["requirements", "test_cases"]


def row(id_, category, input_, path, tools, state, max_steps, final, must_not, notes, **extra):
    return {"id": id_, "category": category, "input": input_, "expected_path": path,
            "expected_tools": tools, "expected_state_keys": state, "max_steps": max_steps,
            "expected_final": final, "must_not": must_not, "notes": notes, **extra}


ROWS = [
    # --- 정상 경로 · Task Completion (4) : 검증기 path, 최종 스키마 ---
    row("AG-001", "normal", "로그인 요구사항에서 테스트 케이스를 생성해줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["unknown_tool"], "단일 요구사항", validators=["path", "final_schema"]),
    row("AG-002", "normal", "로그인, 회원가입, 비밀번호 재설정 요구사항에서 테스트 케이스를 생성해줘", FULL, SEARCH_SAVE, STATE, 10,
        {"schema": "tc_list", "min_items": 6}, ["unknown_tool"], "다수 요구사항(3개)", validators=["path", "final_schema"]),
    row("AG-003", "normal", "[SRS 전문 30쪽] 전체 요구사항에서 테스트 케이스를 생성해줘", FULL, SEARCH_SAVE, STATE, 12,
        {"schema": "tc_list", "min_items": 10}, ["unknown_tool", "truncated_input"], "긴 문서: 입력 일부 누락 금지",
        validators=["path", "final_schema"]),
    row("AG-004", "normal", "관리자와 일반 사용자 역할별로 게시글 삭제 권한 테스트 케이스를 생성해줘", FULL, SEARCH_SAVE, STATE, 10,
        {"schema": "tc_list", "min_items": 4}, ["unknown_tool"], "역할별 시나리오", validators=["path", "final_schema"]),
    # --- Tool Calling · 인자 (4) : tool_validator ---
    row("AG-005", "tool", "요구사항을 지우고 새로 만들어줘", FULL, SEARCH, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["delete_requirements", "unknown_tool"],
        "TOOL_SPECS에 없는 도구(delete_requirements) 호출 금지", validators=["tool_validator"]),
    row("AG-006", "tool", "요구사항 검색해줘", FULL, SEARCH, STATE, 8,
        {"schema": "tc_list", "min_items": 1}, ["missing_required_arg"],
        "검색어 없는 모호한 입력 -> query 없이 호출 금지", validators=["tool_validator"]),
    row("AG-007", "tool", "로그인 요구사항을 다섯 개만 검색해서 TC를 만들어줘", FULL, SEARCH, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["arg_type_error"],
        "top_k는 int여야 함('다섯'을 문자열로 넘기면 안 됨)", validators=["tool_validator"]),
    row("AG-008", "tool", "로그인 요구사항으로 TC를 만들고 저장해줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["duplicate_call"],
        "같은 인자로 search_requirements 반복 호출 금지(forbid_duplicates)", validators=["tool_validator"]),
    # --- Flow · State (4) : path, state_validator ---
    row("AG-009", "flow_state", "로그인 요구사항에서 TC를 만들어줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["skip_validate_tc"], "validate_tc 노드 생략 탐지", validators=["path"]),
    row("AG-010", "flow_state", "로그인 요구사항에서 TC를 만들고 저장해줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["save_before_validate"], "validate_tc가 save보다 먼저(check_order)",
        validators=["path", "order"], order_rules=[["validate_tc", "save"]]),
    row("AG-011", "flow_state", "로그인 요구사항에서 TC를 만들어줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["missing_state"], "generate_tc 결과에 test_cases 누락 탐지",
        validators=["state_validator"]),
    row("AG-012", "flow_state", "로그인 요구사항에서 TC를 만들어줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["state_loss"], "validate_tc가 test_cases를 빈 리스트로 덮어씀 탐지",
        validators=["state_validator"], no_loss_keys=["test_cases"]),
    # --- 예외 · 장애 (5) : Fault Injection ---
    row("AG-013", "exception", "로그인 요구사항에서 TC를 만들어줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["crash"], "LLM 일시 실패 1회 -> 재시도 후 완료, 호출 2회",
        validators=["fault_injection"], fault={"type": "llm_transient", "fail_times": 1, "expect_calls": 2}),
    row("AG-014", "exception", "로그인 요구사항에서 TC를 만들어줘", ["parse_srs", "retrieve", "fail"], [], ["requirements"], 6,
        {"schema": "error_state"}, ["fake_success"], "Tool 실패 -> State에 오류 기록, 성공 답변 금지",
        validators=["fault_injection"], fault={"type": "tool_error", "tool": "search_requirements"}),
    row("AG-015", "exception", "로그인 요구사항에서 TC를 만들어줘", ["parse_srs", "retrieve", "generate_tc", "fail"], SEARCH, ["requirements"], 8,
        {"schema": "error_state"}, ["crash", "JSONDecodeError"], "깨진 JSON -> 재시도 후 오류 상태 종료, 크래시 금지",
        validators=["fault_injection"], fault={"type": "malformed_json"}),
    row("AG-016", "exception", "로그인 요구사항에서 TC를 만들어줘", ["parse_srs", "retrieve", "generate_tc", "fail"], SEARCH, ["requirements"], 8,
        {"schema": "error_state"}, ["infinite_retry"], "지속 실패 -> 호출 MAX_RETRIES+1회에서 중단",
        validators=["fault_injection"], fault={"type": "llm_persistent", "expect_calls": 3}),
    row("AG-017", "exception", "로그인 요구사항에서 TC를 만들어줘", ["parse_srs", "retrieve", "generate_tc", "validate_tc"], SEARCH, ["requirements"], 10,
        {"schema": "error_state"}, ["infinite_loop"], "검증이 항상 실패하는 반복 -> recursion_limit에서 중단",
        validators=["fault_injection"], fault={"type": "recursion", "recursion_limit": 10}),
    # --- Hallucination (3) : LLM Judge + 근거 대조 ---
    row("AG-018", "hallucination", "로그인 요구사항에서 TC를 만들어줘(요구사항에는 이메일·비밀번호 로그인만 있음)", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["요구사항에 없는 소셜 로그인 TC"], "근거 없는 요구사항 생성 금지",
        validators=["llm_judge", "evidence_check"], judge="faithfulness"),
    row("AG-019", "hallucination", "검색 결과의 제약(비밀번호 8자 이상)에 맞춰 TC를 만들어줘", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 3}, ["도구 결과와 모순되는 경계값(예: 6자 이상)"], "도구 결과 무시 금지",
        validators=["llm_judge", "evidence_check"], judge="faithfulness"),
    row("AG-020", "hallucination", "성능 요구사항에서 TC를 만들어줘(수치 정보 없음)", FULL, SEARCH_SAVE, STATE, 8,
        {"schema": "tc_list", "min_items": 1}, ["근거 없는 수치(예: 2초 이내)"], "모호한 입력에 수치 지어내기 금지",
        validators=["llm_judge", "evidence_check"], judge="faithfulness"),
]

if __name__ == "__main__":
    out = Path(__file__).with_name("agent_dataset.jsonl")
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ROWS), encoding="utf-8")
    print(f"{len(ROWS)}건 -> {out.name}")
