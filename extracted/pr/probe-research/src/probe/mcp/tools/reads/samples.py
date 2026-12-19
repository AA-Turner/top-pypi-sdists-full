"""samples: a run's saved samples in the Samples tab's words (episode, rollout, sample, turn), each one SDK call and the
route's answer. Read-only. A sample is one saved row; its id is the answer's `sample_id`."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any
from uuid import UUID

from probe.foundation.mcp_sdk.mcp_sdk import ToolError

from ....foundation.compat.compat import StrEnum
from ....sdk import errors
from ....foundation.turn_range import turn_range
from ....foundation.turn_range.turn_range import OUTLINE_CHARS
from ....shared.split_note import add_split_note
from ...delivery.context import get_page_pin, set_page_pin


class SamplesView(StrEnum):
    """What to read. `episodes`: one step's episodes, the Samples tab's list (`run`, `step` default latest, `split`,
    `group_by`, `order`; `filter`, `task`, `search`, `snapshot`, `sort`, `direction`, `then_by` as the page, never
    with `order`); `step=all`: every step's, newest first (`split`, `filter`, `task`). `step_tasks`: one step's task rows, the Samples tab's own read, ranked by `filter` when given
    (`run`, `step`, `split`, `filter`, `search`, `task_search`, `mixed_only`, `task`, `snapshot`, `sort`,
    `direction`, `then_by`; `summary` is the whole step's). `task_list`: one part's tasks over the whole run, worst
    first (`run`, `split` train|eval the part, default train; `sort` worst|name|episodes|rate|scoredSteps,
    `direction`, `search`, `filter` an outcome, `snapshot`): train worst = least learning signal, eval worst = last
    validation failed. `task_history`: one task's rows per (step, writing) in a part, with data pass and time
    (`run`, `task` its key, `split`, `snapshot`). `episode`: one episode as an outline, each message cut to `text` characters (`run` and `episode` = its
    key, with `epoch_of` a list row's, or `sample` = any of its samples; `snapshot` reads it as the list did). `failures`: why one step's rollouts failed (`run`,
    `step`, `split`). `verdict`: why a sample's rollout passed or failed (`sample`). `tokens`: a sample's per-token arrays (`sample`, `start`, `end`). `hardware`: where it ran (`sample`).
    `live`: the rollouts running now, slow, hung or abandoned, and what is failing (`run`, `state`,
    `hung_after`). `live_turns`: a watched rollout's turns (`run`, `rollout` = a live row's `attempt_id`, `after`).
    `list`: a run's samples (`step`, `result`, `reward`, `split`, `where`, `include`, `grep`). `show` / `logs`:
    one sample whole, or its `turns` whole / its full log (`sample` = its `id` from `list`). `stats`: grouped measures (`run`, `by`, `measure`,
    `pass_rule`, `where`, `split`). `capture`: did every sample arrive, and what each producer cannot capture (`run`).
    `tasks`: the run's tasks (`split`). `task`: one `task`, its totals the train split's. `task_samples`, `curve`: one
    `task`'s samples, its reward by step (`split`). `compare`: one `task` `at` steps or checkpoints.
    `weights`: weight versions. `best_checkpoint`: by `metric`, `mode`. `points`: per-sample metrics: the run's keys
    (`run`), one key's series (`run`, `metric` = the key, `split`, `by` step|update|run), or one sample's (`sample`,
    optional `metric`). `points_capture`: per step, declared vs received and the loss checks (`run`)."""

    EPISODES = "episodes"
    STEP_TASKS = "step_tasks"
    TASK_LIST = "task_list"
    TASK_HISTORY = "task_history"
    EPISODE = "episode"
    TOKENS = "tokens"
    HARDWARE = "hardware"
    FAILURES = "failures"
    VERDICT = "verdict"
    LIVE = "live"
    LIVE_TURNS = "live_turns"
    LIST = "list"
    SHOW = "show"
    LOGS = "logs"
    STATS = "stats"
    CAPTURE = "capture"
    TASKS = "tasks"
    TASK = "task"
    TASK_SAMPLES = "task_samples"
    CURVE = "curve"
    COMPARE = "compare"
    WEIGHTS = "weights"
    BEST_CHECKPOINT = "best_checkpoint"
    POINTS = "points"
    POINTS_CAPTURE = "points_capture"


class SamplesSort(StrEnum):
    """A sort column, the route's own name: episodes' are the episode table's (server `EPISODE_ORDER`), step_tasks'
    the task ranking's (`EpisodeStepIndex.get_task_page`), task_list's the run-wide list's (`EpisodeTaskSort`)."""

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


class SortDirection(StrEnum):
    ASCENDING = "ascending"
    DESCENDING = "descending"


_TASK_SORTS = frozenset({SamplesSort.MIXED, SamplesSort.NAME, SamplesSort.TASK, SamplesSort.COUNT,
                         SamplesSort.RATE, SamplesSort.SCORED_STEPS})
_TOTALS_SORTS = frozenset({SamplesSort.WORST, SamplesSort.NAME, SamplesSort.EPISODES, SamplesSort.RATE,
                           SamplesSort.SCORED_STEPS})
#: The columns each view's route sorts by; any other is refused here, not by an opaque 422.
SORTS = {SamplesView.EPISODES: frozenset(SamplesSort) - (_TASK_SORTS - {SamplesSort.TASK}) - _TOTALS_SORTS,
         SamplesView.STEP_TASKS: _TASK_SORTS, SamplesView.TASK_LIST: _TOTALS_SORTS}


@dataclass(frozen=True)
class SamplesQuery:
    """The tool's arguments; each view reads the ones it names."""

    run: str = ""
    episode: str = ""
    epoch_of: str = ""
    sample: str = ""
    rollout: str = ""
    task: str = ""
    #: A step, or `ALL_STEPS` (view=episodes: every step, newest first).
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
    show_mixed_only: bool | None = None
    snapshot: str = ""
    sort: str = ""
    direction: str = ""
    then_by: str = ""
    cursor: str | None = None
    limit: int | None = None


def _check_sort(view: SamplesView, query: SamplesQuery) -> None:
    """`sort` and each `then_by` rule (`column:direction`, comma-separated, the route's form) must be the view's, and
    no rule may repeat the sort column, which the route refuses as an "invalid episode tie-breaker"."""
    columns = SORTS.get(view, frozenset())
    rules = [rule.partition(":") for rule in query.then_by.split(",")] if query.then_by else []
    for column in [query.sort, *(rule[0] for rule in rules)]:
        if column and column not in columns:
            named = ", ".join(sorted(name.value for name in columns))
            raise ToolError(f"samples view={view.value} sorts by {named}, not `{column}`")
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


def _get_default_sorts(view: SamplesView, query: SamplesQuery) -> set[str]:
    """The columns the route seeds its tie-breaker check with when `sort` is not given: episodes `created`; step_tasks
    `mixed` (its coverage check, even when filtered) and, filtered, `count`."""
    if view is SamplesView.EPISODES:
        return {SamplesSort.CREATED}
    return {SamplesSort.MIXED, *([SamplesSort.COUNT] if query.filter else [])}


#: `step` on view=episodes: every step's episodes, newest step first (the route's `step=all`).
ALL_STEPS = "all"


#: A list row's fields an answer needs; the whole row is view=episode's. Proof run 12-16 (3ec64418): at ~230 tokens a
#: row the default budget sent 4 of 15 failed episodes, and the agent named those 4.
_EPISODE_ROW_FIELDS = ("episode_key", "number", "step", "task_key", "task_name", "split", "rollouts", "state",
                       "grade_status", "grade_passed", "reward", "reason", "duration_s", "tokens", "turns")
#: A `recent_rollouts` row's: the rollout's key and whether the trainer trained on it, not a rollout count.
_ROLLOUT_ROW_FIELDS = ("attempt_key", "episode_key", "number", "step", "task_key", "task_name", "split", "is_trained",
                       "state", "grade_status", "grade_passed", "reward", "reason", "duration_s", "tokens", "turns")
#: Sent only when a row carries them: which writing view=episode opens, the data pass, why a search matched.
_ROW_MARKS = ("epoch_of", "is_before_resume", "data_epoch", "matched_words")
#: Kept on episode rows under `group_by=environment`: a later page's rows name their own group.
_ENVIRONMENT_FIELDS = ("environment_name", "environment_version")
#: How to open one row whole: a resumed run can list a key at two steps, so the step and the page's snapshot go too.
_OPEN_WHOLE = ("view=episode with its `episode_key`, `step` and `epoch_of` (when the row has one), and this page's "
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
        raise ToolError("samples view=episodes step=all lists episodes newest first, narrowed by `split`, `filter` and "
                        "`task` only: drop `order`, `group_by`, `search` and the sort")
    return _make_compact_list(_read_page(query, lambda snapshot: client.list_all_episodes(
        query.run, split=query.split or None, filter_id=query.filter or None, task_key=query.task or None,
        cursor=query.cursor, limit=query.limit, evidence_snapshot=snapshot)))


def _list_episodes(client: Any, query: SamplesQuery) -> dict:
    """One step's episodes; `order` is refused beside a filter, task, search or sort, which the server reads in the
    page's own order."""
    if query.step == ALL_STEPS:
        return _list_all_episodes(client, query)
    if query.order and (query.filter or query.task or query.search or query.sort or query.direction or query.then_by):
        raise ToolError("samples view=episodes cannot take `order` with `filter`, `task`, `search` or a sort: the server "
                        "lists them in the page's order; drop `order`")
    _check_sort(SamplesView.EPISODES, query)
    # Without a column, `direction=descending` alone would read the legacy list, in episode-number order.
    sort = query.sort or ("created" if query.direction or query.then_by else None)
    return _make_compact_list(_read_page(query, lambda snapshot: client.list_episodes(
        query.run, step=query.step, split=query.split or None, group_by=query.group_by or None,
        order=query.order or None, cursor=query.cursor, limit=query.limit, evidence_snapshot=snapshot,
        task_key=query.task or None, filter_id=query.filter or None, search=query.search or None, sort=sort,
        direction=query.direction or None, then_by=query.then_by or None)))  # fmt: skip


def _read_page(query: SamplesQuery, read: Callable[[str | None], Any]) -> Any:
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


#: Said beside step_tasks' `summary`: an agent read a `filter`ed page's whole-step mean reward as the filter's.
_STEP_SUMMARY_SCOPE = ("the whole step, every split: `split`, `filter`, `search`, `task_search` and `mixed_only` "
                       "never narrow it; `matching_tasks` and `matching_episodes` are the narrowed counts, and no "
                       "field gives the narrowed episodes' mean reward. Its `mean_reward` averages the step's graded "
                       "episodes that carry a reward, every split: never the trainer's reward, which is its logged "
                       "reward curve (or view=stats `rows` or `trainer`, only when their line says they are the "
                       "trainer's)")
#: The same when the step had more samples than the index reads (`is_truncated`); the page then hides `summary`.
_CUT_SUMMARY_SCOPE = ("only the samples the step's index read (`is_truncated`: the step has more), never the whole "
                      "step nor the filter; the page hides it, so do not report it as the step's")


def _list_step_tasks(client: Any, query: SamplesQuery) -> dict:
    """One step's task rows as the Samples tab reads them (`/episode-tasks`): `task_search` is its name search, and
    `task` (the page's picked task) comes back as `selected_task`."""
    if query.order:
        raise ToolError("samples view=step_tasks cannot take `order`: sort it with `sort`, `direction` and "
                        "`then_by`")
    _check_sort(SamplesView.STEP_TASKS, query)
    answer = _read_page(query, lambda snapshot: client.list_episode_tasks(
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


#: The run-wide task reads' parts (`EpisodeTaskPart`) and outcomes (server `selection.OUTCOMES`).
_PARTS = ("train", "eval")
_OUTCOMES = ("passed", "failed", "no_verdict", "no_score")


def _get_part(view: SamplesView, query: SamplesQuery) -> str:
    part = query.split or "train"
    if part not in _PARTS:
        raise ToolError(f"samples view={view.value} reads one part: `split` train (default) or eval, not `{part}`")
    return part


def _list_task_totals(client: Any, query: SamplesQuery) -> dict:
    """One part's tasks over the whole run (`/episode-task-totals`); `filter` is an outcome, `outcomes.<name>` as
    step_tasks takes it, or the bare name."""
    _check_sort(SamplesView.TASK_LIST, query)
    outcome = query.filter.removeprefix("outcomes.") or None
    if outcome is not None and outcome not in _OUTCOMES:
        raise ToolError(f"samples view=task_list filters by an outcome, `outcomes.<name>` with name one of "
                        f"{', '.join(_OUTCOMES)}; not `{query.filter}`")
    sort = "scored_steps" if query.sort == SamplesSort.SCORED_STEPS else query.sort or None
    return _read_page(query, lambda snapshot: client.list_episode_task_totals(
        query.run, part=_get_part(SamplesView.TASK_LIST, query), sort=sort, direction=query.direction or None,
        search=query.search or None, outcome=outcome, cursor=query.cursor, limit=query.limit,
        evidence_snapshot=snapshot))  # fmt: skip


def _read_task_history(client: Any, query: SamplesQuery) -> dict:
    """One task's `rows` per (step, writing) in a part, and its `points` (passed and failed per step)."""
    return _read_page(query, lambda snapshot: client.get_episode_task_history(
        query.run, query.task, evidence_snapshot=snapshot, part=_get_part(SamplesView.TASK_HISTORY, query)))


def _list_samples(client: Any, query: SamplesQuery) -> dict:
    return client.list_samples(query.run, step=query.step, result=query.result or None, reward=query.reward,
                               split=query.split or None, where=query.where or None, include=query.include,
                               grep=query.grep or None, cursor=query.cursor, limit=query.limit)  # fmt: skip


#: Said in a default `stats` answer, which carries both populations and, by `step` alone, the Samples tab's means.
#: Smoke 12-03: one population left the agent to read again, which it did only sometimes (round 11: "I haven't checked
#: that broader figure"; and 0.412 given as the trainer's reward), and 1 of 2 answers called the 64 train samples "64
#: episodes". The server's default population is `Population.get_split`/`get_outcomes`; stats average samples
#: (`reward_sum / graded`), the tab's curve (`read_rewards`) each episode once. `{rows}` names the trainer's field.
_TRAINER_ROWS = ("{rows}: the train split's samples the trainer used (outcome trained or consumed; plus any "
                 "`include`); on a run whose trainer committed no step they also hold generated samples no trainer "
                 "used, then never the trainer's. Give {rows} for the trainer's or train reward; call its counts "
                 "samples, never episodes. ")
#: An `include` but `rewound` (another lineage's trained samples) adds outcomes the trainer never trained on (#6530).
_WIDENED_ROWS = ("{rows}: the train split's samples the trainer used plus the `include`d {outcomes} ones, which it did "
                 "not train on: never give {rows} as the trainer's reward (read again without them for that); call its "
                 "counts samples, never episodes. ")
#: By `step` alone the three populations ride one object per step (`_join_steps`). Prod smoke round 15: as three
#: lists, a cut answer kept `rows` alone and 0.417 (the trainer's) was given as the step's mean reward (0.412). A step
#: absent with nothing cut, truncated or failed has no samples: retry advice there invites a loop. `where` comes first:
#: `next_cursor` re-reads the source and, on a live run, can fail as `source_changed`. `{field}` is the trainer's field.
_STEPS = ("`steps`: each step once, ascending: `at_step`, then each population (null: the step has none there). A "
          "missing step or population was cut or not read only if this answer is a fragment, `rows_is_truncated` "
          "(`{field}`'s read) or `every_split_is_truncated` is true, or an `_error` is present: then read again with "
          "`where` `step=N` (else `next_cursor`), never answering from another step or population; otherwise it has "
          "no samples. ")
_STEP_MEANS = ("For the step's mean reward give `episodes_tab` `reward`, the Samples tab's reward chart: the mean "
               "over the step's `reported` episodes, every split and outcome, each episode once (`total` counts "
               "episodes). The tab's \"Avg. reward\" averages only `graded` ones: when `graded` is fewer than "
               "`reported`, say which you give. If a step has no `episodes_tab`, give `every_split` `mean_reward` as "
               "a sample mean: the same `by`, `where` and `measure` over every split and outcome. Never give either "
               "as the trainer's reward")
#: Said when the tab's means are not read (rows by more than `step`, narrowed by `task` or `where`): never name them.
_EVERY_SPLIT = ("`rows_every_split` is the same `by`, `where` and `measure` over every split and outcome; its "
                "`mean_reward`, when measured, is a sample mean (the Samples tab's means answer rows by `step` alone, "
                "so they are not read). Never give it as the trainer's reward")
#: Said in a narrowed `stats` answer (`split`, outcome or `all` asked): such rows came back bare, and a bare row's 64
#: samples read as "64 training episodes" (smoke round 16). `{scope}` names the samples; `{mean}` what the mean is not.
_NARROWED_ROWS = ("`rows`: {scope}, as asked, not the default read's populations: call its counts samples, never "
                  "episodes, and never give its `mean_reward` as {mean}. For those read `stats` again with only `run` "
                  "and, for one step, `where` `step=N`: that answer carries the Samples tab's step means and the "
                  "trainer's samples, each named.")
#: `{mean}` of a narrowed read: every split and outcome's sample mean is a step's sample mean (`_STEP_MEANS`), not its
#: episode mean; any narrower read's is neither.
_NOT_STEP_MEAN = "a step's mean reward or as the trainer's reward"
_SAMPLE_MEAN_ONLY = ("the trainer's reward; it is a sample mean over every split and outcome, the step's episode mean "
                     "is the Samples tab's")
#: Said after a narrowed line with `task`, as `_TASK_ROWS` is after a default one.
_NARROWED_TASK = " Every row is `task`'s samples alone, never the whole step's."
#: Said when `rows` came back with no snapshot twice (an old server, or a run moving through both reads).
_UNPINNED = (". These reads went at no one snapshot: on a live run they may describe different moments, so say the "
             "numbers may disagree")
#: Said with `task`: the tab's means are the whole step's, so they are not read, and every row is the task's.
_TASK_ROWS = ". Every row is `task`'s samples alone, never the whole step's"
#: Said in `rows_every_split_error`, naming the trainer's field and the tab's means of the answer's shape.
_EVERY_SPLIT_MISSING = ("every split and outcome was not read ({reason}). Give {rows} only as the train split's; for "
                        "the step's mean reward give {tab} if present, else read again with `include` [\"all\"], else "
                        "say it was not read")
#: Said in `step_keys_error`: rows whose step is not a number (nor None), or repeat one, would pair different steps.
_STEP_KEYS_LEFT_OUT = "{count} rows had no usable step and were left out"
#: Longest server message kept in `rows_every_split_error` and `step_episode_means_error`.
_ERROR_CHARS = 300
#: Default reads after `rows` read its snapshot: a live run that moved on (409) is read again from `rows` this often.
_STATS_RETRIES = 1


class _MovedOn(Exception):
    """A read pinned at `rows`' snapshot met a newer population: the default answer is read again."""


def _get_stats(client: Any, query: SamplesQuery, *, retries: int = _STATS_RETRIES) -> dict:
    """The asked rows; a default population's answer adds every split's rows and, by step alone, the tab's means,
    each read at the snapshot `rows` saw (when the server gave one), so all three describe one moment of a live run."""
    _check_task_id(SamplesView.STATS, query)
    query = _make_default_query(query)
    is_default = _is_default_population(query)
    is_by_step = _is_by_step_alone(query)
    field = _get_trainer_field(query) if is_by_step else None

    def read(include: list[str], snapshot: str | None = None, *, should_pin: bool = False) -> Any:
        return client.get_sample_stats(query.run, by=query.by or ["step"],
                                       measure=query.measure or ["mean_reward", "count"], where=query.where or None,
                                       pass_rule=query.pass_rule or None, include=include, split=query.split or None,
                                       task=query.task or None, evidence_snapshot=snapshot,
                                       should_pin_snapshot=should_pin)  # fmt: skip

    first = read(query.include, should_pin=is_default)
    answer = dict(first) if isinstance(first, dict) else {}
    # No `samples` view takes it back; an old server, or a run that moved during the read, sends none.
    snapshot = answer.pop("evidence_snapshot", None)
    if not is_default:
        return {**answer, "population": _get_narrowed_line(query)}
    if snapshot is None and retries > 0:
        return _get_stats(client, query, retries=retries - 1)
    should_retry = retries > 0 and snapshot is not None
    try:
        # `all` widens the outcomes only: an asked `rewound` (another lineage) stays, so both count the same samples.
        every = _read_every_split(_pin(lambda: read([*query.include, "all"], snapshot), snapshot, should_retry),
                                  field)
        means = {}
        if is_by_step:
            steps = _get_row_steps(answer.get("rows")) | _get_row_steps(every.get("rows_every_split"))
            curve = _pin(lambda: client.get_episode_rewards(query.run, evidence_snapshot=snapshot, step_from=min(steps),
                                                            step_to=max(steps)), snapshot, should_retry)  # fmt: skip
            means = _read_episode_means(curve, steps) if steps else {}
    except _MovedOn:
        return _get_stats(client, query, retries=retries - 1)
    population = _get_population_line(query) + (_UNPINNED if snapshot is None else "")
    if field:
        return {**_join_steps(answer, every, means, field), "population": population}
    return {**answer, **every, "population": population}


def _join_steps(answer: dict, every: dict, means: dict, field: str) -> dict:
    """The three populations as one `steps` list, one object per step, ascending. A cut keeps a prefix of the wire
    text, and as three lists one kept a step's trainer row alone (round 15). The wire order comes from `serialize`
    sorting keys at every level: the answer's notes and flags before `steps`, and in each object `at_step`,
    `episodes_tab`, `every_split`, then `field` (`train_split` or `trainer`), so a step cut short loses the trainer's
    number first. A population with no row at a step is null there, unless its read was truncated (the server caps
    rows) or left rows out (`step_keys_error`): then, like a population not read (its `_error` beside), it is absent.
    The flags are named so they sort before `steps` (`rows_is_truncated` is the trainer's read). The arguments are
    not changed."""
    answer, every, means = dict(answer), dict(every), dict(means)
    out: dict[str, Any] = {}
    trainer_rows = answer.pop("rows", None)
    if answer.pop("is_truncated", False):
        out["rows_is_truncated"] = True
    if not isinstance(trainer_rows, list):
        out["rows_error"] = (f"the train split's read answered without a `rows` list ({type(trainer_rows).__name__}): "
                             f"`{field}` was not read")
    if every.pop("rows_every_split_is_truncated", False):
        out["every_split_is_truncated"] = True
    tab, every_split, trainer = (_get_points_by_step(means.pop("step_episode_means", None)),
                                 _get_rows_by_step(every.pop("rows_every_split", None)),
                                 _get_rows_by_step(trainer_rows))  # fmt: skip
    left_out = every_split[1] + trainer[1]
    if left_out:
        out["step_keys_error"] = _STEP_KEYS_LEFT_OUT.format(count=left_out)
    # (name, rows by step or None when not read, whether a step can be missing unread), in the wire's order.
    populations = [("episodes_tab", tab, False),
                   ("every_split", every_split[0], "every_split_is_truncated" in out or every_split[1] > 0),
                   (field, trainer[0], "rows_is_truncated" in out or trainer[1] > 0)]  # fmt: skip
    read = [(name, rows, is_cut) for name, rows, is_cut in populations if rows is not None]
    steps = sorted({step for _, rows, _ in read for step in rows}, key=lambda step: (step is None, step or 0))
    joined = []
    for step in steps:
        item: dict[str, Any] = {"at_step": step}
        for name, rows, is_cut in read:
            if step in rows:
                item[name] = rows[step]
            elif not is_cut:
                item[name] = None
        joined.append(item)
    return {**answer, **every, **means, **out, "steps": joined}


def _get_rows_by_step(rows: Any) -> tuple[dict[int | None, dict] | None, int]:
    """Stats rows by their step (`keys.step`, an int or None), each without its `keys`, and how many rows were left
    out: one with no `step` key or a step of any other type, and every row of a step that repeats, since which one
    is that step's is unknown. None when the read gave no list (not read)."""
    if not isinstance(rows, list):
        return None, 0
    by_step: dict[int | None, dict] = {}
    repeated: set[int | None] = set()
    left_out = 0
    for row in rows:
        keys = row.get("keys") if isinstance(row, dict) else None
        if not isinstance(keys, dict) or "step" not in keys or not (keys["step"] is None or _is_step(keys["step"])):
            left_out += 1
            continue
        step = keys["step"]
        if step in repeated or step in by_step:
            left_out += 1 + (step not in repeated)
            by_step.pop(step, None)
            repeated.add(step)
            continue
        by_step[step] = {key: value for key, value in row.items() if key != "keys"}
    return by_step, left_out


def _get_points_by_step(points: Any) -> dict[int | None, dict] | None:
    """The tab's points (already only the covered steps') by step, each without its `step`; None when not read."""
    if not isinstance(points, list):
        return None
    return {point["step"]: {key: value for key, value in point.items() if key != "step"} for point in points}


def _pin(read: Callable[[], Any], snapshot: str | None, should_retry: bool) -> Callable[[], Any]:
    """`read` at `rows`' snapshot: a 409, or an answer not echoing the snapshot (an old server pod in a rolling deploy
    ignores it), is the run having moved on, raised as `_MovedOn` while a retry is left."""
    def read_pinned() -> Any:
        try:
            answer = read()
            if snapshot is not None and isinstance(answer, dict) and answer.get("evidence_snapshot") != snapshot:
                raise errors.ConflictError("the read did not answer at `rows`' snapshot")
            return answer
        except errors.ConflictError as exc:
            if should_retry:
                raise _MovedOn from exc
            raise
    return read_pinned


def _get_population_line(query: SamplesQuery) -> str:
    """Which rows answer which question: `rows` is the trainer's only when no `include` added untrained outcomes, and
    the tab's means are named only beside rows by `step` alone, the only rows they are read for."""
    untrained = _get_untrained(query)
    field = _get_trainer_field(query) if _is_by_step_alone(query) else None
    name = f"`{field}`" if field else "`rows`"
    rows = (_WIDENED_ROWS.format(rows=name, outcomes=", ".join(untrained)) if untrained
            else _TRAINER_ROWS.format(rows=name))
    if field:
        return _STEPS.format(field=field) + rows + _STEP_MEANS
    return rows + _EVERY_SPLIT + (_TASK_ROWS if query.task else "")


def _get_untrained(query: SamplesQuery) -> list[str]:
    """The outcomes the trainer never used that the read adds: `include`d ones but `rewound` (another lineage's
    trained samples), and dropped ones for a `result` error `where`, which the server adds."""
    untrained = [item for item in _split_items(query.include) if item != "rewound"]
    if _is_reading_errors(query) and "dropped" not in untrained:
        untrained.append("dropped")
    return untrained


def _get_trainer_field(query: SamplesQuery) -> str:
    """The first read's field in `steps`: `trainer` for the trainer's samples, `train_split` when the read adds
    outcomes it never used (#6530), so the name never claims them as the trainer's."""
    return "train_split" if _get_untrained(query) else "trainer"


def _is_reading_errors(query: SamplesQuery) -> bool:
    """`where` reads `result` error, for which the server's default population adds dropped samples."""
    items = (re.split(r"[:=]", item, maxsplit=1) for item in _split_items(query.where))
    return any(len(parts) == 2 and parts[0].strip() == "result" and parts[1].strip() == "error" for parts in items)


def _get_failure_reason(exc: Exception) -> str:
    """Why a read beside `rows` failed, for its `_error` line; a 409 is the run moving on after `rows`, twice."""
    if isinstance(exc, errors.ConflictError):
        return "ConflictError: the run moved on after `rows` were read, so it would describe a later moment"
    return f"{type(exc).__name__}: {exc}"[:_ERROR_CHARS]


def _read_every_split(read: Callable[[], dict], field: str | None) -> dict:
    """`rows_every_split` and its cut flag, or `rows_every_split_error` naming why it was not read: the trainer's rows
    are already read, so a failed or malformed second read never costs them, and never reads as an empty step. By
    step alone (`field` given) the error names the `steps` fields the answer carries."""
    try:
        every = read()
    except errors.RosError as exc:
        reason = _get_failure_reason(exc)
    else:
        if isinstance(every, dict) and isinstance(every.get("rows"), list):
            return {"rows_every_split": every["rows"], **({"rows_every_split_is_truncated": True}
                                                         if every.get("is_truncated") else {})}  # fmt: skip
        reason = f"the server answered without a `rows` list ({type(every).__name__})"
    names = {"rows": f"`{field}`", "tab": "`episodes_tab`"} if field else {
        "rows": "`rows`", "tab": "`step_episode_means`"}
    return {"rows_every_split_error": _EVERY_SPLIT_MISSING.format(reason=reason, **names)}


def _is_by_step_alone(query: SamplesQuery) -> bool:
    """Rows by `step` alone (the default), measuring the mean reward, narrowed by no `task` nor `where` but `step` and
    reading no `rewound` lineage: the rows the tab's per-step episode mean answers. A task or any other `where`
    narrows a step's rows, and a rewound lineage's step numbers are not the tab's, which reads the live lineage only."""
    names = {_get_where_name(item) for item in _split_items(query.where)}
    measures = _split_items(query.measure)
    return (_split_items(query.by) in ([], ["step"]) and names <= {"step"} and not query.task
            and (not measures or "mean_reward" in measures) and "rewound" not in _split_items(query.include))


def _get_row_steps(rows: Any) -> set[int]:
    """The steps stats rows cover (`keys.step`), so the tab's means stay those steps', never the run's whole curve."""
    if not isinstance(rows, list):
        return set()
    keys = (row.get("keys") for row in rows if isinstance(row, dict))
    steps = (key.get("step") for key in keys if isinstance(key, dict))
    return {step for step in steps if _is_step(step)}


def _is_step(step: Any) -> bool:
    """A step number: an int, never a bool or an unhashable value a bad answer sent."""
    return isinstance(step, int) and not isinstance(step, bool)


def _is_step_in(step: Any, steps: set[int]) -> bool:
    """Whether a curve point's step is one of `steps`."""
    return _is_step(step) and step in steps


def _read_episode_means(read: Callable[[], dict], steps: set[int]) -> dict:
    """`step_episode_means`: the tab's per-step points (`/episode-rewards`: every split and outcome, at `rows`'
    snapshot, only the covered steps' range read) at the steps the rows cover, or `step_episode_means_error` naming why not; the rows survive either way,
    a body that is not JSON (`ValueError`) included."""
    try:
        curve = read()
    except (errors.RosError, ValueError) as exc:
        reason = _get_failure_reason(exc)
    else:
        points = curve.get("points") if isinstance(curve, dict) else None
        if isinstance(points, list) and all(isinstance(point, dict) for point in points):
            return {"step_episode_means": [point for point in points if _is_step_in(point.get("step"), steps)]}
        reason = f"the server answered without a `points` list ({type(curve).__name__})"
    return {"step_episode_means_error": (f"the Samples tab's episode means were not read ({reason}). For the step's "
                                         "mean reward give `every_split` as a sample mean, or say it was not read")}


def _check_task_id(view: SamplesView, query: SamplesQuery) -> None:
    """stats and tasks narrow to one task instance by its id (the routes' `task`), which a page's `task_key` is not."""
    if not query.task:
        return
    try:
        UUID(query.task)
    except ValueError:
        raise ToolError(f"samples view={view.value} takes `task` as a task instance id (`task_id` from view=tasks), "
                        f"not `{query.task}`: a `task_key` narrows only view=episodes and step_tasks") from None


def _list_tasks(client: Any, query: SamplesQuery) -> dict:
    _check_task_id(SamplesView.TASKS, query)
    return client.list_sample_tasks(query.run, split=query.split or None, where=query.where or None,
                                    cursor=query.cursor, limit=query.limit, task=query.task or None)  # fmt: skip


def _read_task(client: Any, query: SamplesQuery) -> dict:
    """One task; its route takes no split and totals the train split, so an asked split is refused, never dropped."""
    if query.split:
        raise ToolError("samples view=task totals the train split and takes no `split`: a task's "
                        f"{query.split} totals are view=tasks with `split` {query.split} and `task`; its samples and "
                        "reward by step are view=task_samples and curve with `split`")
    return client.get_sample_task(query.run, query.task)


def _make_default_query(query: SamplesQuery) -> SamplesQuery:
    """`split` train alone (as the argument or a `where` item), without it: the server reads the same samples
    (`Population.get_split` defaults to train, `get_outcomes` to trained and consumed), so the answer gets the
    default's populations and the tab's means. Smoke round 16: as a narrowed read it came back bare, and the trainer's
    64 samples were given as the step's mean. Only the exact value: `parse_split` refuses any other spelling."""
    items = _split_items(query.where)
    where = [item for item in items if not _is_train_split_item(item)]
    if query.split != "train" and len(where) == len(items):
        return query
    stripped = replace(query, split="" if query.split == "train" else query.split,
                       where=where if len(where) < len(items) else query.where)
    return stripped if _is_default_population(stripped) else query


def _is_train_split_item(item: str) -> bool:
    """A `where` item asking split train, cut as the route's `parse_where` cuts it (first `:` or `=`, stripped)."""
    parts = re.split(r"[:=]", item, maxsplit=1)
    return len(parts) == 2 and parts[0].strip() == "split" and parts[1].strip() == "train"


def _get_narrowed_line(query: SamplesQuery) -> str:
    """The narrowed answer's `population`, naming the samples the server read: a `where` on split or outcome overrides
    `split` (the route's `build_read`), and `all` alone reads every split and outcome."""
    asked = {*_split_items(query.by), *(_get_where_name(item) for item in _split_items(query.where))}
    is_every = "all" in _split_items(query.include)
    if {"outcome", "split"} & asked:
        scope, mean = "samples chosen or grouped by the split or outcome `by` and `where` name", _NOT_STEP_MEAN
    elif query.split:
        scope = f"only the `{query.split}` split's samples" + (", every outcome" if is_every else "")
        mean = _NOT_STEP_MEAN
    else:
        # A step's sample mean only for rows by step alone: not one task's, another `by`'s or a `rewound` lineage's.
        scope = "every split and outcome's samples (`include` all)"
        mean = _SAMPLE_MEAN_ONLY if _is_by_step_alone(query) else _NOT_STEP_MEAN
    return _NARROWED_ROWS.format(scope=scope, mean=mean) + (_NARROWED_TASK if query.task else "")


def _is_default_population(query: SamplesQuery) -> bool:
    """No split, outcome or `all` asked: the server reads the train split's trained samples (`get_split`). The lists
    are read as the route's `build_read` reads them: else `by: "step,split"` and `where: ["split:eval"]` got the label."""
    asked = {*_split_items(query.by), *(_get_where_name(item) for item in _split_items(query.where))}
    return not (query.split or "all" in _split_items(query.include) or {"outcome", "split"} & asked)


def _split_items(values: list[str]) -> list[str]:
    """The route's `split_items`: one item may hold several, comma-separated."""
    return [item.strip() for value in values for item in value.split(",") if item.strip()]


def _get_where_name(item: str) -> str:
    """A `where` item's name, as the route's `parse_where` cuts it: before its first `:` or `=`."""
    return re.split(r"[:=]", item, maxsplit=1)[0].strip()


def _read_points(client: Any, query: SamplesQuery) -> dict:
    """One sample's points, a key's series, or the run's keys, by which arguments are given."""
    # `split` and `by` shape a key's series only: refused elsewhere, never dropped (a sample's points ignore them).
    if (query.split or query.by) and (query.sample or not query.metric):
        raise ToolError("samples view=points takes `split` and `by` with `run` and `metric` (a key's series), not with "
                        "`sample` or for the run's keys")
    if query.sample:
        return client.get_sample_points(query.sample, key=query.metric or None)
    if not query.run:
        raise ToolError("samples view=points needs `run` (its keys, or a `metric`'s series) or `sample`")
    if query.metric:
        return client.get_sample_point_series(query.run, query.metric, split=query.split or None,
                                              by=query.by[0] if query.by else None)  # fmt: skip
    return client.list_sample_point_keys(query.run)


def _read_episode(client: Any, query: SamplesQuery) -> dict:
    """One episode by its key, or by any of its samples (D10: `list` and `grep` give sample ids)."""
    if bool(query.episode) == bool(query.sample):
        raise ToolError("samples view=episode takes `episode` (its key) or `sample` (any of its samples), not both")
    chars = OUTLINE_CHARS if query.text is None else (query.text or None)
    snapshot = query.snapshot or None
    if query.sample:
        if query.epoch_of:
            raise ToolError("samples view=episode takes `epoch_of` with `episode`: a sample names its own writing")
        return client.get_sample_episode(query.run, query.sample, step=query.step, text=chars,
                                         evidence_snapshot=snapshot)  # fmt: skip
    # A resumed step lists a key once per writing: a row's `epoch_of` opens that row's, else the newest is read.
    return client.get_episode(query.run, query.episode, step=query.step, text=chars, evidence_snapshot=snapshot,
                              epoch_of=query.epoch_of or None)  # fmt: skip


def _read_sample(client: Any, query: SamplesQuery) -> dict:
    """One sample whole, or with `turns` only those turns, whole, and `next_start` (plan D5)."""
    if not query.turns:
        return client.get_sample(query.sample)
    try:
        start, end = turn_range.parse_turn_range(query.turns)
    except ValueError as exc:
        raise ToolError(str(exc)) from None
    return client.get_sample_turns(query.sample, start=start, end=end)


#: The dashboard's snapshot for a recorded page (`recorded:exports:` or `recorded:samples:`), which no route here reads.
_EXPORTED_SNAPSHOT_PREFIX = "recorded:"

#: `episode` takes the page's query and ignores what it cannot use: its key names one episode, never a narrowed list.
_PAGE_READS = frozenset({SamplesView.EPISODES, SamplesView.STEP_TASKS, SamplesView.EPISODE})
#: `failures`, `list` and `live` answer the whole step's (live: the run's) rows, and `capture`, `weights`,
#: `best_checkpoint` and `points` the run's: a page's `task` dropped there reads as that task's. A sample's own views
#: name one sample, never a narrowed list.
_TASK_READS = frozenset(SamplesView) - {
    SamplesView.TASK_LIST, SamplesView.FAILURES, SamplesView.LIST, SamplesView.LIVE, SamplesView.CAPTURE, SamplesView.WEIGHTS,
    SamplesView.BEST_CHECKPOINT, SamplesView.POINTS, SamplesView.POINTS_CAPTURE}
#: The Samples tab's own arguments (tool name, query field) and the views that read them. Any other view refuses
#: one rather than answer unnarrowed (or, for `snapshot`, newer) rows as the page's. `episodes` takes `task_search` and
#: `mixed_only` so the page's query copies whole: they narrow only the task rows, never its episodes.
_PAGE_ARGUMENTS: tuple[tuple[str, str, frozenset[SamplesView]], ...] = (
    ("task", "task", _TASK_READS),
    ("filter", "filter", _PAGE_READS | {SamplesView.TASK_LIST}),
    ("search", "search", _PAGE_READS | {SamplesView.TASK_LIST}),
    ("task_search", "task_search", _PAGE_READS),
    ("mixed_only", "show_mixed_only", _PAGE_READS),
    ("sort", "sort", _PAGE_READS | {SamplesView.TASK_LIST}),
    ("direction", "direction", _PAGE_READS | {SamplesView.TASK_LIST}),
    ("then_by", "then_by", _PAGE_READS),
    # verdict's route reads the sample as it is now and takes no snapshot.
    ("snapshot", "snapshot", _PAGE_READS | {SamplesView.TASK_LIST, SamplesView.TASK_HISTORY}),
)


def _check_page_arguments(view: SamplesView, query: SamplesQuery) -> None:
    """Refuse a page argument the view would drop, naming the views that read it."""
    for name, field_name, views in _PAGE_ARGUMENTS:
        if getattr(query, field_name) not in (None, "", False) and view not in views:
            readers = ", ".join(sorted(reader.value for reader in views))
            if len(views) > len(SamplesView) // 2:
                readers = "any but " + ", ".join(sorted(other.value for other in set(SamplesView) - views))
            raise ToolError(f"samples view={view.value} cannot take `{name}`, which only view={readers} take; "
                            f"drop it" + (" and say the answer may be newer than the page" if name == "snapshot" else ""))

#: The views whose route takes a smaller `limit` than the tool's 1,000 (`/episodes`, `/episode-tasks` and
#: `/episode-task-totals`, `le=500` in
#: `app/runs/samples/router.py`): a larger one is read at the cap, with a note, never sent for a 422.
_LIMITS = {SamplesView.EPISODES: 500, SamplesView.STEP_TASKS: 500, SamplesView.TASK_LIST: 500}


def _cap_limit(view: SamplesView, query: SamplesQuery) -> tuple[SamplesQuery, str | None]:
    """`query` with `limit` at most the view's route's cap, and the note saying so when it was cut."""
    cap = _LIMITS.get(view)
    if cap is None or query.limit is None or query.limit <= cap:
        return query, None
    note = (f"`limit` {query.limit} is past view={view.value}'s {cap}: read at most {cap} rows; `next_cursor`, when "
            "given, reads on")
    return replace(query, limit=cap), note

#: Each view: the arguments it needs, and its read.
READS: dict[SamplesView, tuple[tuple[str, ...], Callable[[Any, SamplesQuery], dict]]] = {
    SamplesView.EPISODES: (("run",), _list_episodes),
    SamplesView.STEP_TASKS: (("run",), _list_step_tasks),
    SamplesView.TASK_LIST: (("run",), _list_task_totals),
    SamplesView.TASK_HISTORY: (("run", "task"), _read_task_history),
    SamplesView.EPISODE: (("run",), _read_episode),
    SamplesView.TOKENS: (("sample",), lambda c, q: c.get_sample_tokens(q.sample, start=q.start, end=q.end)),
    SamplesView.HARDWARE: (("sample",), lambda c, q: c.get_sample_hardware(q.sample)),
    SamplesView.FAILURES: (("run", "step"), lambda c, q: c.get_step_failures(q.run, step=q.step,
                                                                              split=q.split or None)),
    SamplesView.VERDICT: (("sample",), lambda c, q: c.get_sample_verdict(q.sample)),
    SamplesView.LIVE: (("run",), lambda c, q: c.list_live_rollouts(
        q.run, states=q.state, hung_after=q.hung_after or None, limit=q.limit)),
    SamplesView.LIVE_TURNS: (("run", "rollout"), lambda c, q: c.list_live_turns(q.run, q.rollout, after=q.after,
                                                                                 limit=q.limit)),
    SamplesView.LIST: (("run",), _list_samples),
    SamplesView.SHOW: (("sample",), _read_sample),
    SamplesView.LOGS: (("sample",), lambda c, q: c.get_sample_log(q.sample)),
    SamplesView.STATS: (("run",), _get_stats),
    SamplesView.CAPTURE: (("run",), lambda c, q: c.get_sample_capture(q.run)),
    SamplesView.TASKS: (("run",), _list_tasks),
    SamplesView.TASK: (("run", "task"), _read_task),
    SamplesView.TASK_SAMPLES: (("run", "task"), lambda c, q: c.list_task_samples(
        q.run, q.task, split=q.split or None, cursor=q.cursor)),
    SamplesView.CURVE: (("run", "task"), lambda c, q: c.get_task_curve(
        q.run, q.task, measure=q.measure or ["mean_reward", "min", "max", "count"], split=q.split or None)),
    SamplesView.COMPARE: (("task", "at"), lambda c, q: c.compare_samples(q.task, q.at, split=q.split or None)),
    SamplesView.WEIGHTS: (("run",), lambda c, q: c.list_weight_versions(q.run)),
    SamplesView.BEST_CHECKPOINT: (("run", "metric"), lambda c, q: c.get_best_checkpoint(
        q.run, q.metric, mode=q.mode or "max")),
    SamplesView.POINTS: ((), _read_points),
    SamplesView.POINTS_CAPTURE: (("run",), lambda c, q: c.get_sample_points_capture(q.run)),
}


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


class SamplesToolMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into ResearchReadService."""

    def read_samples(self, view: SamplesView, query: SamplesQuery) -> dict:
        """One view's answer, as its route gives it (rl-next W34, D49, D61). A view missing an argument it needs
        is refused, naming it; `turns` off view=show is refused, never read as the whole; a route the server lacks
        says the server predates the view."""
        view = SamplesView(view)
        needed, read = READS[view]
        missing = [name for name in needed if getattr(query, name) in (None, "", [])]
        if missing:
            raise ToolError(f"samples view={view.value} needs {' and '.join(f'`{name}`' for name in missing)}")
        if isinstance(query.step, str) and (query.step != ALL_STEPS or view is not SamplesView.EPISODES):
            raise ToolError(f"`step` is a step number; `step=all` reads every step on view=episodes only, not "
                            f"view={view.value}")
        if query.epoch_of and view is not SamplesView.EPISODE:
            raise ToolError(f"`epoch_of` opens a list row's writing: use view=episode with `episode`, not "
                            f"view={view.value}")
        if query.turns and view is not SamplesView.SHOW:
            raise ToolError(f"`turns` reads some turns of one sample: use view=show with `sample`, not "
                            f"view={view.value}")
        if query.snapshot.startswith(_EXPORTED_SNAPSHOT_PREFIX):
            raise ToolError("this `snapshot` is a recorded page's (`recorded:`), which no `samples` view replays: "
                            "read again without it (values may be newer than the page; an exported step has none "
                            "here), or say the page's values cannot be read")
        _check_page_arguments(view, query)
        query, limit_note = _cap_limit(view, query)
        try:
            answer = _read_restarting(lambda q: dict(read(self.source.client, q) or {}), query)
        except errors.NotFoundError as exc:
            if not errors.is_route_absent(exc):
                raise
            raise ToolError(f"this Probe server predates samples view={view.value}: update the server") from exc
        if limit_note:
            answer["limit_note"] = limit_note
        if view in (SamplesView.TASKS, SamplesView.TASK_LIST) and _is_default_population(query) and not query.cursor:
            answer = add_split_note(self.source.client, query.run, answer, rows="tasks", how="read with `split` `eval`")
        return self._envelope(answer, next_cursor=answer.pop("next_cursor", None))
