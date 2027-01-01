from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from litrl.algo.mcts.rollout import EvaluationStrategy
    from litrl.algo.mcts.selection import Selection


@dataclass
class MCTSConfig:
    simulations: int
    evaluation_strategy: EvaluationStrategy
    selection: Selection

    def __str__(self) -> str:
        return f"simulations={self.simulations}, evaluation_strategy={self.evaluation_strategy!s}"
