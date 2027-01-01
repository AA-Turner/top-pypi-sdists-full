from __future__ import annotations

from typing import TYPE_CHECKING

from loguru import logger

from litrl.algo.mcts.mcts import MCTS
from litrl.algo.mcts.typing import MultiAgentMctsEnv
from litrl.common.agent import Agent
from litrl.env.connect_four import ConnectFour

if TYPE_CHECKING:
    from litrl.algo.mcts.mcts_config import MCTSConfig
    from litrl.env.connect_four import FlatBoard


def _board(env: MultiAgentMctsEnv) -> FlatBoard:
    if not isinstance(env, ConnectFour):
        raise NotImplementedError
    return env.board


class MCTSAgent(Agent[MultiAgentMctsEnv, int]):
    def __init__(self, cfg: MCTSConfig) -> None:
        super().__init__()
        self._cfg = cfg
        self.mcts: MCTS | None = None

    def get_action(self, env: MultiAgentMctsEnv) -> int:
        if self.mcts is None or _board(env) != _board(self.mcts.root.env):
            if self.mcts is not None:
                logger.warning(
                    f"The search tree is at another position than the environment (move {self.mcts.root.depth} "
                    f"and move {env.episode_steps}): searching from an empty tree",
                )
            self.mcts = MCTS(env, self._cfg)

        return self.mcts.get_action()

    def __str__(self) -> str:
        return self.__class__.__name__ + "|" + str(self._cfg)

    def step(self, env: MultiAgentMctsEnv, action: int) -> None:
        """Play `action` on the environment and follow it in the tree."""
        env.step(action)
        self.on_step(env, action)

    def on_step(self, env: MultiAgentMctsEnv, action: int) -> None:
        """Move the root to the position after `action`, keeping the search done below it."""
        if self.mcts is None:
            return
        del env  # the root plays the move on its own game; `get_action` compares the positions
        if action not in self.mcts.root.edges:
            self.mcts = None  # the tree has not explored this move
            return
        self.mcts.root = self.mcts.root.new_root(action)
        if len(self.mcts.root.edges) == 0:
            # was not expanded, probably small simulation count.
            self._cfg.selection.expand(self.mcts.root.env, self.mcts.root)

    def on_reset(self, env: MultiAgentMctsEnv) -> None:
        """Start the new game with an empty tree, so that every game is played at the same strength."""
        del env
        self.mcts = None
