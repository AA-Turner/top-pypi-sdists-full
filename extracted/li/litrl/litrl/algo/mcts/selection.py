from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from litrl.algo.mcts.expansion import expand

if TYPE_CHECKING:
    from litrl.algo.mcts.typing import AnyNode, MctsActionType, MultiAgentMctsEnv


class Selection(ABC):
    """How the search gives a node its children and which of them it follows."""

    @abstractmethod
    def expand(self, env: MultiAgentMctsEnv, node: AnyNode) -> None:
        """Give `node` a child for each legal move of the position of `env`."""

    @abstractmethod
    def scores(self, node: AnyNode) -> dict[MctsActionType, float]:
        """Score the moves of `node`; the search follows the highest."""


class UcbSelection(Selection):
    """Try every move once, then follow the mean outcomes and the visit counts (UCB1)."""

    def __init__(self, exploration_coef: float) -> None:
        self.exploration_coef = exploration_coef

    def expand(self, env: MultiAgentMctsEnv, node: AnyNode) -> None:
        expand(env, node)

    def scores(self, node: AnyNode) -> dict[MctsActionType, float]:
        visits = node.visits
        return {action: edge.ucb(self.exploration_coef, parent_visits=visits) for action, edge in node.edges.items()}


class PriorStrategy(ABC):
    @abstractmethod
    def priors(self, env: MultiAgentMctsEnv) -> dict[MctsActionType, float]:
        """Return a probability for each legal move of the player about to move."""


class PuctSelection(Selection):
    """Follow the mean outcomes and, the less a move is visited, the prior of a policy (PUCT, as AlphaZero)."""

    def __init__(self, prior_strategy: PriorStrategy, exploration_coef: float) -> None:
        self.prior_strategy = prior_strategy
        self.exploration_coef = exploration_coef

    def expand(self, env: MultiAgentMctsEnv, node: AnyNode) -> None:
        for action, prior in self.prior_strategy.priors(env).items():
            node.add_child(action)
            node.edges[action].prior = prior

    def scores(self, node: AnyNode) -> dict[MctsActionType, float]:
        visits = node.visits
        return {action: edge.puct(self.exploration_coef, parent_visits=visits) for action, edge in node.edges.items()}
