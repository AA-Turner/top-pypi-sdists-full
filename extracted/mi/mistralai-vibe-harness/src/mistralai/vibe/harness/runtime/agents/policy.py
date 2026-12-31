"""Operator-owned delegation limits, fixed per Runtime, and their model-facing refusals."""

import heapq
import math
from collections.abc import Collection, Iterable, Iterator
from dataclasses import dataclass, replace
from typing import Literal

from ...app_server.session.models.configuration import (
    DEFAULT_MAX_SUBAGENT_DEPTH,
    AgentHarnessState,
)

ROOT_AGENT_PATH = "/root"

DEFAULT_CHILD_INTERRUPT_TIMEOUT_SECONDS = 300.0


@dataclass(frozen=True, slots=True)
class SubagentPolicy:
    concurrent_child_turn_limit: int
    idle_message_starts: Literal["direct_children", "none"] = "direct_children"
    max_depth: int = DEFAULT_MAX_SUBAGENT_DEPTH
    # How long `agents.interrupt` waits for the child Turn to end. The child may be
    # stuck in a step that ignores cancellation; the parent's Turn must not be.
    interrupt_timeout_seconds: float = DEFAULT_CHILD_INTERRUPT_TIMEOUT_SECONDS
    # Experimental, the root's declared `experimentalIdleStarts.holdAfterStop`. When the
    # user, an app or a parent stops an agent, the Runtime starts no Turn on its own in that
    # agent or in any agent below it, idle or running, until each agent's own user or parent
    # sends its next input: see `AgentInputAdmitter`. Which inputs start such a Turn is
    # `builtins.wake_idle_on_commands`.
    hold_after_stop: bool = False

    def __post_init__(self) -> None:
        if self.concurrent_child_turn_limit < 1:
            raise ValueError("Concurrent Child Turn Limit must be positive")
        if self.max_depth < 1:
            raise ValueError("Maximum subagent depth must be positive")
        if not math.isfinite(self.interrupt_timeout_seconds) or self.interrupt_timeout_seconds <= 0:
            raise ValueError("Child interrupt timeout must be positive and finite")

    def can_spawn(self, agent_path: str) -> bool:
        """Whether an agent at this path may create children: it is above the deepest level."""
        return agent_depth(agent_path) < self.max_depth

    @property
    def children_can_spawn(self) -> bool:
        """Whether the root's direct children may create children of their own."""
        return self.max_depth > 1


def tree_subagent_policy(
    root: AgentHarnessState, fallback: SubagentPolicy | None = None
) -> SubagentPolicy | None:
    """Return the root's declared tree policy, else the operator fallback.

    A root that declares child layers and no policy gets the default limit. A root with
    subagents turned off has no tree policy. Operator-only limits always come from the
    fallback. `hold_after_stop` is the declared policy's: a root that declares no policy runs
    without it.
    """
    if not root.builtins.subagents:
        return None
    declared = root.effective_subagent_policy()
    if declared is None:
        return None if fallback is None else replace(fallback, hold_after_stop=False)
    base = fallback or SubagentPolicy(concurrent_child_turn_limit=1)
    return replace(
        base,
        concurrent_child_turn_limit=declared.concurrent_child_turn_limit,
        idle_message_starts=declared.idle_message_starts,
        max_depth=declared.max_depth,
        hold_after_stop=declared.experimental_idle_starts.hold_after_stop,
    )


def agent_depth(agent_path: str) -> int:
    """Levels below the root: `/root` is 0, `/root/a` is 1, `/root/a/b` is 2."""
    return agent_path.count("/") - 1


def depth_limit_message(max_depth: int) -> str:
    """The refusal a spawning agent on the deepest allowed level reads."""
    return (
        f"Subagent depth limit reached: this agent tree allows {max_depth} levels of "
        "subagents below the main agent, and you are on the last one. Do the work yourself."
    )


def concurrency_limit_message(
    *, limit: int, running: int, active_agent_paths: Collection[str], caller_agent_path: str
) -> str:
    """The refusal for a Turn that would exceed the tree's child Turn limit.

    It gives the limit, the running child Turns the control plane can name, and what to do.
    It states only what the control plane knows: which of the caller's ancestors run a Turn,
    not whether they wait on the caller. When the caller and its ancestors hold every slot,
    it tells the caller to do the work itself. `wait` wakes only for the caller's own inputs,
    so it is suggested only while a direct child of the caller runs.

    `running` counts every running child Turn. `active_agent_paths` may hold fewer paths: at
    least the first `LISTED_AGENT_PATHS` in code point order, plus the caller, its ancestors and
    one direct child of the caller when they run.
    """
    paths = sorted(active_agent_paths)
    listed = paths[:LISTED_AGENT_PATHS]
    message = f"Subagent limit reached: limit {limit}, running {running}" + (
        f" ({', '.join(listed)}{', ...' if running > len(listed) else ''})." if paths else "."
    )
    ancestors = [path for path in paths if caller_agent_path.startswith(f"{path}/")]
    held = len(ancestors) + (caller_agent_path in paths)
    if ancestors:
        holders = "with your own turn, they hold" if caller_agent_path in paths else "they hold"
        message += (
            f" Your ancestors ({', '.join(ancestors)}) are running; {holders} {held} of these."
        )
    elif held:
        message += " Your own turn holds one of these."
    if any(is_child_path(path, caller_agent_path) for path in paths):
        return f"{message} {_WAIT_FOR_A_CHILD}"
    if held >= limit:
        return f"{message} Your own agent chain holds every slot; do the work yourself."
    return f"{message} Do the work yourself, or try again later."


LISTED_AGENT_PATHS = 10
"""The most running agent paths a concurrency refusal lists."""


def select_refusal_agent_paths(
    active_agent_paths: Iterable[str], *, caller_agent_path: str
) -> list[str]:
    """The running agent paths that `concurrency_limit_message` needs, read in one pass.

    Keeps the first `LISTED_AGENT_PATHS` in code point order, the caller and its ancestors, and one
    direct child of the caller, as the Agents API reads them. Memory stays bounded by the list
    size and the caller's depth, however many child Turns run.
    """
    chain: list[str] = []
    child: list[str] = []

    def scan() -> Iterator[str]:
        for path in active_agent_paths:
            if path == caller_agent_path or caller_agent_path.startswith(f"{path}/"):
                chain.append(path)
            elif not child and is_child_path(path, caller_agent_path):
                child.append(path)
            yield path

    first = heapq.nsmallest(LISTED_AGENT_PATHS, scan())
    return list(dict.fromkeys([*first, *chain, *child]))


_WAIT_FOR_A_CHILD = "Use wait to know when one of your children finishes, or do the work yourself."


def is_child_path(path: str, parent_path: str) -> bool:
    return path.startswith(f"{parent_path}/") and agent_depth(path) == agent_depth(parent_path) + 1
