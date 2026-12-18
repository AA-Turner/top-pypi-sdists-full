"""An LM a hosted optimization call builds on the laptop, and the ``model_type`` it runs with.

The kernel reads ``model_type`` off the LM values the program and an optimize file build,
and runs each binding on the wire DSPy selects for it. A ``reflection_lm=`` that states a
``model_type`` other than DSPy's default carries it as ``config["reflection_model_type"]``,
and the kernel builds the reflection model with it. An ``lms=`` entry carries only its model and sampling, so a
``model_type`` other than DSPy's default is refused there rather than dropped.
"""

from __future__ import annotations

import inspect

import dspy
import pytest

from cmpnd import optimization
from cmpnd.lm_configuration import HostedLM

_DEFAULT = inspect.signature(dspy.LM.__init__).parameters["model_type"].default
_OTHER = "chat" if _DEFAULT != "chat" else "responses"


def _reflection(reflection_lm, **config):
    optimization._reflection_config(config, reflection_lm)
    return config


def test_a_reflection_lm_carries_the_model_type_it_states():
    """`openai/deepseek-4.1-flash` behind a chat-only gateway runs hosted on Chat
    Completions only when the run carries `chat`, because DSPy 3.5's auto picks Responses."""
    config = _reflection(dspy.LM("openai/deepseek-4.1-flash", model_type=_OTHER))
    assert config["reflection_model"] == "openai/deepseek-4.1-flash"
    assert config["reflection_model_type"] == _OTHER


def test_a_wrapped_reflection_lm_carries_the_model_type_of_the_lm_it_wraps():
    config = _reflection(HostedLM(dspy.LM("openai/gpt-6.1-sol", model_type=_OTHER)))
    assert config["reflection_model_type"] == _OTHER


def test_a_reflection_lm_on_dspys_default_or_a_model_name_carries_none():
    """The default states nothing, so reflection follows the kernel line's default, as the
    run's own LM does, even when this DSPy's default differs from the line's."""
    assert "reflection_model_type" not in _reflection("openai/gpt-6.1-sol")
    assert "reflection_model_type" not in _reflection(dspy.LM("openai/gpt-6.1-sol"))
    assert "reflection_model_type" not in _reflection(dspy.LM("openai/gpt-6.1-sol", model_type=_DEFAULT))


def test_a_reflection_lm_on_text_completions_is_refused():
    with pytest.raises(ValueError, match="model_type='text'"):
        _reflection(dspy.LM("openai/gpt-6.1-sol", model_type="text"))


def test_a_model_type_in_config_beside_an_lm_is_refused_as_two_answers():
    with pytest.raises(ValueError, match="two answers"):
        _reflection(dspy.LM("openai/gpt-6.1-sol", model_type=_OTHER), reflection_model_type="responses")


def test_an_lms_entry_stating_another_model_type_is_refused():
    config: dict = {}
    with pytest.raises(ValueError, match=r"lms\['critic'\]"):
        optimization._lms_config(config, {"critic": dspy.LM("openai/gpt-6.1-sol", model_type=_OTHER)})
