import json

def call_llm(prompt: str) -> str:
    """가짜 LLM: 항상 TC 3건을 JSON으로 돌려준다."""
    return json.dumps({"test_cases": ["TC-1 정상 로그인", "TC-2 비밀번호 틀림", "TC-3 비밀번호 7자 경계"]},
                      ensure_ascii=False)
