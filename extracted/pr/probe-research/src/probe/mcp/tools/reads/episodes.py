"""episodes: an RL run's reads in the dashboard page's words (episode, rollout, branch, turn), each one SDK call and the
route's answer. Read-only; the routes and the store keep their word, `samples` (a branch is one stored sample)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from mcp.server.fastmcp.exceptions import ToolError

from ....foundation.compat.compat import StrEnum
from ....sdk import errors
from ....foundation.turn_range import turn_range
from ....foundation.turn_range.turn_range import OUTLINE_CHARS


class EpisodesView(StrEnum):
    """What to read. `list`: one step's episodes, the Episodes tab's list (`run`, `step` default latest, `split`,
    `group_by`, `order`). `episode`: one episode as an outline, each message cut to `text` characters (`run` and
    `episode` = its key, or `branch` = any of its branches). `failures`: why one step's rollouts failed (`run`,
    `step`, `split`). `verdict`: why a branch's rollout passed or failed (`branch`). `tokens`: a branch's per-token arrays (`branch`, `start`, `end`). `hardware`: where it ran (`branch`).
    `live`: the rollouts running now, slow, hung or abandoned, and what is failing (`run`, `state`,
    `hung_after`). `live_turns`: a watched rollout's turns (`run`, `rollout` = a live row's `attempt_id`, `after`).
    `branches`: a run's branches (`step`, `result`, `reward`, `split`, `where`, `include`, `grep`). `branch` / `logs`:
    one branch whole, or its `turns` whole / its full log (`branch` = its `id` from `branches`). `stats`: grouped measures (`run`, `by`, `measure`,
    `pass_rule`, `where`). `capture`: did every branch arrive, and what each producer cannot capture (`run`). `tasks`:
    the run's tasks; `task`, `task_branches`, `curve`: one `task`. `compare`: one `task` `at` steps or checkpoints.
    `weights`: weight versions. `best_checkpoint`: by `metric`, `mode`. `points`: per-branch metrics: the run's keys
    (`run`), one key's series (`run`, `metric` = the key, `split`, `by` step|update|run), or one branch's (`branch`,
    optional `metric`). `points_capture`: per step, declared vs received and the loss checks (`run`)."""

    LIST = "list"
    EPISODE = "episode"
    TOKENS = "tokens"
    HARDWARE = "hardware"
    FAILURES = "failures"
    VERDICT = "verdict"
    LIVE = "live"
    LIVE_TURNS = "live_turns"
    BRANCHES = "branches"
    BRANCH = "branch"
    LOGS = "logs"
    STATS = "stats"
    CAPTURE = "capture"
    TASKS = "tasks"
    TASK = "task"
    TASK_BRANCHES = "task_branches"
    CURVE = "curve"
    COMPARE = "compare"
    WEIGHTS = "weights"
    BEST_CHECKPOINT = "best_checkpoint"
    POINTS = "points"
    POINTS_CAPTURE = "points_capture"


@dataclass(frozen=True)
class EpisodesQuery:
    """The tool's arguments; each view reads the ones it names."""

    run: str = ""
    episode: str = ""
    branch: str = ""
    rollout: str = ""
    task: str = ""
    step: int | None = None
    result: str = ""
    reward: float | None = None
    split: str = ""
    group_by: str = ""
    order: str = ""
    start: int | None = None
    end: int | None = None
    turns: str = ""
    text: int | None = None
    where: list[str] = field(default_factory=list)
    include: list[str] = field(default_factory=list)
    grep: str = ""
    by: list[str] = field(default_factory=list)
    measure: list[str] = field(default_factory=list)
    pass_rule: str = ""
    at: list[str] = field(default_factory=list)
    metric: str = ""
    mode: str = ""
    state: list[str] = field(default_factory=list)
    hung_after: str = ""
    after: int | None = None
    cursor: str | None = None
    limit: int | None = None


def _list_branches(client: Any, query: EpisodesQuery) -> dict:
    return client.list_branches(query.run, step=query.step, result=query.result or None, reward=query.reward,
                               split=query.split or None, where=query.where or None, include=query.include,
                               grep=query.grep or None, cursor=query.cursor, limit=query.limit)  # fmt: skip


def _get_stats(client: Any, query: EpisodesQuery) -> dict:
    return client.get_sample_stats(query.run, by=query.by or ["step"], measure=query.measure or ["mean_reward", "count"],
                                   where=query.where or None, pass_rule=query.pass_rule or None,
                                   include=query.include, split=query.split or None)  # fmt: skip


def _read_points(client: Any, query: EpisodesQuery) -> dict:
    """One branch's points, a key's series, or the run's keys, by which arguments are given."""
    if query.branch:
        return client.get_sample_points(query.branch, key=query.metric or None)
    if not query.run:
        raise ToolError("episodes view=points needs `run` (its keys, or a `metric`'s series) or `branch`")
    if query.metric:
        return client.get_sample_point_series(query.run, query.metric, split=query.split or None,
                                              by=query.by[0] if query.by else None)  # fmt: skip
    return client.list_sample_point_keys(query.run)


def _read_episode(client: Any, query: EpisodesQuery) -> dict:
    """One episode by its key, or by any of its branches (D10: `branches` and `grep` give branch ids)."""
    if bool(query.episode) == bool(query.branch):
        raise ToolError("episodes view=episode takes `episode` (its key) or `branch` (any of its branches), not both")
    chars = OUTLINE_CHARS if query.text is None else (query.text or None)
    if query.branch:
        return client.get_branch_episode(query.run, query.branch, step=query.step, text=chars)
    return client.get_episode(query.run, query.episode, step=query.step, text=chars)


def _read_branch(client: Any, query: EpisodesQuery) -> dict:
    """One branch whole, or with `turns` only those turns, whole, and `next_start` (plan D5)."""
    if not query.turns:
        return client.get_branch(query.branch)
    try:
        start, end = turn_range.parse_turn_range(query.turns)
    except ValueError as exc:
        raise ToolError(str(exc)) from None
    return client.get_branch_turns(query.branch, start=start, end=end)


#: Each view: the arguments it needs, and its read.
READS: dict[EpisodesView, tuple[tuple[str, ...], Callable[[Any, EpisodesQuery], dict]]] = {
    EpisodesView.LIST: (("run",), lambda c, q: c.list_episodes(
        q.run, step=q.step, split=q.split or None, group_by=q.group_by or None, order=q.order or None,
        cursor=q.cursor, limit=q.limit)),
    EpisodesView.EPISODE: (("run",), _read_episode),
    EpisodesView.TOKENS: (("branch",), lambda c, q: c.get_branch_tokens(q.branch, start=q.start, end=q.end)),
    EpisodesView.HARDWARE: (("branch",), lambda c, q: c.get_branch_hardware(q.branch)),
    EpisodesView.FAILURES: (("run", "step"), lambda c, q: c.get_step_failures(q.run, step=q.step,
                                                                              split=q.split or None)),
    EpisodesView.VERDICT: (("branch",), lambda c, q: c.get_branch_verdict(q.branch)),
    EpisodesView.LIVE: (("run",), lambda c, q: c.list_live_rollouts(
        q.run, states=q.state, hung_after=q.hung_after or None, limit=q.limit)),
    EpisodesView.LIVE_TURNS: (("run", "rollout"), lambda c, q: c.list_live_turns(q.run, q.rollout, after=q.after,
                                                                                 limit=q.limit)),
    EpisodesView.BRANCHES: (("run",), _list_branches),
    EpisodesView.BRANCH: (("branch",), _read_branch),
    EpisodesView.LOGS: (("branch",), lambda c, q: c.get_sample_log(q.branch)),
    EpisodesView.STATS: (("run",), _get_stats),
    EpisodesView.CAPTURE: (("run",), lambda c, q: c.get_sample_capture(q.run)),
    EpisodesView.TASKS: (("run",), lambda c, q: c.list_sample_tasks(
        q.run, split=q.split or None, where=q.where or None, cursor=q.cursor, limit=q.limit)),
    EpisodesView.TASK: (("run", "task"), lambda c, q: c.get_sample_task(q.run, q.task)),
    EpisodesView.TASK_BRANCHES: (("run", "task"), lambda c, q: c.list_task_branches(q.run, q.task,
                                                                                    cursor=q.cursor)),
    EpisodesView.CURVE: (("run", "task"), lambda c, q: c.get_task_curve(
        q.run, q.task, measure=q.measure or ["mean_reward", "min", "max", "count"])),
    EpisodesView.COMPARE: (("task", "at"), lambda c, q: c.compare_samples(q.task, q.at, split=q.split or None)),
    EpisodesView.WEIGHTS: (("run",), lambda c, q: c.list_weight_versions(q.run)),
    EpisodesView.BEST_CHECKPOINT: (("run", "metric"), lambda c, q: c.get_best_checkpoint(
        q.run, q.metric, mode=q.mode or "max")),
    EpisodesView.POINTS: ((), _read_points),
    EpisodesView.POINTS_CAPTURE: (("run",), lambda c, q: c.get_sample_points_capture(q.run)),
}


class EpisodesToolMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into ResearchReadService."""

    def read_episodes(self, view: EpisodesView, query: EpisodesQuery) -> dict:
        """One view's answer, as its route gives it (rl-next W34, D49, D61). A view missing an argument it needs
        is refused, naming it; `turns` off view=branch is refused, never read as the whole; a route the server lacks
        says the server predates the view."""
        view = EpisodesView(view)
        needed, read = READS[view]
        missing = [name for name in needed if getattr(query, name) in (None, "", [])]
        if missing:
            raise ToolError(f"episodes view={view.value} needs {' and '.join(f'`{name}`' for name in missing)}")
        if query.turns and view is not EpisodesView.BRANCH:
            raise ToolError(f"`turns` reads some turns of one branch: use view=branch with `branch`, not "
                            f"view={view.value}")
        try:
            answer = dict(read(self.source.client, query) or {})
        except errors.NotFoundError as exc:
            if not errors.is_route_absent(exc):
                raise
            raise ToolError(f"this Probe server predates episodes view={view.value}: update the server") from exc
        return self._envelope(answer, next_cursor=answer.pop("next_cursor", None))
