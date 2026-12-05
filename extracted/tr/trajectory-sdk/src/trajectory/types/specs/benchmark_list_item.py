# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from datetime import datetime

from trajectory._models import BaseModel
from trajectory.types.benchmark_type import BenchmarkType


class BenchmarkListItem(BaseModel):
  bench_id: str

  benchmark_type: BenchmarkType = "generative"

  agent_id: str | None = None

  organization_id: str

  name: str

  description: str = ""

  visibility: str = "private"

  created_by: str | None = None
  """Who created this benchmark: an email, or `api-key:<name>` for an API key."""

  created_at: datetime

  updated_at: datetime

  eval_run_count: int = 0

  copied_from_public_spec: bool = False
  """Whether this spec was copied from the Public specs catalog."""
