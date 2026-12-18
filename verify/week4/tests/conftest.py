import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

W4 = Path(__file__).resolve().parents[1]
CONFIG = W4 / "config/evaluation_config.yaml"


class Proj:
    """tmp 폴더를 cwd로 쓰는 가짜 프로젝트. main.py / compare.py를 별도 프로세스로 돌려 종료 코드를 확인한다."""

    def __init__(self, tmp: Path):
        self.cwd = tmp
        cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
        for t in ("llm", "rag", "agent"):
            cfg["datasets"][t] = str(tmp / "datasets" / f"{t}_dataset.jsonl")
        (tmp / "datasets").mkdir()
        self.config = tmp / "cfg.yaml"
        self.config.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")

    def write_dataset(self, eval_type: str, cases: list, raw_lines: list | None = None):
        p = self.cwd / "datasets" / f"{eval_type}_dataset.jsonl"
        lines = raw_lines if raw_lines is not None else [json.dumps(c, ensure_ascii=False) for c in cases]
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _run(self, script: str, *args):
        env = {**os.environ, "PYTHONUTF8": "1"}
        return subprocess.run([sys.executable, str(W4 / script), *map(str, args)], cwd=self.cwd, env=env,
                              capture_output=True, text=True, encoding="utf-8")

    def main(self, *args, script="main.py"):
        return self._run(script, "--config", self.config, *args)

    def compare(self, *args, script="compare.py"):
        return self._run(script, "--config", self.config, *args)

    def result_files(self):
        return sorted((self.cwd / "results").glob("run_*.json"))

    def last_run_json(self):
        files = self.result_files()
        assert len(files) >= 1
        return json.loads(files[-1].read_text(encoding="utf-8"))


@pytest.fixture
def proj(tmp_path):
    return Proj(tmp_path)


def case(id_, scores, **extra):
    """스텁 평가기용 케이스. scores = {metric: score|None}"""
    return {"id": id_, "input": f"입력 {id_}", "fake_scores": scores, **extra}
