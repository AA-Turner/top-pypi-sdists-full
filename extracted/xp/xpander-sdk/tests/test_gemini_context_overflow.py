"""Gemini context-overflow detection, including agno's opaque ClientResponse wrapper."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agno.exceptions import ModelProviderError

from xpander_sdk.core.context_optimizer import context_optimizer as co
from xpander_sdk.core.context_optimizer.context_optimizer import (
    XPanderContextOptimizer,
    _is_context_overflow_error,
    _parse_provider_max_tokens,
)
from xpander_sdk.core.context_optimizer.error_patterns import readable_error_message

GEMINI_OVERFLOW = (
    "The input token count exceeds the maximum number of tokens allowed 1048576."
)
OPAQUE = (
    "<bound method ClientResponse.text of <ClientResponse(https://generativelanguage"
    ".googleapis.com/v1beta/models/gemini-3.7-flash:streamGenerateContent?alt=sse) "
    "[400 Bad Request]> <CIMultiDictProxy('Content-Length': '165')>>"
)


class _GenaiClientError(Exception):
    """Shape of google.genai.errors.ClientError: readable ``message`` attribute."""

    def __init__(self, message: str):
        self.message = message
        self.code = 400
        super().__init__(
            f"400 INVALID_ARGUMENT. {{'error': {{'message': '{message}'}}}}"
        )


def _agno_wrapped(cause_message: str) -> ModelProviderError:
    """What agno's Gemini adapter raises: the repr as message, the genai error as cause."""
    try:
        try:
            raise _GenaiClientError(cause_message)
        except _GenaiClientError as e:
            raise ModelProviderError(message=OPAQUE, status_code=400) from e
    except ModelProviderError as wrapped:
        return wrapped


@pytest.mark.parametrize(
    "exc,expected",
    [
        (Exception(GEMINI_OVERFLOW), True),
        (_agno_wrapped(GEMINI_OVERFLOW), True),
        (Exception("prompt is too long: 6432565 tokens > 1000000 maximum"), True),
        (Exception(OPAQUE), False),
        (_agno_wrapped("Request contains an invalid argument."), False),
    ],
)
def test_overflow_detection_table(exc, expected):
    assert _is_context_overflow_error(exc) is expected


@pytest.mark.parametrize(
    "exc,expected",
    [
        (Exception(GEMINI_OVERFLOW), 1048576),
        (_agno_wrapped(GEMINI_OVERFLOW), 1048576),
        (Exception("prompt is too long: 6432565 tokens > 1000000 maximum"), 1000000),
        (Exception(OPAQUE), None),
    ],
)
def test_provider_max_tokens_table(exc, expected):
    assert _parse_provider_max_tokens(exc) == expected


def test_readable_message_skips_object_repr():
    assert readable_error_message(_agno_wrapped(GEMINI_OVERFLOW)) == GEMINI_OVERFLOW
    assert readable_error_message(Exception("plain")) == "plain"
    assert readable_error_message(Exception(OPAQUE)) == OPAQUE


def test_cause_chain_walk_is_cycle_safe():
    a, b = Exception(OPAQUE), Exception(OPAQUE)
    a.__cause__, b.__cause__ = b, a
    assert _is_context_overflow_error(a) is False


@pytest.mark.asyncio
async def test_layer_2_wrapped_gemini_overflow_falls_back_to_chunked():
    opt = XPanderContextOptimizer(
        context_window=200_000,
        reserved_for_output=20_000,
        buffer_tokens=13_000,
        chunked_compact_threshold=100_000,
        max_chunked_recursion_depth=3,
    )
    opt._publish_compaction_start = AsyncMock(return_value=None)
    opt._publish_compaction_end = AsyncMock(return_value=None)
    opt._publish_compaction_error = AsyncMock(return_value=None)
    opt._estimate_tokens = MagicMock(return_value=10_000)
    opt.model = MagicMock(id="gemini-3.7-flash")
    opt.model.get_provider = lambda: "Google"

    calls = {"n": 0}

    async def fake_call(system_prompt, user_prompt, run_metrics=None, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise _agno_wrapped(GEMINI_OVERFLOW)
        return f"digest-{calls['n']}", 5, 3

    with (
        patch.object(co, "get_model", side_effect=lambda m: m),
        patch.object(opt, "_run_llm_compaction_call", side_effect=fake_call),
    ):
        from agno.models.message import Message

        messages = [
            Message(role="system", content="sys"),
            Message(role="user", content="u0"),
            Message(role="assistant", content="a0"),
        ]
        await opt.layer_2_auto_compact(messages=messages, trigger="auto")

    assert any("<session_resume>" in str(m.content) for m in messages)
    assert opt._auto_compact_consecutive_failures == 0
    opt._publish_compaction_error.assert_not_awaited()
    assert opt._provider_max_tokens == 1048576
    assert calls["n"] >= 3


def test_raising_message_property_does_not_escape():
    class _Weird(Exception):
        @property
        def message(self):
            raise ValueError("boom")

    assert _is_context_overflow_error(_Weird(GEMINI_OVERFLOW)) is True
    assert _is_context_overflow_error(_Weird("other")) is False
