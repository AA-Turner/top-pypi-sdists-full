# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Literal, TypeAlias

from trajectory._base_client import SyncPage
from trajectory._models import BaseModel

TrajectoryStatus: TypeAlias = Literal[
  "in_progress", "cancelling", "finalizing", "completed", "aborted"
]
"""Normalized trajectory status: the status column, falling back to ingestion_state."""


class TrainingStepTrajectory(BaseModel):
  task_preview: str | None = None
  """Preview of the task's first user prompt, when recorded."""

  trajectory_id: str
  """Trajectory identifier."""

  uid: str | None
  """Rollout group key: rollouts of one task share a uid."""

  trajectory_idx: int | None
  """Position of this rollout within its group."""

  status: TrajectoryStatus | None
  """
    Normalized status: the status column, falling back to ingestion_state; null when neither
    holds a known status.
    """

  reward: float | None
  """Reward assigned to the trajectory, or null until finished."""

  turns: int | None
  """
    Agent turns (num_steps); a turn is an agent step inside a trajectory, distinct from a
    training step.
    """

  tokens_generated: int | None
  """Generated tokens (total_token_count)."""

  termination_reason: str
  """Upper-case TerminationReason name; NONE when unset."""

  tool_failure_count: int
  """Tool failures recorded on the trajectory; 0 when null."""

  tool_failures_exec: int
  """Tool calls that ran and failed (attributes.metrics.num_tool_failures_exec)."""

  tool_failures_parse: int
  """Malformed tool calls (attributes.metrics.num_tool_failures_parse)."""

  tool_failures_unk: int
  """Tool calls with no response and no error (attributes.metrics.num_tool_failures_unk)."""

  training_step: int | None
  """Optimizer step that consumed this rollout; null when not yet trained on."""

  training_loss_mean: float | None = None
  """
    Mean loss over the trajectory's supervised tokens when it was trained on or scored
    (attributes.metrics.training_loss_mean); null when not recorded.
    """

  training_token_count: int | None = None
  """
    Supervised tokens behind training_loss_mean (attributes.metrics.training_token_count);
    null when not recorded.
    """

  task_id: str | None
  """Benchmark task identifier, when one was recorded."""

  rejection_reason: str | None
  """
    Why training skipped this rollout's group without learning from it: all_pass, all_fail,
    or no_variance. Reported only for selection=trained; null when trained or still batched.
    """

  group_outcome: Literal["incomplete", "mixed", "all_success", "all_failed"]
  """
    Reward pattern of this rollout's group: incomplete until every rollout has finished with
    a reward; then all_success (every reward >= 1), all_failed (every reward <= 0), or
    mixed. Skipped training batches use the trainer's group decision and ignore unscored
    rollouts.
    """

  group_no_signal: bool
  """
    True when every finished reward in the group is identical, so GRPO advantages are zero
    and the group contributes no gradient whether or not the trainer consumed it. Skipped
    training batches ignore unscored rollouts; no_variance is authoritative.
    """


class TrainingStepTrajectoriesResponse(SyncPage[TrainingStepTrajectory]):
  training_run_id: str
  """Training run whose step rollouts are returned."""

  step: int
  """Training step whose rollouts are returned."""

  items: list[TrainingStepTrajectory]
  """
    Page of the training step's rollouts. Without a sort they are ordered by uid then
    trajectory_idx; sort=errors puts ERROR terminations then most tool failures first, and
    sort=mixed|success|failed puts groups with that outcome first.
    """

  next_cursor: str | None = None
  """Cursor for the next page, or null if none."""

  has_more: bool
  """True if more rollouts remain beyond this page."""
