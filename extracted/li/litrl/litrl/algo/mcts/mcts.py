from __future__ import annotations

from typing import TYPE_CHECKING

from litrl.algo.mcts.backpropagate import backpropagate
from litrl.algo.mcts.node import ChildNode, Root
from litrl.algo.mcts.select import select_and_step

if TYPE_CHECKING:
    from litrl.algo.mcts.mcts_config import MCTSConfig
    from litrl.algo.mcts.typing import MultiAgentMctsEnv


class MCTS:
    def __init__(
        self,
        env: MultiAgentMctsEnv,
        cfg: MCTSConfig,
    ) -> None:
        self.cfg = cfg
        self.root = Root(env)
        cfg.selection.expand(self.root.env, self.root)

    def simulate(self) -> None:
        temp_env = self.root.env.copy()
        temp_env.render_mode = None
        node = select_and_step(temp_env, self.root, self.cfg.selection)
        _, leaf_reward, terminated, _, _ = temp_env.last()
        won_by_last_move = terminated and leaf_reward < 0
        if won_by_last_move and isinstance(node, ChildNode) and isinstance(node.parent, ChildNode):
            node.parent.parent_edge.refuted = True
        self.cfg.selection.expand(temp_env, node)
        reward = self.cfg.evaluation_strategy.evaluate(
            temp_env,
            self.root.env.unwrapped.agent_selection,
        )
        backpropagate(node, reward, self.root.depth)

    def get_action(self) -> int:
        for _ in range(self.cfg.simulations):
            self.simulate()

        edges = self.root.edges
        return max(edges, key=lambda action: (not edges[action].refuted, edges[action].visits))
