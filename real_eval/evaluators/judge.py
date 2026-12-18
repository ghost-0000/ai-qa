import json, os, re, time
from pathlib import Path

from google import genai
from google.genai import types

JUDGE_MODEL = "gemini-3.5-flash-lite"

PROMPT = """
    당신은 엄격한 QA평가자 입니다. 
    [질문]\n{question}\n
    [기준 답안]\n{expected}\n
    [평가 대상 답변]\n{answer}\n
    평가 기준 : {criteria}
    채점 순서 : (1) 답변의 핵심 주장 나열 (2) 기준 답안과 비교 (3) 1~5 정수 점수 결정. 
    반드시 JSON만 출력: {{"reason":"...", "score":<1-5>}}
"""

_client = None

def _get_client():
    # 첫 호출 때 한 번만 만들고 재사용한다.
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    return _client

def call_llm(prompt: str) -> str:
    """Gemini API로 심판 호출. temperature는 0으로 고정. """
    response = _get_client().models.generate_content(
        model=JUDGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
        ),
    )
    return (response.text or "").strip()

def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("JSON없음")
    data = json.loads(m.group())
    score = int(data["score"])
    if not 1 <= score <= 5:
        raise ValueError(f"범위 밖 점수 : {score}")
    return {"reason": str(data.get("reason","")), "score": score}

def judge(question, expected, answer, criteria, retries=2) -> dict:
    prompt = PROMPT.format(question=question, expected=expected, answer=answer, criteria=criteria)
    last_err = None
    for attempt in range(retries + 1):
        try:
            result = parse_json(call_llm(prompt))
            result["normalized"] = (result["score"] -1) / 4
            return result
        except Exception as e:
            last_err = e
            time.sleep(1+attempt)
    return {"reason":f"Judge실패: {last_err}", "score":None, "normalized":None}

def save(results: list, path = "results/judge_results.json"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")