"""記憶の抜き出し方の指示が mem0 2.x が読む名前で渡り、効かない設定は渡さずに警告すること。"""
from unittest.mock import patch

import pytest

pytest.importorskip("mem0")

from mem0.configs.base import MemoryConfig  # noqa: E402

from agenticstar_platform.memory.semantic import (  # noqa: E402
    SemanticMemoryClient,
    SemanticMemoryConfig,
    SemanticMemoryConfigError,
)

_LLM = {"model": "openai/gpt-4o", "api_key": "k"}
_EMBEDDER = {"model": "openai/text-embedding-3-small", "api_key": "k"}


def _build(**extra):
    with patch("mem0.Memory.from_config") as from_config:
        from_config.return_value.search.return_value = {"results": []}
        client = SemanticMemoryClient(SemanticMemoryConfig.from_dict({"llm": _LLM, "embedder": _EMBEDDER, **extra}))
    return client, from_config.call_args.args[0]


@pytest.mark.parametrize("extra, expected", [({}, None), ({"custom_instructions": "new"}, "new")])
def test_instructions_reach_mem0(extra, expected):
    _, passed = _build(**extra)
    assert set(passed) <= set(MemoryConfig.model_fields)
    assert passed.get("custom_instructions") == expected


@pytest.mark.parametrize("name, value", [
    ("custom_fact_extraction_prompt", 'secret-value. Return {"facts": [...]}'),
    ("custom_update_memory_prompt", "secret-value"),
    ("rerank", {"provider": "cohere", "config": {"api_key": "secret-value"}}),
])
def test_mem0_1x_options_keep_having_no_effect(name, value, caplog):
    client, passed = _build(**{name: value})
    assert set(passed) == {"llm", "embedder"}
    client.search("q", user_id="u")
    assert not client._memory.search.call_args.kwargs.get("rerank")
    assert f"{name} has no effect" in caplog.text
    assert "secret-value" not in caplog.text


def test_missing_provider_library_is_named():
    config = SemanticMemoryConfig.from_dict({"llm": _LLM, "embedder": _EMBEDDER})
    with patch("mem0.Memory.from_config", side_effect=ModuleNotFoundError("No module named 'boto3'", name="boto3")):
        with pytest.raises(SemanticMemoryConfigError, match="boto3"):
            SemanticMemoryClient(config)
