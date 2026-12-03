# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Literal, Required, TypedDict

from trajectory._types import SequenceNotStr


class TasksSetSplitParams(TypedDict, total=False):
  task_ids: Required[SequenceNotStr[str]]
  """
  IDs of the spec's tasks to move; each must be a task of the spec. List them with
  listSpecTasks.
  """
  split: Required[Literal["train", "test"]]
  """
  The split the tasks join: `train` or `test`.
  """
