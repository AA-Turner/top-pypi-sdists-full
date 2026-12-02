"""The callback never reads ``module.forward`` the way DSPy warns about.

DSPy 3.4 logs "Calling module.forward(...) on X directly is discouraged" from
``Module.__getattribute__`` whenever code outside ``__call__`` reads
``forward``. On a hosted run that warning lands in the kernel's stderr, which
serve appends to every error, so an instrumented program must log no more
than the same program uninstrumented.
"""

from __future__ import annotations

import logging
from types import MethodType

import dspy
import pytest
from dspy.utils.dummies import DummyLM

from cmpnd import helpers
from cmpnd.configuration import configure
from cmpnd.context import clear_context
from tests import _traced_run

_DISCOURAGED = "directly is discouraged"


class _Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())

    def discouraged(self) -> list[str]:
        return [m for m in self.messages if _DISCOURAGED in m]


@pytest.fixture
def dspy_warnings():
    """Every warning DSPy logs. DSPy's logger does not propagate, so caplog misses it."""
    records = _Records()
    logger = logging.getLogger("dspy")
    logger.addHandler(records)
    try:
        yield records
    finally:
        logger.removeHandler(records)


@pytest.fixture(autouse=True)
def _configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration

    cmpnd.configuration._config = None


class Inner(dspy.Module):
    def __init__(self):
        super().__init__()
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question: str):
        return self.predict(question=question)


class Outer(dspy.Module):
    def __init__(self):
        super().__init__()
        self.inner = Inner()

    def forward(self, question: str):
        return self.inner(question=question)


def test_instrumented_module_calls_log_no_forward_warning(dspy_warnings: _Records):
    _traced_run.run(
        Outer(),
        DummyLM([{"answer": "Paris"}]),
        dspy.ChatAdapter(),
        question="What is the capital of France?",
    )
    assert dspy_warnings.discouraged() == []


def test_wrapper_check_reads_no_forward_through_dspy(dspy_warnings: _Records):
    assert helpers.is_gepa_bootstrap_wrapper(Inner()) is False
    assert dspy_warnings.discouraged() == []


def test_wrapper_check_still_detects_the_bootstrap_patch(dspy_warnings: _Records):
    program = Inner()
    original = object.__getattribute__(program, "forward")

    def patched_forward(self, **kwargs):
        return original(**kwargs), []

    patched_forward.__module__ = "dspy.teleprompt.bootstrap_trace"
    program.forward = MethodType(patched_forward, program)

    assert helpers.is_gepa_bootstrap_wrapper(program) is True
    assert dspy_warnings.discouraged() == []


def test_wrapper_check_ignores_objects_without_forward():
    assert helpers.is_gepa_bootstrap_wrapper(object()) is False
