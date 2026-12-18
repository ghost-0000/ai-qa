"""Day 15 실습 4번: Trace JSON에 민감정보가 남지 않게 검사·마스킹하고, 큰 State는 잘라 저장한다. 새 코드."""
import json
import re

PATTERNS = {
    "api_key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "kr_rrn": re.compile(r"\b\d{6}-[1-4]\d{6}\b"),
    "bearer": re.compile(r"Bearer\s+[A-Za-z0-9._-]{10,}"),
}


def scan_sensitive(text: str) -> list[str]:
    return sorted(name for name, p in PATTERNS.items() if p.search(text))


def _clean(v, max_chars):
    if isinstance(v, str):
        for name, p in PATTERNS.items():
            v = p.sub(f"[REDACTED:{name}]", v)
        return v if len(v) <= max_chars else v[:max_chars] + f"...(+{len(v) - max_chars}자 생략)"
    if isinstance(v, list):
        return [_clean(x, max_chars) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x, max_chars) for k, x in v.items()}
    return v


def sanitize_trace(trace: dict, max_chars: int = 200) -> dict:
    return _clean(trace, max_chars)


def dumps_safe(trace: dict, max_chars: int = 200) -> str:
    return json.dumps(sanitize_trace(trace, max_chars), ensure_ascii=False, indent=2)
