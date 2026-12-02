"""An LM a hosted optimization call builds on the laptop runs on the kernel line's default
wire, so a ``model_type`` other than DSPy's default is refused there.

The kernel reads ``model_type`` off the LM values the program and an optimize file build,
and runs each binding on the wire DSPy selects for it. A ``reflection_lm=`` or ``lms=``
entry is built on the laptop, and its binding carries only the model and sampling, so a
``model_type`` stated on it would be dropped. The SDK refuses it rather than run the LM on
another wire than the one the caller asked for.
"""

from __future__ import annotations

import inspect

import dspy
import pytest

from cmpnd import optimization
from cmpnd.lm_configuration import HostedLM

_DEFAULT = inspect.signature(dspy.LM.__init__).parameters["model_type"].default
_OTHER = "chat" if _DEFAULT != "chat" else "responses"


def _reflection(reflection_lm):
    config: dict = {}
    optimization._reflection_config(config, reflection_lm)
    return config


def test_a_reflection_lm_on_dspys_default_wire_passes():
    config = _reflection(dspy.LM("openai/gpt-6.1-sol"))
    assert config["reflection_model"] == "openai/gpt-6.1-sol"


def test_a_reflection_lm_stating_another_model_type_is_refused_naming_where_to_state_it():
    with pytest.raises(ValueError) as refused:
        _reflection(dspy.LM("openai/gpt-6.1-sol", model_type=_OTHER))
    message = str(refused.value)
    assert "reflection_lm" in message
    assert f"model_type={_OTHER!r}" in message
    assert "optimize file" in message


def test_a_wrapped_reflection_lm_is_refused_too():
    with pytest.raises(ValueError, match="model_type"):
        _reflection(HostedLM(dspy.LM("openai/gpt-6.1-sol", model_type=_OTHER)))


def test_an_lms_entry_stating_another_model_type_is_refused():
    config: dict = {}
    with pytest.raises(ValueError, match=r"lms\['critic'\]"):
        optimization._lms_config(config, {"critic": dspy.LM("openai/gpt-6.1-sol", model_type=_OTHER)})
