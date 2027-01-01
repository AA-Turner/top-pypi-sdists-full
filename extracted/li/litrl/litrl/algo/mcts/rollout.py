from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from litrl.algo.mcts.typing import MctsActionType
    from litrl.common.agent import Agent
    from litrl.env.typing import MultiAgentEnv


class EvaluationStrategy(ABC):
    @abstractmethod
    def evaluate(self, env: MultiAgentEnv[Any, Any, Any], as_player: str) -> float:
        """Return the outcome for `as_player`, in [-1, 1] (loss, draw, win)."""


class VanillaRollout(EvaluationStrategy):
    def __init__(
        self,
        rollout_agent: Agent[MultiAgentEnv[Any, Any, Any], MctsActionType],
    ) -> None:
        super().__init__()
        self.rollout_agent = rollout_agent

    def evaluate(self, env: MultiAgentEnv[Any, Any, Any], as_player: str) -> float:
        while not (env.terminations[env.agent_selection] or env.truncations[env.agent_selection]):
            action = self.rollout_agent.get_action(env)
            env.step(action)

        reward = env._cumulative_rewards[env.agent_selection]  # noqa: SLF001
        if env.unwrapped.agent_selection != as_player:
            reward = -reward
        return reward
