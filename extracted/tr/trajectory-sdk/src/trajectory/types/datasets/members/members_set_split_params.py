# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Literal, Required, TypedDict

from trajectory._types import SequenceNotStr


class MembersSetSplitParams(TypedDict, total=False):
  trajectory_ids: Required[SequenceNotStr[str]]
  """
  Trajectory IDs of the dataset's members to move; each must already be a member. List them with
  listDatasetMembers.
  """
  split: Required[Literal["train", "test"]]
  """
  The split the members join: `train` or `test`.
  """
