"""episodes: an RL run's training reads in the Episodes tab's words (episode > rollout > sample > turn), each one SDK
call and the route's answer: one step's episodes and task rows, one episode, the live rollouts and the trainer's
weights. Read-only. A run's saved rows and their totals, on any run, are the `samples` tool's."""

from __future__ import annotations

from typing import Any

from probe.foundation.mcp_sdk.mcp_sdk import ToolError

from .....foundation.compat.compat import StrEnum
from .....foundation.turn_range.turn_range import OUTLINE_CHARS
from .query import (
    EPISODE_SORTS,
    TASK_SORTS,
    SamplesQuery,
    SamplesSort,
    ViewTable,
    check_sort,
    read_page,
)


class EpisodesView(StrEnum):
    """What to read. `list`: one step's episodes, the Episodes tab's list (`run`, `step` default latest, `split`,
    `group_by`, `order`; `filter`, `task`, `search`, `snapshot`, `sort`, `direction`, `then_by` as the page, never
    with `order`); `step=all`: every step's, newest first (`split`, `filter`, `task`). `step_tasks`: one step's task
    rows, the Episodes tab's own read, ranked by `filter` when given (`run`, `step`, `split`, `filter`, `search`,
    `task_search`, `mixed_only`, `task`, `snapshot`, `sort`, `direction`, `then_by`; `summary` is the whole
    step's). `show`: one episode as an outline, each message cut to `text` characters (`run` and `episode` = its
    key, with `epoch_of` a list row's, or `sample` = any of its samples; `snapshot` reads it as the list did).
    `live`: the rollouts running now, slow, hung or abandoned, and what is failing (`run`, `state`, `hung_after`).
    `live_turns`: a watched rollout's turns (`run`, `rollout` = a live row's `attempt_id`, `after`). `weights`: the
    trainer's weight versions (`run`)."""

    LIST = "list"
    SHOW = "show"
    STEP_TASKS = "step_tasks"
    LIVE = "live"
    LIVE_TURNS = "live_turns"
    WEIGHTS = "weights"


#: `step` on view=list: every step's episodes, newest step first (the route's `step=all`).
ALL_STEPS = "all"


#: A list row's fields an answer needs; the whole row is view=show's. Proof run 12-16 (3ec64418): at ~230 tokens a
#: row the default budget sent 4 of 15 failed episodes, and the agent named those 4.
_EPISODE_ROW_FIELDS = ("episode_key", "number", "step", "task_key", "task_name", "split", "rollouts", "state",
                       "grade_status", "grade_passed", "reward", "reason", "duration_s", "tokens", "turns")
#: A `recent_rollouts` row's: the rollout's key and whether the trainer trained on it, not a rollout count.
_ROLLOUT_ROW_FIELDS = ("attempt_key", "episode_key", "number", "step", "task_key", "task_name", "split", "is_trained",
                       "state", "grade_status", "grade_passed", "reward", "reason", "duration_s", "tokens", "turns")
#: Sent only when a row carries them: which writing view=show opens, the data pass, why a search matched.
_ROW_MARKS = ("epoch_of", "is_before_resume", "data_epoch", "matched_words")
#: Kept on episode rows under `group_by=environment`: a later page's rows name their own group.
_ENVIRONMENT_FIELDS = ("environment_name", "environment_version")
#: How to open one row whole: a resumed run can list a key at two steps, so the step and the page's snapshot go too.
_OPEN_WHOLE = ("view=show with its `episode_key`, `step` and `epoch_of` (when the row has one), and this page's "
               "`evidence_snapshot` as `snapshot`")
#: Said beside compact rows (the first slice of a cut page carries it, later ones only rows).
_EPISODE_ROWS_NOTE = ("rows carry only the fields an answer needs, a missing one is null. `reward` is the tab's Reward "
                      "column, the mean over the episode's rollouts (`best_reward` when they differ, `reward_count` "
                      "when not every rollout holds one). One row whole (created time, environment, try, samples): "
                      + _OPEN_WHOLE)
_ROLLOUT_ROWS_NOTE = ("rows carry only the fields an answer needs, a missing one is null; `reward` is the rollout's "
                      "own. Its episode whole: " + _OPEN_WHOLE)
#: The grouping whose rows a list answer holds: `rollouts` under `recent_rollouts`, else `episodes`.
_ROLLOUTS_GROUPING = "recent_rollouts"


def _make_compact_list(answer: Any) -> Any:
    """`answer` with its episode or rollout rows cut to the fields an answer needs, so a default-budget page sends
    more of them whole; REST, the SDK and the CLI keep the whole rows. The grouping not asked (always empty) is
    dropped; the asked one stays, empty too (a `step=all` page can match none and still hand on a cursor)."""
    if not isinstance(answer, dict):
        return answer
    grouping = answer.get("group_by")
    key, other, note = (("rollouts", "episodes", _ROLLOUT_ROWS_NOTE) if grouping == _ROLLOUTS_GROUPING
                        else ("episodes", "rollouts", _EPISODE_ROWS_NOTE))
    fields = _ROLLOUT_ROW_FIELDS if key == "rollouts" else _EPISODE_ROW_FIELDS + (
        _ENVIRONMENT_FIELDS if grouping == "environment" else ())
    compact = dict(answer)
    if compact.get(other) == []:
        compact.pop(other)
    rows = compact.get(key)
    if isinstance(rows, list) and rows:
        compact[key] = [_make_compact_row(row, fields) if isinstance(row, dict) else row for row in rows]
        compact["row_fields"] = note
    return compact


def _make_compact_row(row: dict, fields: tuple[str, ...]) -> dict:
    """One row's `fields` that are not null, then its marks; an episode's `reward` as the tab's Reward column shows
    it: every rollout's mean (`recorded_reward`, else the trained rollouts' `reward`)."""
    compact = {field: row[field] for field in fields if row.get(field) is not None}
    reward = row.get("recorded_reward") or row.get("reward")
    if isinstance(reward, dict):  # an episode's `{mean, best, count}`; a rollout's is already a number
        compact.pop("reward", None)
        if reward.get("mean") is not None:
            compact["reward"] = reward["mean"]
        if reward.get("best") is not None and reward.get("best") != reward.get("mean"):
            compact["best_reward"] = reward["best"]
        if isinstance(reward.get("count"), int) and reward["count"] != row.get("rollouts"):
            compact["reward_count"] = reward["count"]
    duration = compact.get("duration_s")
    if isinstance(duration, float):  # tenths of a second, but never a sub-second rollout as 0.0
        compact["duration_s"] = round(duration, 1) if duration >= 1 else round(duration, 3)
    # `is not False`, never `not in (False, ...)`: `0 == False`, and data pass 0 is the first (`data_epoch`).
    compact.update({mark: row[mark] for mark in _ROW_MARKS
                    if row.get(mark) is not None and row.get(mark) is not False and row.get(mark) != []})
    return compact


def _list_all_episodes(client: Any, query: SamplesQuery) -> dict:
    """Every step's episodes newest first, narrowed by `split`, `filter` and `task`; the route reads no other."""
    if query.order not in ("", "recent") or query.group_by not in ("", "episode") or query.search or query.sort \
            or query.direction or query.then_by:
        raise ToolError("episodes view=list step=all lists episodes newest first, narrowed by `split`, `filter` and "
                        "`task` only: drop `order`, `group_by`, `search` and the sort")
    return _make_compact_list(read_page(query, lambda snapshot: client.list_all_episodes(
        query.run, split=query.split or None, filter_id=query.filter or None, task_key=query.task or None,
        cursor=query.cursor, limit=query.limit, evidence_snapshot=snapshot)))


def _list_episodes(client: Any, query: SamplesQuery) -> dict:
    """One step's episodes; `order` is refused beside a filter, task, search or sort, which the server reads in the
    page's own order."""
    if query.step == ALL_STEPS:
        return _list_all_episodes(client, query)
    if query.order and (query.filter or query.task or query.search or query.sort or query.direction or query.then_by):
        raise ToolError("episodes view=list cannot take `order` with `filter`, `task`, `search` or a sort: the server "
                        "lists them in the page's order; drop `order`")
    check_sort("episodes", EpisodesView.LIST.value, query, EPISODE_SORTS, {SamplesSort.CREATED})
    # Without a column, `direction=descending` alone would read the legacy list, in episode-number order.
    sort = query.sort or ("created" if query.direction or query.then_by else None)
    return _make_compact_list(read_page(query, lambda snapshot: client.list_episodes(
        query.run, step=query.step, split=query.split or None, group_by=query.group_by or None,
        order=query.order or None, cursor=query.cursor, limit=query.limit, evidence_snapshot=snapshot,
        task_key=query.task or None, filter_id=query.filter or None, search=query.search or None, sort=sort,
        direction=query.direction or None, then_by=query.then_by or None)))  # fmt: skip


#: Said beside step_tasks' `summary`: an agent read a `filter`ed page's whole-step mean reward as the filter's.
_STEP_SUMMARY_SCOPE = ("the whole step, every split: `split`, `filter`, `search`, `task_search` and `mixed_only` "
                       "never narrow it; `matching_tasks` and `matching_episodes` are the narrowed counts, and no "
                       "field gives the narrowed episodes' mean reward. Its `mean_reward` averages the step's graded "
                       "episodes that carry a reward, every split: never the trainer's reward, which is its logged "
                       "reward curve (or `samples` view=stats `rows` or `trainer`, only when their line says they are "
                       "the trainer's)")
#: The same when the step had more samples than the index reads (`is_truncated`); the page then hides `summary`.
_CUT_SUMMARY_SCOPE = ("only the samples the step's index read (`is_truncated`: the step has more), never the whole "
                      "step nor the filter; the page hides it, so do not report it as the step's")


def _list_step_tasks(client: Any, query: SamplesQuery) -> dict:
    """One step's task rows as the Episodes tab reads them (`/episode-tasks`): `task_search` is its name search, and
    `task` (the page's picked task) comes back as `selected_task`."""
    if query.order:
        raise ToolError("episodes view=step_tasks cannot take `order`: sort it with `sort`, `direction` and "
                        "`then_by`")
    check_sort("episodes", EpisodesView.STEP_TASKS.value, query, TASK_SORTS,
               {SamplesSort.MIXED, *([SamplesSort.COUNT] if query.filter else [])})
    answer = read_page(query, lambda snapshot: client.list_episode_tasks(
        query.run, step=query.step, split=query.split or None, cursor=query.cursor, limit=query.limit,
        search=query.search or None, show_mixed_only=query.show_mixed_only, filter_id=query.filter or None,
        name_search=query.task_search or None, selected_task_key=query.task or None, sort=query.sort or None,
        direction=query.direction or None, then_by=query.then_by or None, evidence_snapshot=snapshot,
        coverage_source=_get_coverage_source(query)))  # fmt: skip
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
    return _fold_scored_steps(noted)


def _fold_scored_steps(answer: dict) -> dict:
    """`scored_steps` (each task key's scored steps) moved onto its task's row: page-wide, it outgrew the default
    budget beside one row (50 tasks, run 3ec64418), so the page went out as JSON fragments, never whole rows."""
    scored = answer.get("scored_steps")
    if not isinstance(scored, dict):
        return answer
    folded = {key: value for key, value in answer.items() if key != "scored_steps"}

    def fold(row: Any) -> Any:
        # A task the coverage left out scored at none (`EpisodeTaskPage.scored_steps`).
        return {**row, "scored_steps": scored.get(row.get("key"), [])} if isinstance(row, dict) else row

    if isinstance(folded.get("tasks"), list):
        folded["tasks"] = [fold(row) for row in folded["tasks"]]
    if isinstance(folded.get("selected_task"), dict):
        folded["selected_task"] = fold(folded["selected_task"])
    return folded


def _count_summary_episodes(summary: Any) -> int | None:
    """How many episodes `summary` counts (its `states` added up), so the agent never adds them itself: prod smoke
    12-03 wrote "the step has 2,064 episodes" from states summing to 1,052."""
    states = summary.get("states") if isinstance(summary, dict) else None
    if not isinstance(states, dict) or not all(isinstance(n, int) and not isinstance(n, bool) for n in states.values()):
        return None
    return sum(states.values())


def _get_coverage_source(query: SamplesQuery) -> str | None:
    """`native_mixed` when the ranking sorts by `scoredSteps`, as the page asks, so archived steps count too."""
    columns = {query.sort, *(rule.partition(":")[0] for rule in query.then_by.split(",") if rule)}
    return "native_mixed" if SamplesSort.SCORED_STEPS in columns else None


def _read_episode(client: Any, query: SamplesQuery) -> dict:
    """One episode by its key, or by any of its samples (D10: `samples` `list` and `grep` give sample ids)."""
    if bool(query.episode) == bool(query.sample):
        raise ToolError("episodes view=show takes `episode` (its key) or `sample` (any of its samples), not both")
    chars = OUTLINE_CHARS if query.text is None else (query.text or None)
    snapshot = query.snapshot or None
    if query.sample:
        if query.epoch_of:
            raise ToolError("episodes view=show takes `epoch_of` with `episode`: a sample names its own writing")
        return client.get_sample_episode(query.run, query.sample, step=query.step, text=chars,
                                         evidence_snapshot=snapshot)  # fmt: skip
    # A resumed step lists a key once per writing: a row's `epoch_of` opens that row's, else the newest is read.
    return client.get_episode(query.run, query.episode, step=query.step, text=chars, evidence_snapshot=snapshot,
                              epoch_of=query.epoch_of or None)  # fmt: skip


#: `show` takes the page's query and ignores what it cannot use: its key names one episode, never a narrowed list.
_PAGE_READS = frozenset({EpisodesView.LIST, EpisodesView.STEP_TASKS, EpisodesView.SHOW})
#: `live` answers the run's rows and `weights` the run's: a page's `task` dropped there reads as that task's.
_TASK_READS = frozenset(EpisodesView) - {EpisodesView.LIVE, EpisodesView.WEIGHTS}
#: The Episodes tab's own arguments. `list` takes `task_search` and `mixed_only` so the page's query copies whole:
#: they narrow only the task rows, never its episodes.
_PAGE_ARGUMENTS: tuple[tuple[str, str, frozenset[EpisodesView]], ...] = (
    ("task", "task", _TASK_READS),
    *((name, name, _PAGE_READS) for name in ("filter", "search", "task_search", "sort", "direction", "then_by",
                                             "snapshot")),
    ("mixed_only", "show_mixed_only", _PAGE_READS),
)

#: Each view: the arguments it needs, and its read.
READS = {
    EpisodesView.LIST: (("run",), _list_episodes),
    EpisodesView.SHOW: (("run",), _read_episode),
    EpisodesView.STEP_TASKS: (("run",), _list_step_tasks),
    EpisodesView.LIVE: (("run",), lambda c, q: c.list_live_rollouts(
        q.run, states=q.state, hung_after=q.hung_after or None, limit=q.limit)),
    EpisodesView.LIVE_TURNS: (("run", "rollout"), lambda c, q: c.list_live_turns(q.run, q.rollout, after=q.after,
                                                                                  limit=q.limit)),
    EpisodesView.WEIGHTS: (("run",), lambda c, q: c.list_weight_versions(q.run)),
}
#: `/episodes` and `/episode-tasks` take `limit` up to 500.
VIEWS = ViewTable(tool="episodes", reads=READS, page_arguments=_PAGE_ARGUMENTS,
                  limits={EpisodesView.LIST: 500, EpisodesView.STEP_TASKS: 500})


class EpisodesToolMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into
    ResearchReadService."""

    def read_episodes(self, view: EpisodesView, query: SamplesQuery) -> dict:
        """One view's answer, as its route gives it (rl-next W34, D49, D61; `samples` views until 12-18)."""
        view = EpisodesView(view)
        if isinstance(query.step, str) and (query.step != ALL_STEPS or view is not EpisodesView.LIST):
            raise ToolError(f"`step` is a step number; `step=all` reads every step on view=list only, not "
                            f"view={view.value}")
        if query.epoch_of and view is not EpisodesView.SHOW:
            raise ToolError(f"`epoch_of` opens a list row's writing: use view=show with `episode`, not "
                            f"view={view.value}")
        answer = VIEWS.read(self.source.client, view, query)
        return self._envelope(answer, next_cursor=answer.pop("next_cursor", None))
