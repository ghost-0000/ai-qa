# analyzers/tool_validator.py
TOOL_SPECS = {   # 내 시스템의 도구로 교체(이름은 예시)
    "search_requirements": {"required": {"query": str}, "optional": {"top_k": int}},
    "save_test_cases":     {"required": {"cases": list}, "optional": {}},
}

def extract_tool_calls(trace: dict) -> list[dict]:
    """Trace의 messages에서 tool_calls를 모은다(LangChain AIMessage 또는 dict)."""
    calls = []
    for step in trace["steps"]:
        msgs = (step["update"] or {}).get("messages", [])
        msgs = msgs if isinstance(msgs, list) else [msgs]
        for m in msgs:
            tcs = m.get("tool_calls") if isinstance(m, dict) else getattr(m, "tool_calls", None)
            for tc in tcs or []:
                calls.append({"node": step["node"], "name": tc["name"], "args": tc.get("args", {})})
    return calls

def validate_call(call: dict) -> list[str]:
    spec = TOOL_SPECS.get(call["name"])
    if spec is None:
        return [f"알 수 없는 도구: {call['name']}"]
    errs, args = [], call["args"]
    for key, typ in spec["required"].items():
        if key not in args:
            errs.append(f"{call['name']}: 필수 인자 누락 '{key}'")
        elif not isinstance(args[key], typ):
            errs.append(f"{call['name']}: '{key}' 타입 오류 ({type(args[key]).__name__})")
    allowed = set(spec["required"]) | set(spec["optional"])
    for key in args:
        if key not in allowed:
            errs.append(f"{call['name']}: 허용되지 않는 인자 '{key}'")
    return errs

def validate_tools(trace: dict, expected_tools: list[str], max_calls: int = 10) -> list[str]:
    calls = extract_tool_calls(trace)
    errs = [e for c in calls for e in validate_call(c)]
    called = [c["name"] for c in calls]
    for name in expected_tools:
        if name not in called:
            errs.append(f"기대 도구 미호출: {name}")
    if len(calls) > max_calls:
        errs.append(f"도구 호출 횟수 초과: {len(calls)} > {max_calls}")
    return errs
