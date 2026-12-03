# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from trajectory._models import BaseModel


class ApertureRewardPoint(BaseModel):
  step: int

  avg_reward: float
  """Mean over reward_count rollouts; zero is a placeholder when reward_count is zero."""

  trajectory_count: int
  """All rollout rows, including excluded and pending rows; not the reward denominator."""

  pending_count: int

  reward_count: int
  """Rollouts contributing to avg_reward; use this count to weight step means."""
