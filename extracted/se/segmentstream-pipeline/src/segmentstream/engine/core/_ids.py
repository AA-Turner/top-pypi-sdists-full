"""Identifiers shared by the planner and the run state machine."""

from __future__ import annotations

from dataclasses import dataclass

# An asset key as the manifest spells it, for example ``"bronze/ad_costs"``.
type AssetKey = str
# A step id, unique within a plan; see ``_plan.step_id``.
type StepId = str
# The run id the service generated (a UUID string); the core only hashes it.
type RunId = str


@dataclass(frozen=True, slots=True, order=True)
class AttemptId:
    """One attempt of one step. Attempts are numbered from 1."""

    step: StepId
    attempt: int

    def __str__(self) -> str:
        return f"{self.step}#{self.attempt}"
