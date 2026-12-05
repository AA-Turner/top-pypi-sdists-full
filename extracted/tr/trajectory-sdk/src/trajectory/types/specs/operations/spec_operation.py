# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from datetime import datetime
from typing import Literal

from trajectory._models import BaseModel


class SpecCopyProgress(BaseModel):
  copied_tasks: int
  """Tasks fully committed by the current copy attempt."""

  total_tasks: int
  """Live tasks in the source public spec version."""


class SpecOperation(BaseModel):
  operation_id: str
  """ID to poll with getSpecOperation."""

  kind: Literal["update_split", "public_copy"]
  """`update_split` makes a new version with tasks moved; `public_copy` copies a public spec."""

  status: Literal["queued", "running", "succeeded", "failed"]

  spec_id: str | None
  """The spec the operation made, readable with getSpec; null until it succeeds."""

  error: str | None
  """Why the operation failed; null otherwise."""

  created_at: datetime

  completed_at: datetime | None

  copy_progress: SpecCopyProgress | None = None
  """Task counts once a public copy attempt starts."""

  copy_cancellation_status: Literal["cancelling", "cancelled"] | None = None
  """Whether cancellation is cleaning up or has finished."""
