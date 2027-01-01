from math import log, sqrt
from typing import TYPE_CHECKING

from litrl.algo.mcts.value import outcome_to_value

if TYPE_CHECKING:
    from litrl.algo.mcts.node import ChildNode
    from litrl.algo.mcts.typing import AnyNode


class Edge:
    def __init__(self, parent: "AnyNode") -> None:
        self.parent = parent
        self.visits = 0
        self.reward_sum = 0.0
        self.refuted = False  # the search found a reply that wins at once
        self.child: "ChildNode"
        self.prior: float  # probability a policy gives this move; set by the selections that read it

    def update(self, reward: float) -> None:
        """Count a visit and add its outcome, in [-1, 1] for the player choosing this edge."""
        self.visits += 1
        self.reward_sum += reward

    def ucb(self, exploration_coef: float, parent_visits: float) -> float:
        """Score this edge among those of its parent, which were visited `parent_visits` times in total."""
        if self.refuted:
            return float("-inf")
        if self.visits == 0:
            return float("inf")
        uncertainty = sqrt(log(parent_visits) / self.visits)
        return outcome_to_value(self.reward_sum / self.visits) + exploration_coef * uncertainty

    def puct(self, exploration_coef: float, parent_visits: float) -> float:
        """Score this edge among those of its parent by its mean outcome and its prior.

        Every edge is tried once, whatever its prior. The prior weighs less with each visit of the edge.
        """
        if self.refuted:
            return float("-inf")
        if self.visits == 0:
            return float("inf")
        exploration = self.prior * sqrt(parent_visits + 1) / (1 + self.visits)
        return outcome_to_value(self.reward_sum / self.visits) + exploration_coef * exploration
