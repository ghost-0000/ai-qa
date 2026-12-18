# analyzers/trace_collector.py
import time

def collect_trace(graph, inputs: dict, config: dict | None = None) -> dict:
    """stream_mode="updates": 노드가 끝날 때마다 {노드이름: 변경된 State}를 받는다."""
    config = {"recursion_limit": 25, **(config or {})}     # 무한 루프 방지 안전망
    trace = {"steps": [], "error": None, "duration_sec": None}
    start = time.time()
    try:
        for chunk in graph.stream(inputs, config=config, stream_mode="updates"):
            for node, update in chunk.items():
                trace["steps"].append({"node": node, "update": update or {},
                                       "ts": round(time.time() - start, 3)})
    except Exception as e:                  # 실행 중 예외도 Trace에 남긴다
        trace["error"] = f"{type(e).__name__}: {e}"
    trace["duration_sec"] = round(time.time() - start, 3)
    return trace

def node_path(trace: dict) -> list[str]:
    return [s["node"] for s in trace["steps"]]
