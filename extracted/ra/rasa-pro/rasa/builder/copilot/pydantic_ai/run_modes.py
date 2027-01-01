"""Run modes: capabilities that are active only in some runs.

The core finds a run mode among the runtime's capabilities by its members, as it
finds custom event outputs, so a mode needs no extra registration. It decides once per
run which modes are active, and the run context records their names.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from rasa.builder.copilot.pydantic_ai.types import RunHost, RunRequest


@runtime_checkable
class RunMode(Protocol):
    """A capability that is active only in some runs.

    ``mode_name`` names the mode in the run context's active modes.
    ``skips_classifier`` sends an active mode's runs straight to the agent.
    """

    mode_name: str
    skips_classifier: bool

    def is_active(self, request: RunRequest, host: RunHost) -> bool:
        """Return whether this mode is active for one run. Must be cheap and pure."""
        ...


def run_modes_of(capabilities: Sequence[object]) -> tuple[RunMode, ...]:
    """Return the capabilities that are run modes.

    Raises:
        ValueError: Two run modes share a name.
    """
    run_modes = tuple(
        capability for capability in capabilities if isinstance(capability, RunMode)
    )
    names = [run_mode.mode_name for run_mode in run_modes]
    if len(names) != len(set(names)):
        raise ValueError(f"Run modes share a name: {names}.")
    return run_modes


def active_run_modes(
    run_modes: Sequence[RunMode], request: RunRequest, host: RunHost
) -> tuple[RunMode, ...]:
    """Return the run modes that are active for one run."""
    return tuple(
        run_mode for run_mode in run_modes if run_mode.is_active(request, host)
    )
