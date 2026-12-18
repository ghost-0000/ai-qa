"""verify/ 에서 `pytest -q` 한 번으로 1·2·3·4주차 검증을 모두 돌린다.
주차마다 패키지 이름(evaluators, analyzers 등)이 겹치므로 각 주차를 별도 프로세스로 실행한다."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


@pytest.mark.parametrize("week", ["week1", "week2", "week3", "week4"])
def test_week_suite_passes(week):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=HERE / week,
                       capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    assert r.returncode == 0, r.stdout[-3000:]
    print(week, re.findall(r"\d+ passed", r.stdout))
