"""A small realistic program on a free LM, for driving the SDK's trace sender.

A classifier that states its reasoning, a tool step that forks and execs a subprocess (the
pattern that crashed macOS children of a multi-threaded parent), and a Predict that
writes the reply. ``PAYLOAD_KB`` sizes the tool's output, so spans can be large.
"""

from __future__ import annotations

import os
import subprocess
from typing import Any

import dspy

# DSPy's types are partial: it exports DummyLM untyped, and types a module's
# signature parameter by its base's.
from dspy.utils import DummyLM  # pyright: ignore[reportAttributeAccessIssue]

import cmpnd

PAYLOAD_KB = int(os.environ.get("PAYLOAD_KB", "4"))


class FreeLM(DummyLM):  # pyright: ignore[reportUntypedBaseClass]
    """A DummyLM that never runs out. It answers by what the last message holds: the
    reply step's prompt carries the looked-up context, the classifier's does not."""

    def __init__(self) -> None:
        super().__init__(
            {
                "context": {"reply": "We are sorry. A refund is on its way."},
                "ticket": {"reasoning": "Classify, look up, reply.", "category": "billing", "urgency": "high"},
            }
        )


def lookup(ticket: str) -> str:
    out = subprocess.run(["/bin/echo", ticket[:40]], capture_output=True, text=True, check=True).stdout
    return (out.strip() + " ") * (PAYLOAD_KB * 1024 // (len(out) + 1) + 1)


@cmpnd.program("SenderHarnessTriage")
class SupportTriage(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        # A field of its own rather than ChainOfThought's, which DSPy releases name differently.
        self.classify = dspy.Predict("ticket -> reasoning, category, urgency")  # pyright: ignore[reportArgumentType]
        self.answer = dspy.Predict("ticket, category, context -> reply")  # pyright: ignore[reportArgumentType]

    def forward(self, ticket: str) -> Any:
        classified = self.classify(ticket=ticket)
        return self.answer(ticket=ticket, category=classified.category, context=lookup(ticket))


def build() -> Any:
    return SupportTriage(lm=FreeLM())


def client(batch: str, scenario: str, **kwargs: Any) -> cmpnd.Client:
    """A client whose traces carry the batch and scenario labels ``verify`` counts by."""
    return cmpnd.Client(
        project_tags="sender-harness",
        labels={"harness.batch": batch, "harness.scenario": scenario},
        **kwargs,
    )
