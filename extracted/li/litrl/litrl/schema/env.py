from __future__ import annotations

from pydantic import ConfigDict, PositiveInt
from pydantic.dataclasses import dataclass as pydantic_dataclass

from litrl.env.typing import GymId, PettingZooId
from litrl.schema.agent import OpponentSchema


@pydantic_dataclass(frozen=True, kw_only=True, config=ConfigDict(extra="forbid"))
class EnvSchema:
    id: GymId | PettingZooId  # noqa: A003
    opponent: OpponentSchema | None  # the other player of a two-player env while training
    val_opponent: OpponentSchema | None  # the other player of a two-player env while validating
    # An Atari game is truncated at this many steps in a row without a reward; None never truncates it for that.
    max_steps_without_reward: PositiveInt | None
    life_loss_reward: float | None  # added to the reward of a training step that loses a life of an Atari game
