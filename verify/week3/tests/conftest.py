import pytest

from my_agent import llm
from my_agent.agent import build_graph


@pytest.fixture
def real_llm_fn():
    return llm.call_llm          # 패치 전의 원본 함수(Flaky가 감싼다)


@pytest.fixture
def graph():
    return build_graph()


@pytest.fixture
def inputs():
    return {"input": "로그인 요구사항에서 테스트 케이스를 생성해줘"}
