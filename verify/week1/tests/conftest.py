import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

WEEK = Path(__file__).resolve().parents[1]                  # verify/week1
ROOT = WEEK.parents[1]                                      # 프로젝트 루트
DATASET = WEEK / "datasets" / "llm_dataset.jsonl"
MATERIAL = next((ROOT / "data").glob("AIQA 1주*.md"))
ANSWER_KEY = ROOT / "answers" / "AIQA 1주차 오늘의 실습 정답지.md"


@pytest.fixture(scope="session")
def rows():
    return [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()]


@pytest.fixture
def write_jsonl(tmp_path):
    """줄 목록(dict는 JSON으로 직렬화, str은 그대로)을 tmp 파일로 쓰고 경로를 돌려준다."""
    def _write(lines):
        p = tmp_path / "ds.jsonl"
        p.write_text("\n".join(json.dumps(x, ensure_ascii=False) if isinstance(x, dict) else x for x in lines) + "\n",
                     encoding="utf-8")
        return str(p)
    return _write


def run_script(script, *args):
    """학습자료 그대로의 스크립트를 별도 프로세스로 실행한다(종료 코드·출력 확인용)."""
    return subprocess.run([sys.executable, "-X", "utf8", str(WEEK / script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", cwd=WEEK)
