"""What the `samples` and `episodes` tools share: the query both take, the sort columns, page pinning, and one view's
checked read (`ViewTable.read`). Each tool keeps its own views and tables, since `list` is a view of both."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from probe.foundation.mcp_sdk.mcp_sdk import ToolError

from .....foundation.compat.compat import StrEnum
from .....sdk import errors
from ....delivery.context import get_page_pin, set_page_pin


class SamplesSort(StrEnum):
    """A sort column, the route's own name: episodes `list`'s are the episode table's (server `EPISODE_ORDER`),
    step_tasks' the task ranking's (`EpisodeStepIndex.get_task_page`), task_list's the run-wide list's
    (`EpisodeTaskSort`)."""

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
    WORST = "worst"
    EPISODES = "episodes"
    NEWLY_PASSING = "newly_passing"


class SortDirection(StrEnum):
    ASCENDING = "ascending"
    DESCENDING = "descending"


#: The columns each route sorts by; any other is refused here, not by an opaque 422.
TASK_SORTS = frozenset({SamplesSort.MIXED, SamplesSort.NAME, SamplesSort.TASK, SamplesSort.COUNT,
                        SamplesSort.RATE, SamplesSort.SCORED_STEPS})
TOTALS_SORTS = frozenset({SamplesSort.WORST, SamplesSort.NAME, SamplesSort.EPISODES, SamplesSort.RATE,
                          SamplesSort.SCORED_STEPS, SamplesSort.NEWLY_PASSING})
EPISODE_SORTS = frozenset(SamplesSort) - (TASK_SORTS - {SamplesSort.TASK}) - TOTALS_SORTS


@dataclass(frozen=True)
class SamplesQuery:
    """The tools' arguments; each view reads the ones it names."""

    run: str = ""
    episode: str = ""
    epoch_of: str = ""
    sample: str = ""
    rollout: str = ""
    task: str = ""
    #: A step, or `ALL_STEPS` (episodes view=list: every step, newest first).
    step: int | str | None = None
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
    dataset: str = ""
    show_mixed_only: bool | None = None
    snapshot: str = ""
    sort: str = ""
    direction: str = ""
    then_by: str = ""
    cursor: str | None = None
    limit: int | None = None


def check_sort(tool: str, view: str, query: SamplesQuery, columns: frozenset[str],
               default_sorts: frozenset[str] | set[str] = frozenset()) -> None:
    """`sort` and each `then_by` rule (`column:direction`, comma-separated, the route's form) must be among the view's
    `columns`, and no rule may repeat the sort column, which the route refuses as an "invalid episode tie-breaker".
    `default_sorts`: the columns the route seeds that check with when `sort` is not given."""
    rules = [rule.partition(":") for rule in query.then_by.split(",")] if query.then_by else []
    for column in [query.sort, *(rule[0] for rule in rules)]:
        if column and column not in columns:
            named = ", ".join(sorted(name.value for name in columns))
            raise ToolError(f"{tool} view={view} sorts by {named}, not `{column}`")
    if any(not column or direction not in frozenset(SortDirection) for column, _, direction in rules):
        raise ToolError("`then_by` is `column:direction` rules, comma-separated, each direction ascending or "
                        f"descending, e.g. `reward:ascending,created:descending`; got `{query.then_by}`")
    seen = {query.sort} if query.sort else set(default_sorts)
    sorted_by = " and ".join(sorted(seen))
    for column, _, _ in rules:
        if column in seen:
            raise ToolError(f"`then_by` repeats `{column}`: each column once, never the sort's ({sorted_by}, the "
                            "route's default when `sort` is not given); give `sort` or drop the rule")
        seen.add(column)


def read_page(query: SamplesQuery, read: Callable[[str | None], Any]) -> Any:
    """`read` at `snapshot`, else at the snapshot this page's first fragment read: each fragment re-reads the page,
    and the server stamps every unpinned read with a new snapshot (its PostgreSQL snapshot) even when no row changed,
    so a later fragment read unpinned failed as `source_changed`. A native `cursor` carries its page's own."""
    if query.snapshot or query.cursor:
        return read(query.snapshot or None)
    pin = get_page_pin()
    if pin is None:
        answer = read(None)
        token = answer.get("evidence_snapshot") if isinstance(answer, dict) else None
        if isinstance(token, str):
            set_page_pin(token)
        return answer
    try:
        return read(pin)
    except errors.ConflictError:
        # A live run moved on (409 "Samples changed"): read now, under the first read's snapshot name. Delivery still
        # refuses any other byte that differs from the first fragment's, so only unchanged rows pass.
        answer = read(None)
        if isinstance(answer, dict) and "evidence_snapshot" in answer:
            return {**answer, "evidence_snapshot": pin}
        return answer


#: The dashboard's snapshot for a recorded page (`recorded:exports:` or `recorded:samples:`), which no route here reads.
_EXPORTED_SNAPSHOT_PREFIX = "recorded:"

#: Said beside a page read again from the start: a live run's next page restarts whenever rollouts landed since.
_RESTARTED = ("`cursor`'s page could not be read: the run moved on since the page before (409; a live run does while "
              "rollouts land), so this is the first page again, read now{snapshot} (without a `step`: the latest "
              "step's). Rows already read may show again; to see more at once, read with a larger `limit` or narrow "
              "by `step`, `split` or `filter`")


def _read_restarting(read: Callable[[SamplesQuery], dict], query: SamplesQuery) -> dict:
    """`read`; a next page whose run moved on (409: restart at the first page) is read once from the first page,
    unpinned, and says so (`restart_note`), never failing the agent. A first page that 409s is the server's answer."""
    try:
        return read(query)
    except errors.ConflictError:
        if not query.cursor:
            raise
    answer = read(replace(query, cursor=None, snapshot=""))
    answer["restart_note"] = _RESTARTED.format(snapshot=", not at the given `snapshot`" if query.snapshot else "")
    return answer


#: One view's read: the SDK client and the query in, the route's answer out.
Read = Callable[[Any, SamplesQuery], dict]


@dataclass(frozen=True)
class ViewTable:
    """One tool's views: the arguments each needs and its read, the tab's own arguments (tool name, query field)
    and the views that read each, and the views whose route takes a smaller `limit` than the tool's 1,000."""

    tool: str
    reads: Mapping[StrEnum, tuple[tuple[str, ...], Read]]
    #: Any other view refuses one rather than answer unnarrowed (or, for `snapshot`, newer) rows as the page's.
    page_arguments: tuple[tuple[str, str, frozenset[StrEnum]], ...]
    #: `le=500` in `app/runs/samples/router.py`: a larger one is read at the cap, with a note, never sent for a 422.
    limits: Mapping[StrEnum, int]

    def read(self, client: Any, view: StrEnum, query: SamplesQuery) -> dict:
        """One view's answer, as its route gives it. A view missing an argument it needs is refused, naming it; a
        route the server lacks says the server predates the view."""
        needed, read = self.reads[view]
        missing = [name for name in needed if getattr(query, name) in (None, "", [])]
        if missing:
            raise ToolError(f"{self.tool} view={view.value} needs {' and '.join(f'`{name}`' for name in missing)}")
        if query.snapshot.startswith(_EXPORTED_SNAPSHOT_PREFIX):
            raise ToolError(f"this `snapshot` is a recorded page's (`recorded:`), which no `{self.tool}` view "
                            "replays: read again without it (values may be newer than the page; an exported step has "
                            "none here), or say the page's values cannot be read")
        self._check_page_arguments(view, query)
        query, limit_note = self._cap_limit(view, query)
        try:
            answer = _read_restarting(lambda q: dict(read(client, q) or {}), query)
        except errors.NotFoundError as exc:
            if not errors.is_route_absent(exc):
                raise
            raise ToolError(f"this Probe server predates {self.tool} view={view.value}: update the server") from exc
        if limit_note:
            answer["limit_note"] = limit_note
        return answer

    def _check_page_arguments(self, view: StrEnum, query: SamplesQuery) -> None:
        """Refuse a page argument the view would drop, naming the views that read it."""
        for name, field_name, views in self.page_arguments:
            if getattr(query, field_name) not in (None, "", False) and view not in views:
                if not views:
                    raise ToolError(f"{self.tool} view={view.value} cannot take `{name}`, which no {self.tool} view "
                                    "takes; drop it")
                readers = ", ".join(sorted(reader.value for reader in views))
                if len(views) > len(self.reads) // 2:
                    readers = "any but " + ", ".join(sorted(other.value for other in set(self.reads) - views))
                raise ToolError(f"{self.tool} view={view.value} cannot take `{name}`, which only view={readers} "
                                "take; drop it" + (" and say the answer may be newer than the page"
                                                   if name == "snapshot" else ""))

    def _cap_limit(self, view: StrEnum, query: SamplesQuery) -> tuple[SamplesQuery, str | None]:
        """`query` with `limit` at most the view's route's cap, and the note saying so when it was cut."""
        cap = self.limits.get(view)
        if cap is None or query.limit is None or query.limit <= cap:
            return query, None
        note = (f"`limit` {query.limit} is past view={view.value}'s {cap}: read at most {cap} rows; `next_cursor`, "
                "when given, reads on")
        return replace(query, limit=cap), note
