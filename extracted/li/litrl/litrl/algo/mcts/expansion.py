from litrl.algo.mcts.typing import AnyNode, MultiAgentMctsEnv


def expand(env: MultiAgentMctsEnv, node: AnyNode) -> None:
    for action in env.legal_actions():
        node.add_child(action)
