# evaluators/judge.py
import json, re, time
from pathlib import Path

PROMPT = """당신은 엄격한 QA 평가자입니다.
[질문]\n{question}\n
[기준 답안]\n{expected}\n
[평가 대상 답변]\n{answer}\n
평가 기준: {criteria}
채점 순서: (1) 답변의 핵심 주장 나열 (2) 기준 답안과 비교 (3) 1~5 정수 점수 결정.
반드시 JSON만 출력: {{"reason": "...", "score": <1-5>}}
"""

def call_llm(prompt: str) -> str:
    """사용하는 LLM API로 교체. temperature는 0으로 고정."""
    raise NotImplementedError

def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)      # 코드블록·잡소리 제거
    if not m:
        raise ValueError("JSON 없음")
    data = json.loads(m.group())
    score = int(data["score"])
    if not 1 <= score <= 5:
        raise ValueError(f"범위 밖 점수: {score}")
    return {"reason": str(data.get("reason", "")), "score": score}

def judge(question, expected, answer, criteria, retries=2) -> dict:
    prompt = PROMPT.format(question=question, expected=expected,
                           answer=answer, criteria=criteria)
    last_err = None
    for attempt in range(retries + 1):
        try:
            result = parse_json(call_llm(prompt))
            result["normalized"] = (result["score"] - 1) / 4     # 1~5 → 0~1
            return result
        except Exception as e:          # 파싱 실패·API 오류 모두 재시도
            last_err = e
            time.sleep(1 + attempt)
    return {"reason": f"Judge 실패: {last_err}", "score": None, "normalized": None}

def save(results: list, path="results/judge_results.json"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
