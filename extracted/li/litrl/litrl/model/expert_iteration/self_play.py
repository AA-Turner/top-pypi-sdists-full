from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from litrl.algo.mcts.agent import MCTSAgent
from litrl.env.make import make_multiagent
from litrl.model.expert_iteration.gen_dataset import step_and_record

if TYPE_CHECKING:
    import numpy as np

    from litrl.algo.mcts.mcts_config import MCTSConfig
    from litrl.model.expert_iteration.experience import Experience


@torch.no_grad()
def self_play(cfg: MCTSConfig, *, games: int, np_random: np.random.Generator) -> Experience:
    """Play `games` games of the MCTS of `cfg` against itself and record the statistics of its search on each position.

    Each move is drawn from the visits of the search with `np_random`, so that the games differ.
    """
    agent = MCTSAgent(cfg)
    env = make_multiagent()
    experience_list: list[Experience] = []
    for _ in range(games):
        env.reset()
        agent.on_reset(env)
        done = False
        while not done:
            obs = env.observe(env.agent_selection)
            actions = list(range(len(obs["action_mask"])))
            agent.get_action(env)
            if agent.mcts is None:
                raise ValueError
            stats = agent.mcts.root.get_stats(actions)
            action = int(np_random.choice(actions, p=stats.visit_distribution))
            step_experience, done = step_and_record(agent, env, obs, action, stats)
            experience_list.append(step_experience)
    experience: Experience = torch.stack(experience_list)  # type: ignore[assignment,arg-type]
    return experience
