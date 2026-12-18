import os
import subprocess
import sys
import re
from pathlib import Path

import pytest

WEEK = Path(__file__).resolve().parents[1]          # verify/week2
STUBS = WEEK.parent / "stubs"
ORIGINAL = WEEK / "datasets" / "llm_dataset.jsonl"


class PipelineRun:
    """tmp 폴더를 cwd로 삼아 pytest를 별도 프로세스로 돌린다(결과 JSON이 tmp/results에 생긴다)."""

    def __init__(self, tmp_path: Path):
        self.cwd = tmp_path

    def prepare(self, rows=None):
        ds = self.cwd / "datasets"
        ds.mkdir(exist_ok=True)
        text = ORIGINAL.read_text(encoding="utf-8")
        if rows is not None:
            import json
            text = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n"
        (ds / "llm_dataset.jsonl").write_text(text, encoding="utf-8")
        (self.cwd / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")

    def run(self, test_file: Path, *args, mode="ok"):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(WEEK), str(STUBS)]),
                   AIQA_FAKE_MODE=mode, AIQA_ORIGINAL_DATASET=str(ORIGINAL), PYTHONUTF8="1")
        cmd = [sys.executable, "-m", "pytest", str(test_file), "-q", "-c", str(self.cwd / "pytest.ini"),
               "--rootdir", str(self.cwd), *args]
        return subprocess.run(cmd, cwd=self.cwd, env=env, capture_output=True, text=True, encoding="utf-8")

    def results(self):
        import json
        files = sorted((self.cwd / "results").glob("llm_eval_*.json"))
        assert len(files) == 1, files
        return json.loads(files[0].read_text(encoding="utf-8"))


def summary_counts(out: str) -> dict:
    return {k: int(n) for n, k in re.findall(r"(\d+) (passed|failed|error|errors|deselected)", out)}


@pytest.fixture
def pipeline(tmp_path):
    p = PipelineRun(tmp_path)
    p.prepare()
    return p
