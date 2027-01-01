from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Generic

from litrl.env.typing import ActType, AgentID, EnvType, MaskedObs, MaskShape, MultiAgentEnv, ObsShape

if TYPE_CHECKING:
    import numpy as np


class Agent(ABC, Generic[EnvType, ActType]):
    @abstractmethod
    def get_action(self, env: EnvType) -> ActType:
        raise NotImplementedError

    def on_step(self, env: EnvType, action: ActType) -> None:
        """Hear that `action` was just played on `env`, by this agent or by another player."""

    def on_reset(self, env: EnvType) -> None:
        """Hear that `env` was just reset for a new game."""

    def __str__(self) -> str:
        return self.__class__.__name__


class RandomMultiAgent(
    Agent[MultiAgentEnv[MaskedObs[ObsShape, MaskShape], ActType, AgentID], ActType],
    Generic[ActType, ObsShape, MaskShape, AgentID],
):
    def __init__(self, np_random: np.random.Generator) -> None:
        self._np_random = np_random

    def get_action(
        self,
        env: MultiAgentEnv[MaskedObs[ObsShape, MaskShape], ActType, AgentID],
    ) -> ActType:
        legal_actions = env.legal_actions()
        # The index is the draw `Generator.choice` makes for a list of this length: same move, same generator state.
        return legal_actions[self._np_random.integers(len(legal_actions))]
