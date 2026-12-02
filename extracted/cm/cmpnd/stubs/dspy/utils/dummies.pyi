"""Stubs for dspy.utils.dummies.DummyLM, the scripted LM the load rigs drive DSPy with."""

from typing import Any

from dspy import LM, Adapter

class DummyLM(LM):
    history: list[dict[str, Any]]
    def __init__(
        self,
        answers: list[dict[str, Any]] | dict[str, dict[str, Any]],
        follow_examples: bool = ...,
        reasoning: bool = ...,
        adapter: Adapter | None = ...,
    ) -> None: ...
