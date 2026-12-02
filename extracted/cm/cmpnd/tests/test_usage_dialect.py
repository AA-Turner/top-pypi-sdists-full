"""An LM span names the wire protocol DSPy ran the call on.

DSPy 3.5's ``dspy.LM`` defaults to ``model_type="auto"`` and selects the API family from
the route lm15 resolves, so ``dspy.LM("openai/...")`` runs on OpenAI's Responses API. The
usage DSPy records is shaped like Chat Completions on every route, so only the family DSPy
selected says which protocol ran. An LM on a custom engine states the family its engine
speaks.
"""

from __future__ import annotations

import inspect
from typing import Any

import pytest

from cmpnd.callback import _usage_dialect

dspy = pytest.importorskip("dspy")

pytestmark = pytest.mark.skipif(
    "engine" not in inspect.signature(dspy.BaseLM.__init__).parameters,
    reason="this DSPy has no engines and no model_type='auto'",
)

_USAGE = {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15}


class _Engine:
    """A custom engine that states the family it speaks, as the hosted worker's does."""

    def __init__(self, model_type: str) -> None:
        self.model_type = model_type

    def complete(self, request: Any) -> Any:
        raise AssertionError("never called")


@pytest.mark.parametrize(
    ("lm", "dialect"),
    [
        (lambda: dspy.LM("openai/gpt-6.1-sol"), "responses"),
        (lambda: dspy.LM("openai/gpt-6.1-sol", model_type="chat"), "chat_completions"),
        (lambda: dspy.LM("openai/gpt-6.1-sol", model_type="responses"), "responses"),
        (lambda: dspy.LM("fireworks_ai/accounts/fireworks/models/gpt-oss-120b"), "chat_completions"),
    ],
    ids=["auto-on-responses", "stated-chat", "stated-responses", "auto-on-chat"],
)
def test_a_dspy_lm_records_the_family_dspy_selects(lm: Any, dialect: str) -> None:
    assert _usage_dialect(lm(), _USAGE) == dialect


@pytest.mark.parametrize(("family", "dialect"), [("responses", "responses"), ("chat", "chat_completions")])
def test_an_auto_lm_on_a_custom_engine_records_the_family_its_engine_speaks(family: str, dialect: str) -> None:
    lm = dspy.BaseLM("openai/gpt-6.1-sol", model_type="auto", engine=_Engine(family))
    assert _usage_dialect(lm, _USAGE) == dialect
