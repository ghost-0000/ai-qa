"""TC 생성 Agent 흉내. 정책: LLM 호출은 실패 시 MAX_RETRIES번 재시도(총 MAX_RETRIES+1회), 그래도 실패하면 State에 error 기록."""
import json

from . import llm, tools
from .toy_graph import ToyGraph

MAX_RETRIES = 2
MIN_CASES = 3


def parse_srs(state):
    return {"requirements": [state["input"]]}


def retrieve(state):
    q = state["input"]
    try:
        found = tools.search_requirements(q)
    except Exception as e:                       # Tool 실패는 State에 기록하고 계속 진행하지 않는다
        return {"error": f"TOOL_FAILED: {type(e).__name__}: {e}"}
    return {"context": found,
            "messages": [{"tool_calls": [{"name": "search_requirements", "args": {"query": q}}]}]}


def make_generate(handle_json_errors=True):
    def generate_tc(state):
        last = None
        for _ in range(MAX_RETRIES + 1):
            try:
                raw = llm.call_llm("TC 생성: " + state["input"])
                data = json.loads(raw)
                return {"test_cases": data["test_cases"], "regen": state.get("regen", 0) + 1}
            except (TimeoutError, ConnectionError, json.JSONDecodeError, KeyError) as e:
                if not handle_json_errors and isinstance(e, json.JSONDecodeError):
                    raise                        # 순진한 구현: 깨진 JSON을 처리하지 않고 그대로 터뜨림
                last = e
        return {"error": f"LLM_FAILED: {type(last).__name__}: {last}"}
    return generate_tc


def make_validate(max_regen=None):
    def validate_tc(state):
        ok = len(state.get("test_cases") or []) >= MIN_CASES
        if not ok and max_regen is not None and state.get("regen", 0) > max_regen:
            return {"valid": False, "error": "VALIDATION_FAILED"}     # 정책 한도 초과: 오류를 업데이트로 남긴다
        return {"valid": ok}
    return validate_tc


def save(state):
    cases = state["test_cases"]
    return {"saved": True, "status": "done",
            "messages": [{"tool_calls": [{"name": "save_test_cases", "args": {"cases": cases}}]}]}


def fail(state):
    return {"status": "failed"}              # 성공한 것처럼 답하지 않는다(saved/answer를 만들지 않음)


def build_graph(handle_json_errors=True, skip_validate=False, max_regen=None):
    """max_regen=None이면 검증 실패 시 무한 재생성(recursion_limit이 막아야 함), 숫자면 그 횟수 후 실패 종료."""
    nodes = {"parse_srs": parse_srs, "retrieve": retrieve, "generate_tc": make_generate(handle_json_errors),
             "validate_tc": make_validate(max_regen), "save": save, "fail": fail}

    def route(state, last):
        if last != "fail" and state.get("error"):
            return "fail"
        if last == "parse_srs":
            return "retrieve"
        if last == "retrieve":
            return "generate_tc"
        if last == "generate_tc":
            return "save" if skip_validate else "validate_tc"
        if last == "validate_tc":
            return "save" if state["valid"] else "generate_tc"
        return None                          # save, fail -> END
    return ToyGraph(nodes, route, "parse_srs")
