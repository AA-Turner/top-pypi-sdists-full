"""受けない引数を mem0 が送らないこと。litellm と同じく、Azure は名前のどこにあっても見て、分からない名前は利用者が指定する。"""
from unittest.mock import MagicMock

import pytest

from agenticstar_platform.memory.semantic import LLMProviderConfig, convert_llm_to_mem0, mem0_is_reasoning_model

NONE, OLD, NEW = set(), {"temperature", "top_p", "max_tokens"}, {"temperature", "top_p", "max_completion_tokens"}


@pytest.mark.parametrize("model, openai, azure", [
    ("gpt-5", True, True), ("GPT-6-Sol", True, True), ("gpt-6.1-sol", True, True), ("openai/gpt-6-luna", True, True),
    ("o1", True, True), ("o3-mini", True, True), ("o4-mini", True, True), ("gpt-54-prod", True, True),
    ("prod-gpt-5", False, True), ("prodgpt-5", False, True), ("prod-o3mini", False, True), ("cerebras/Cerebras-GPT-6.7B", False, True),
    ("gpt-4o", False, False), ("gpt-35-turbo", False, False), ("prod-gpt-4o", False, False), ("demo1-gpt-4o", False, False),
    ("custom-chat", False, False), ("", False, False),
])
def test_classification(model, openai, azure):
    assert (mem0_is_reasoning_model(model), mem0_is_reasoning_model(model, azure=True)) == (openai, azure)


@pytest.mark.parametrize("model, flag, expected", [
    ("azure/gpt-6-luna", None, NONE), ("azure/gpt-5.4-nano", None, NONE), ("azure/prod-gpt-5", None, NONE), ("azure/gpt-4o", None, OLD),
    ("openai/gpt-6-luna", None, NONE), ("openai/gpt-5", None, NONE), ("openai/gpt-5.6", None, NONE), ("openai/gpt-4o", None, OLD),
    ("openai/gpt-5.4-mini", None, NEW),  # temperature を受けるモデルは上限も残す
    ("azure/my-chat", None, OLD), ("azure/my-chat", True, NONE), ("openai/gpt-5.4-mini", True, NONE), ("azure/gpt-5.4", False, NEW),
])
def test_request_parameters(model, flag, expected):
    factory = pytest.importorskip("mem0.utils.factory").LlmFactory
    converted = convert_llm_to_mem0(LLMProviderConfig.from_dict(dict(
        model=model, api_key="k", base_url="https://llm.example.internal/", api_version="2024-10-21", is_reasoning_model=flag)))
    llm = factory.create(converted["provider"], converted["config"])
    llm.client = MagicMock()
    llm.client.chat.completions.create.return_value.choices = [MagicMock(message=MagicMock(content="{}"))]
    llm.generate_response([{"role": "user", "content": "hi"}])
    sent = llm.client.chat.completions.create.call_args.kwargs
    assert sent["model"] == model.split("/")[-1]
    assert set(sent) & (OLD | NEW) == expected
