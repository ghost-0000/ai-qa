"""평가 대상 모델(피평가 모델)을 호출해 답변 문자열을 돌려준다."""
import os

from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"

_client = None


def _get_client():
    # 첫 호출 때 한 번만 만들고 재사용한다.
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    return _client


def run_model(question: str) -> str:
    """질문 하나를 모델에 보내고 답변 텍스트만 반환한다."""
    response = _get_client().models.generate_content(
        model=MODEL_NAME,
        contents=question,
        config=types.GenerateContentConfig(
            temperature=0,
            system_instruction="질문에 한국어로 간결하게 답하세요.",
        ),
    )
    return (response.text or "").strip()