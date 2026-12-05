# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from trajectory._models import BaseModel
from trajectory.types.task_split import TaskSplit


class DatasetMember(BaseModel):
  trajectory_id: str
  """The member trajectory's ID; members are named by it."""

  split: TaskSplit
  """`train` trajectories are trained on; `test` trajectories are scored, as in RL."""

  source_type: str
  """Kind of source the trajectory was added from."""

  source_id: str
  """Identifier of the source the trajectory was added from."""

  reward: float
  """The attempt's reward when it was added."""

  task_id: str | None = None
  """The spec task the trajectory attempted, when it has one."""

  status: str | None = None
  """The trajectory's recorded status."""

  termination_reason: str | None = None
  """Why the trajectory ended, as its run recorded it."""
