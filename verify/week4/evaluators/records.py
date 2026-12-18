# evaluators/records.py
from dataclasses import dataclass, asdict
from datetime import datetime

@dataclass
class ResultRecord:
    run_id: str
    case_id: str
    eval_type: str          # llm / rag / agent
    metric: str
    score: float | None     # 0~1, 측정 불가면 None
    threshold: float
    passed: bool | None     # 측정 불가면 None
    reason: str = ""
    model: str = ""
    prompt_version: str = ""
    judge_model: str = ""
    created_at: str = ""

    def __post_init__(self):
        self.created_at = self.created_at or datetime.now().isoformat(timespec="seconds")

    def to_dict(self): return asdict(self)
