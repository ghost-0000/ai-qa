"""Day 18 실습 3번: 테스트를 일부러 깨뜨려(재시도 제거) 실패를 잡는지 확인한다.
my_agent를 tmp로 복사해 MAX_RETRIES를 바꾸고 별도 프로세스로 pytest를 돌린다(-p no:cacheprovider로 캐시 영향 제거)."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WEEK = Path(__file__).resolve().parents[1]
TEST_FILES = ["tests/test_agent_exceptions.py", "tests/test_day18_exceptions_extra.py", "tests/conftest.py"]


def run_mutant(tmp_path: Path, old: str, new: str):
    root = tmp_path / "w3"
    shutil.copytree(WEEK / "my_agent", root / "my_agent", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(WEEK / "analyzers", root / "analyzers", ignore=shutil.ignore_patterns("__pycache__"))
    (root / "tests").mkdir()
    for f in TEST_FILES:
        shutil.copy(WEEK / f, root / f)
    agent = root / "my_agent/agent.py"
    src = agent.read_text(encoding="utf-8")
    assert old in src
    agent.write_text(src.replace(old, new), encoding="utf-8")
    (root / "pytest.ini").write_text(f"[pytest]\npythonpath = {root}\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-rf",
                        "-c", str(root / "pytest.ini")], cwd=root, capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    failed = sorted(re.findall(r"^FAILED tests/(\S+?)(?: - |$)", r.stdout, re.M))
    return r, failed


def test_baseline_mutant_free_run_is_green(tmp_path):
    r, failed = run_mutant(tmp_path, "MAX_RETRIES = 2", "MAX_RETRIES = 2")
    assert failed == [] and r.returncode == 0, r.stdout


def test_removing_retries_is_caught(tmp_path):
    r, failed = run_mutant(tmp_path, "MAX_RETRIES = 2", "MAX_RETRIES = 0")
    # 학습자료 그대로의 persistent 테스트는 '<=' 상한만 보므로 통과해 버린다 -> 엄격한 버전(exact)이 잡는다.
    assert failed == ["test_agent_exceptions.py::test_llm_transient_failure_is_retried",
                      "test_day18_exceptions_extra.py::test_1_transient_failure_exact_two_calls",
                      "test_day18_exceptions_extra.py::test_2_persistent_failure_exact_call_count"], r.stdout
    assert r.returncode == 1


def test_excess_retries_are_caught_only_by_the_upper_bound_assertions(tmp_path):
    r, failed = run_mutant(tmp_path, "MAX_RETRIES = 2", "MAX_RETRIES = 5")
    assert failed == ["test_agent_exceptions.py::test_llm_persistent_failure_stops_safely",
                      "test_day18_exceptions_extra.py::test_2_persistent_failure_exact_call_count"], r.stdout
