from typing import Any

import torch

from litrl.algo.mcts.rollout import EvaluationStrategy
from litrl.algo.mcts.selection import PriorStrategy
from litrl.algo.mcts.typing import MultiAgentMctsEnv
from litrl.common.observation import process_obs
from litrl.env.typing import MultiAgentEnv
from litrl.model.expert_iteration.actor import Actor
from litrl.model.expert_iteration.critic import Critic


class ExpertIterationEvaluator(EvaluationStrategy):
    def __init__(self, critic: Critic) -> None:
        self.critic = critic

    def evaluate(self, env: MultiAgentEnv[Any, Any, Any], as_player: str) -> float:
        if env.terminations[env.agent_selection] or env.truncations[env.agent_selection]:
            reward = env._cumulative_rewards[env.agent_selection]  # noqa: SLF001
        else:
            x = process_obs(env.observe(env.agent_selection)["observation"], self.critic.device)
            reward = self.critic.forward(x).item()
        # Both the game's reward and the critic's prediction are for the player about to move.
        if env.unwrapped.agent_selection != as_player:
            reward = -reward
        return reward


class ActorPrior(PriorStrategy):
    """The actor's probability of each legal move, evened out by a temperature above 1 and sharpened below 1."""

    def __init__(self, actor: Actor, temperature: float) -> None:
        self.actor = actor
        self.temperature = temperature

    def priors(self, env: MultiAgentMctsEnv) -> dict[int, float]:
        obs = env.observe(env.agent_selection)
        legal = torch.tensor(obs["action_mask"], dtype=torch.bool)
        logits = self.actor.forward(process_obs(obs["observation"], self.actor.device)).flatten().cpu()
        probabilities = torch.softmax((logits / self.temperature).masked_fill(~legal, -float("inf")), dim=0)
        return {action: float(probabilities[action]) for action in env.legal_actions()}
