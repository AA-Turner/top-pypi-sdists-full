from litrl.algo.mcts.node import ChildNode
from litrl.algo.mcts.typing import AnyNode

N_PLAYERS = 2


def backpropagate(node: AnyNode, reward: float, root_depth: int) -> None:
    """Update the tree with the outcome in [-1, 1], as seen by the player to move at depth `root_depth`."""
    if not isinstance(node, ChildNode):  # root node
        return

    if node.parent.depth % N_PLAYERS == root_depth % N_PLAYERS:  # see reward from root's perspective
        node.parent_edge.update(reward)
    else:
        node.parent_edge.update(-reward)
    backpropagate(node.parent, reward, root_depth)
