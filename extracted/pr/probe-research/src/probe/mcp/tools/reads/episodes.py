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
    `group_by`, `order`; `filter`, `task`, `search`, `snapshot`, `sort`, `direction`, `then_by` as the page, never
    with `order`). `step_tasks`: one step's task rows, the Episodes tab's own read, ranked by `filter` when given
    (`run`, `step`, `split`, `filter`, `search`, `task_search`, `mixed_only`, `task`, `snapshot`, `sort`,
    `direction`, `then_by`; `summary` is the whole step's). `episode`: one episode as an outline, each message cut to `text` characters (`run` and `episode` = its
    key, or `branch` = any of its branches; `snapshot` reads it as the list did). `failures`: why one step's rollouts failed (`run`,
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
    STEP_TASKS = "step_tasks"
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


class EpisodesSort(StrEnum):
    """A sort column, the route's own name: list's are the episode table's (server `EPISODE_ORDER`), step_tasks'
    the task ranking's (`EpisodeStepIndex.get_task_page`)."""

    EPISODE = "episode"
    TASK = "task"
    PART = "part"
    ENV = "env"
    TRY = "try"
    ROLLOUTS = "rollouts"
    STATUS = "status"
    REWARD = "reward"
    CREATED = "created"
    DURATION = "duration"
    TOKENS = "tokens"
    TURNS = "turns"
    BRANCHES = "branches"
    STOP_REASON = "stop_reason"
    MIXED = "mixed"
    NAME = "name"
    COUNT = "count"
    RATE = "rate"
    SCORED_STEPS = "scoredSteps"


class SortDirection(StrEnum):
    ASCENDING = "ascending"
    DESCENDING = "descending"


_TASK_SORTS = frozenset({EpisodesSort.MIXED, EpisodesSort.NAME, EpisodesSort.TASK, EpisodesSort.COUNT,
                         EpisodesSort.RATE, EpisodesSort.SCORED_STEPS})
#: The columns each view's route sorts by; any other is refused here, not by an opaque 422.
SORTS = {EpisodesView.LIST: frozenset(EpisodesSort) - (_TASK_SORTS - {EpisodesSort.TASK}),
         EpisodesView.STEP_TASKS: _TASK_SORTS}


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
    filter: str = ""
    search: str = ""
    task_search: str = ""
    show_mixed_only: bool | None = None
    snapshot: str = ""
    sort: str = ""
    direction: str = ""
    then_by: str = ""
    cursor: str | None = None
    limit: int | None = None


def _check_sort(view: EpisodesView, query: EpisodesQuery) -> None:
    """`sort` and each `then_by` rule (`column:direction`, comma-separated, the route's form) must be the view's, and
    no rule may repeat the sort column, which the route refuses as an "invalid episode tie-breaker"."""
    columns = SORTS.get(view, frozenset())
    rules = [rule.partition(":") for rule in query.then_by.split(",")] if query.then_by else []
    for column in [query.sort, *(rule[0] for rule in rules)]:
        if column and column not in columns:
            named = ", ".join(sorted(name.value for name in columns))
            raise ToolError(f"episodes view={view.value} sorts by {named}, not `{column}`")
    if any(not column or direction not in frozenset(SortDirection) for column, _, direction in rules):
        raise ToolError("`then_by` is `column:direction` rules, comma-separated, each direction ascending or "
                        f"descending, e.g. `reward:ascending,created:descending`; got `{query.then_by}`")
    seen = {query.sort} if query.sort else _get_default_sorts(view, query)
    sorted_by = " and ".join(sorted(seen))
    for column, _, _ in rules:
        if column in seen:
            raise ToolError(f"`then_by` repeats `{column}`: each column once, never the sort's ({sorted_by}, the "
                            "route's default when `sort` is not given); give `sort` or drop the rule")
        seen.add(column)


def _get_default_sorts(view: EpisodesView, query: EpisodesQuery) -> set[str]:
    """The columns the route seeds its tie-breaker check with when `sort` is not given: list `created`; step_tasks
    `mixed` (its coverage check, even when filtered) and, filtered, `count`."""
    if view is EpisodesView.LIST:
        return {EpisodesSort.CREATED}
    return {EpisodesSort.MIXED, *([EpisodesSort.COUNT] if query.filter else [])}


def _list_episodes(client: Any, query: EpisodesQuery) -> dict:
    """One step's episodes; `order` is refused beside a filter, task, search or sort, which the server reads in the
    page's own order."""
    if query.order and (query.filter or query.task or query.search or query.sort or query.direction or query.then_by):
        raise ToolError("episodes view=list cannot take `order` with `filter`, `task`, `search` or a sort: the server "
                        "lists them in the page's order; drop `order`")
    _check_sort(EpisodesView.LIST, query)
    # Without a column, `direction=descending` alone would read the legacy list, in episode-number order.
    sort = query.sort or ("created" if query.direction or query.then_by else None)
    return client.list_episodes(query.run, step=query.step, split=query.split or None, group_by=query.group_by or None,
                                order=query.order or None, cursor=query.cursor, limit=query.limit,
                                evidence_snapshot=query.snapshot or None, task_key=query.task or None,
                                filter_id=query.filter or None, search=query.search or None, sort=sort,
                                direction=query.direction or None, then_by=query.then_by or None)  # fmt: skip


#: Said beside step_tasks' `summary`: an agent read a `filter`ed page's whole-step mean reward as the filter's.
_STEP_SUMMARY_SCOPE = ("the whole step, every split: `split`, `filter`, `search`, `task_search` and `mixed_only` "
                       "never narrow it; `matching_tasks` and `matching_episodes` are the narrowed counts, and no "
                       "field gives the narrowed episodes' mean reward")
#: The same when the step had more samples than the index reads (`is_truncated`); the page then hides `summary`.
_CUT_SUMMARY_SCOPE = ("only the samples the step's index read (`is_truncated`: the step has more), never the whole "
                      "step nor the filter; the page hides it, so do not report it as the step's")


def _list_step_tasks(client: Any, query: EpisodesQuery) -> dict:
    """One step's task rows as the Episodes tab reads them (`/episode-tasks`): `task_search` is its name search, and
    `task` (the page's picked task) comes back as `selected_task`."""
    if query.order:
        raise ToolError("episodes view=step_tasks cannot take `order`: sort it with `sort`, `direction` and "
                        "`then_by`")
    _check_sort(EpisodesView.STEP_TASKS, query)
    answer = client.list_episode_tasks(query.run, step=query.step, split=query.split or None, cursor=query.cursor,
                                       limit=query.limit, search=query.search or None,
                                       show_mixed_only=query.show_mixed_only, filter_id=query.filter or None,
                                       name_search=query.task_search or None, selected_task_key=query.task or None,
                                       sort=query.sort or None, direction=query.direction or None,
                                       then_by=query.then_by or None, evidence_snapshot=query.snapshot or None,
                                       coverage_source=_get_coverage_source(query))  # fmt: skip
    answer = dict(answer or {})
    is_cut = bool(answer.get("is_truncated"))
    scope = _CUT_SUMMARY_SCOPE if is_cut else _STEP_SUMMARY_SCOPE
    noted: dict = {}
    for key, value in answer.items():
        noted[key] = value
        if key == "summary":  # beside it, so a cut answer cannot keep the value and lose the note
            noted["summary_covers"] = scope
            # A cut step's count is only the rows read, and a bare total is what gets quoted as the step's.
            if not is_cut and (episodes := _count_summary_episodes(value)) is not None:
                noted["summary_episodes"] = episodes
    return noted


def _count_summary_episodes(summary: Any) -> int | None:
    """How many episodes `summary` counts (its `states` added up), so the agent never adds them itself: prod smoke
    12-03 wrote "the step has 2,064 episodes" from states summing to 1,052."""
    states = summary.get("states") if isinstance(summary, dict) else None
    if not isinstance(states, dict) or not all(isinstance(n, int) and not isinstance(n, bool) for n in states.values()):
        return None
    return sum(states.values())


def _get_coverage_source(query: EpisodesQuery) -> str | None:
    """`native_mixed` when the ranking sorts by `scoredSteps`, as the page asks, so archived steps count too."""
    columns = {query.sort, *(rule.partition(":")[0] for rule in query.then_by.split(",") if rule)}
    return "native_mixed" if EpisodesSort.SCORED_STEPS in columns else None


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
    snapshot = query.snapshot or None
    if query.branch:
        return client.get_branch_episode(query.run, query.branch, step=query.step, text=chars,
                                         evidence_snapshot=snapshot)  # fmt: skip
    return client.get_episode(query.run, query.episode, step=query.step, text=chars, evidence_snapshot=snapshot)


def _read_branch(client: Any, query: EpisodesQuery) -> dict:
    """One branch whole, or with `turns` only those turns, whole, and `next_start` (plan D5)."""
    if not query.turns:
        return client.get_branch(query.branch)
    try:
        start, end = turn_range.parse_turn_range(query.turns)
    except ValueError as exc:
        raise ToolError(str(exc)) from None
    return client.get_branch_turns(query.branch, start=start, end=end)


#: The dashboard's snapshot for a recorded page (`recorded:exports:` or `recorded:samples:`), which no route here reads.
_EXPORTED_SNAPSHOT_PREFIX = "recorded:"

#: `episode` takes the page's query and ignores what it cannot use: its key names one episode, never a narrowed list.
_PAGE_READS = frozenset({EpisodesView.LIST, EpisodesView.STEP_TASKS, EpisodesView.EPISODE})
#: `failures` and `branches` answer the whole step's rows: a page's `task` dropped there reads as that task's.
_TASK_READS = frozenset(EpisodesView) - {EpisodesView.FAILURES, EpisodesView.BRANCHES}
#: The Episodes page's own arguments (tool name, query field) and the views that read them. Any other view refuses
#: one rather than answer unnarrowed (or, for `snapshot`, newer) rows as the page's. `list` takes `task_search` and
#: `mixed_only` so the page's query copies whole: they narrow only the task rows, never its episodes.
_PAGE_ARGUMENTS: tuple[tuple[str, str, frozenset[EpisodesView]], ...] = (
    ("task", "task", _TASK_READS),
    ("filter", "filter", _PAGE_READS),
    ("search", "search", _PAGE_READS),
    ("task_search", "task_search", _PAGE_READS),
    ("mixed_only", "show_mixed_only", _PAGE_READS),
    ("sort", "sort", _PAGE_READS),
    ("direction", "direction", _PAGE_READS),
    ("then_by", "then_by", _PAGE_READS),
    # verdict's route reads the branch as it is now and takes no snapshot.
    ("snapshot", "snapshot", _PAGE_READS | {EpisodesView.EPISODE}),
)


def _check_page_arguments(view: EpisodesView, query: EpisodesQuery) -> None:
    """Refuse a page argument the view would drop, naming the views that read it."""
    for name, field_name, views in _PAGE_ARGUMENTS:
        if getattr(query, field_name) not in (None, "", False) and view not in views:
            readers = ", ".join(sorted(reader.value for reader in views))
            if len(views) > len(EpisodesView) // 2:
                readers = "any but " + ", ".join(sorted(other.value for other in set(EpisodesView) - views))
            raise ToolError(f"episodes view={view.value} cannot take `{name}`, which only view={readers} take; "
                            f"drop it" + (" and say the answer may be newer than the page" if name == "snapshot" else ""))

#: Each view: the arguments it needs, and its read.
READS: dict[EpisodesView, tuple[tuple[str, ...], Callable[[Any, EpisodesQuery], dict]]] = {
    EpisodesView.LIST: (("run",), _list_episodes),
    EpisodesView.STEP_TASKS: (("run",), _list_step_tasks),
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
        if query.snapshot.startswith(_EXPORTED_SNAPSHOT_PREFIX):
            raise ToolError("this `snapshot` is a recorded page's (`recorded:`), which no `episodes` view replays: "
                            "read again without it (values may be newer than the page; an exported step has none "
                            "here), or say the page's values cannot be read")
        _check_page_arguments(view, query)
        try:
            answer = dict(read(self.source.client, query) or {})
        except errors.NotFoundError as exc:
            if not errors.is_route_absent(exc):
                raise
            raise ToolError(f"this Probe server predates episodes view={view.value}: update the server") from exc
        return self._envelope(answer, next_cursor=answer.pop("next_cursor", None))
