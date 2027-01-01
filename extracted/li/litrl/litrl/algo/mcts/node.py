from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Generic, TypeVar

import numpy as np

from litrl.algo.mcts.edge import Edge

if TYPE_CHECKING:
    from litrl.algo.mcts.typing import AnyNode, MctsActionType, MultiAgentMctsEnv

EdgeType = TypeVar("EdgeType", Edge, None)


@dataclass
class Stats:
    visit_distribution: list[int]
    mean_reward: list[float]
    root_value: float


class Node(Generic[EdgeType], ABC):
    def __init__(
        self,
        parent_edge: EdgeType,
        depth: int,
    ) -> None:
        self.parent_edge: EdgeType = parent_edge
        self.edges: dict[MctsActionType, Edge] = {}
        self.depth = depth

    def add_child(self, action: MctsActionType) -> None:
        edge = Edge(parent=self)
        self.edges[action] = edge
        edge.child = ChildNode(parent_edge=edge, depth=self.depth + 1)

    @property
    def visits(self) -> float:
        return sum(edge.visits for edge in self.edges.values())

    @property
    def reward_sum(self) -> float:
        return sum(edge.reward_sum for edge in self.edges.values())

    @property
    @abstractmethod
    def parent(self) -> AnyNode | None:
        raise NotImplementedError

    @property
    def n_children(self) -> int:
        return len(self.edges)

    @property
    def children(self) -> dict[MctsActionType, ChildNode]:
        return {action: edge.child for action, edge in self.edges.items()}

    def get_stats(self, actions: list[int]) -> Stats:
        """Summarise the search below this node for the given actions.

        Rewards are game outcomes in [-1, 1] (loss, draw, win) for the player to move at this node.
        Actions without an edge (illegal moves) or without visits get a visit share and a mean reward of 0.
        """
        visits = np.array(
            [self.edges[action].visits if action in self.edges else 0 for action in actions],
            dtype=np.float64,
        )
        rewards = np.array(
            [self.edges[action].reward_sum if action in self.edges else 0 for action in actions],
            dtype=np.float64,
        )
        total_visits = float(self.visits)
        if total_visits == 0:
            return Stats(
                visit_distribution=np.zeros_like(visits).tolist(),
                mean_reward=np.zeros_like(rewards).tolist(),
                root_value=0.0,
            )
        mean_reward = np.divide(rewards, visits, out=np.zeros_like(rewards), where=visits > 0)
        return Stats(
            visit_distribution=(visits / total_visits).tolist(),
            mean_reward=mean_reward.tolist(),
            root_value=float(self.reward_sum) / total_visits,
        )


class Root(Node[None]):
    def __init__(self, env: MultiAgentMctsEnv) -> None:
        super().__init__(parent_edge=None, depth=env.episode_steps)
        self.env = env.copy()  # the position the tree stands for, whatever happens to the caller's env

    @property
    def parent(self) -> None:
        return None

    def new_root(self, action: MctsActionType) -> Root:
        """Return the root of the position `action` leads to, with the search already done below it."""
        env = self.env.copy()
        env.render_mode = None
        env.step(action)
        new_root = Root(env)
        new_root.edges = self.edges[action].child.edges
        for edge in new_root.edges.values():
            edge.parent = new_root
        return new_root


class ChildNode(Node["Edge"]):
    @property
    def parent(self) -> AnyNode:
        return self.parent_edge.parent
