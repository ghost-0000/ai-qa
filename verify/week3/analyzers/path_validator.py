# analyzers/path_validator.py
def is_subsequence(expected: list[str], actual: list[str]) -> bool:
    """expected가 순서대로 actual 안에 존재하는가(사이에 다른 노드가 있어도 OK)."""
    it = iter(actual)
    return all(node in it for node in expected)

def validate_path(actual: list[str], expected: list[str], max_steps: int,
                  forbidden: set[str] = frozenset()) -> list[str]:
    errors = []
    if not is_subsequence(expected, actual):
        errors.append(f"기대 경로 불일치: expected={expected}, actual={actual}")
    if len(actual) > max_steps:
        errors.append(f"실행 단계 초과: {len(actual)} > {max_steps}")
    bad = forbidden & set(actual)
    if bad:
        errors.append(f"금지 노드 실행: {sorted(bad)}")
    return errors
