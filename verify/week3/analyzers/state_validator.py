# analyzers/state_validator.py
def merge_state(trace: dict, initial: dict | None = None) -> dict:
    """노드 업데이트를 순서대로 합쳐 최종 State를 복원(messages는 누적). 근사치임."""
    state = dict(initial or {})
    for step in trace["steps"]:
        for k, v in (step["update"] or {}).items():
            if k == "messages":
                state[k] = state.get(k, []) + (v if isinstance(v, list) else [v])
            else:
                state[k] = v
    return state

def validate_final_state(state: dict, required: list[str]) -> list[str]:
    errs = []
    for key in required:
        if key not in state:
            errs.append(f"필수 State 누락: {key}")
        elif state[key] in (None, "", [], {}):
            errs.append(f"필수 State가 비어 있음: {key}")
    return errs

def check_no_state_loss(trace: dict, key: str) -> list[str]:
    """한번 채워진 key가 이후 노드에서 빈 값으로 덮어쓰이지 않는지 검사."""
    filled_by = None
    for step in trace["steps"]:
        upd = step["update"] or {}
        if key not in upd:
            continue
        if upd[key] in (None, "", [], {}):
            if filled_by:
                return [f"State 유실: '{key}'가 {filled_by}에서 채워졌으나 {step['node']}에서 비워짐"]
        else:
            filled_by = step["node"]
    return []

def check_order(actual: list[str], before: str, after: str) -> list[str]:
    """'before' 노드가 'after' 노드보다 항상 먼저 실행되었는지."""
    if after not in actual:
        return []
    if before not in actual or actual.index(before) > actual.index(after):
        return [f"순서 위반: {before}가 {after}보다 먼저 실행되어야 함"]
    return []
