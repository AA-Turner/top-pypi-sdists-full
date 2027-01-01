from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from litrl.algo.mcts.selection import Selection
    from litrl.algo.mcts.typing import AnyNode, MultiAgentMctsEnv


def best_select_and_step(env: MultiAgentMctsEnv, node: AnyNode, selection: Selection) -> AnyNode:
    scores = selection.scores(node)
    action = max(scores, key=lambda action: scores[action])
    child = node.edges[action].child
    env.step(action)
    return child


def _opponent_select_and_step(env: MultiAgentMctsEnv, node: AnyNode, selection: Selection) -> AnyNode:
    if env.terminations[env.agent_selection] or env.truncations[env.agent_selection] or node.visits == 0:
        return node
    return best_select_and_step(env, node, selection)


def select_and_step(env: MultiAgentMctsEnv, node: AnyNode, selection: Selection) -> AnyNode:
    """Walk down from `node`, the root of the search, to a leaf."""
    return _select_and_step(env, node, selection, root_depth=node.depth)


def _select_and_step(env: MultiAgentMctsEnv, node: AnyNode, selection: Selection, root_depth: int) -> AnyNode:
    # stop the recursion
    if env.terminations[env.agent_selection] or env.truncations[env.agent_selection] or node.n_children == 0:
        return node

    child = best_select_and_step(env, node, selection)

    if child.depth % 2 != root_depth % 2:
        child = _opponent_select_and_step(env, child, selection)
    return _select_and_step(env, child, selection, root_depth)
