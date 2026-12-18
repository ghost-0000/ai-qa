"""LangGraph 흉내: stream(stream_mode="updates")로 {노드: 업데이트}를 내보내고 recursion_limit을 지킨다."""


class GraphRecursionError(Exception):
    pass


class ToyGraph:
    def __init__(self, nodes: dict, route, entry: str):
        self.nodes, self.route, self.entry = nodes, route, entry
        self.final_state = None
        self.last_config = None

    def stream(self, inputs: dict, config: dict | None = None, stream_mode: str = "updates"):
        assert stream_mode == "updates"
        self.last_config = config
        limit = (config or {}).get("recursion_limit", 25)
        state, node, steps = dict(inputs), self.entry, 0
        self.final_state = state
        while node is not None:
            if steps >= limit:
                raise GraphRecursionError(f"Recursion limit of {limit} reached without hitting a stop condition")
            update = self.nodes[node](state) or {}
            steps += 1
            for k, v in update.items():
                if k == "messages":
                    state[k] = state.get(k, []) + (v if isinstance(v, list) else [v])
                else:
                    state[k] = v
            yield {node: update}
            node = self.route(state, node)
