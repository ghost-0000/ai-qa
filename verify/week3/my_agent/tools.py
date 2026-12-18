def search_requirements(query: str, top_k: int = 3):
    return [f"REQ-001: {query} 관련 요구사항"]

def save_test_cases(cases: list):
    return {"saved": len(cases)}
