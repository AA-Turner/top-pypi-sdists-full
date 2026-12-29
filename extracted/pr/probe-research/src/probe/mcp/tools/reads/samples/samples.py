"""samples: a run's saved samples, one row each (an RL rollout's, an eval example, an SFT row), in the Samples tab's
words, each one SDK call and the route's answer. Read-only. A sample is one saved row; its id is the answer's
`sample_id`. An RL run's episodes, live rollouts and weights are the `episodes` tool's."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace
from typing import Any
from uuid import UUID

from probe.foundation.mcp_sdk.mcp_sdk import ToolError

from .....foundation.compat.compat import StrEnum
from .....sdk import errors
from .....foundation.turn_range import turn_range
from .....shared.split_note import add_split_note
from .query import TOTALS_SORTS, SamplesQuery, SamplesSort, ViewTable, check_sort, read_page


class SamplesView(StrEnum):
    """What to read. `list`: a run's samples (`step`, `result`, `reward`, `split`, `where`, `include`, `grep`).
    `show` / `logs`: one sample whole, or its `turns` whole / its full log (`sample` = its `id` from `list`).
    `tokens`: a sample's per-token arrays (`sample`, `start`, `end`). `hardware`: where it ran (`sample`). `verdict`:
    why a sample's rollout passed or failed (`sample`). `failures`: why one step's rollouts failed (`run`, `step`,
    `split`). `stats`: grouped measures (`run`, `by`, `measure`, `pass_rule`, `where`, `split`). `capture`: did every
    sample arrive, and what each producer cannot capture (`run`). `tasks`: the run's tasks (`split`). `task`: one
    `task`, its totals the train split's. `task_samples`, `curve`: one `task`'s samples, its reward by step
    (`split`). `compare`: one `task` `at` steps or checkpoints. `task_list`: one part's tasks over the whole run,
    worst first (`run`, `split` train|eval the part, default train; `sort` worst|name|episodes|rate|scoredSteps|
    newly_passing, `direction`, `search`, `filter` an outcome or what broke, `dataset`, `snapshot`): train worst = least learning signal, eval worst = last
    validation failed. `task_history`: one task's rows per (step, writing) in a part, with data pass and time
    (`run`, `task` its key, `split`, `dataset`, `snapshot`). `dataset_scores`: each dataset's scores at every step of a
    part (`run`, `split` eval|train, default eval, `snapshot`), whether each changed by more than luck. `best_checkpoint`: by `metric`, `mode`. `points`: per-sample
    metrics: the run's keys (`run`), one key's series (`run`, `metric` = the key, `split`, `by` step|update|run), or
    one sample's (`sample`, optional `metric`). `points_capture`: per step, declared vs received and the loss checks
    (`run`)."""

    LIST = "list"
    SHOW = "show"
    LOGS = "logs"
    TOKENS = "tokens"
    HARDWARE = "hardware"
    VERDICT = "verdict"
    FAILURES = "failures"
    STATS = "stats"
    CAPTURE = "capture"
    TASKS = "tasks"
    TASK = "task"
    TASK_LIST = "task_list"
    TASK_SAMPLES = "task_samples"
    TASK_HISTORY = "task_history"
    DATASET_SCORES = "dataset_scores"
    CURVE = "curve"
    COMPARE = "compare"
    BEST_CHECKPOINT = "best_checkpoint"
    POINTS = "points"
    POINTS_CAPTURE = "points_capture"



#: The run-wide task reads' parts (`EpisodeTaskPart`) and outcomes (server `selection.OUTCOMES`).
_PARTS = ("train", "eval")
_OUTCOMES = ("passed", "failed", "no_verdict", "no_score", "never_passed")
_BROKE = "broke."


def _get_part(view: SamplesView, query: SamplesQuery) -> str:
    part = query.split or "train"
    if part not in _PARTS:
        raise ToolError(f"samples view={view.value} reads one part: `split` train (default) or eval, not `{part}`")
    return part


def _list_task_totals(client: Any, query: SamplesQuery) -> dict:
    """One part's tasks over the whole run (`/episode-task-totals`); `filter` is an outcome, `outcomes.<name>` as
    `episodes` step_tasks takes it, or the bare name; or `broke.<code>`, a key of the rows' `breaks`."""
    check_sort("samples", SamplesView.TASK_LIST.value, query, TOTALS_SORTS)
    broke = query.filter.removeprefix(_BROKE) if query.filter.startswith(_BROKE) else None
    outcome = None if broke else query.filter.removeprefix("outcomes.") or None
    if outcome is not None and outcome not in _OUTCOMES:
        raise ToolError(f"samples view=task_list filters by an outcome, `outcomes.<name>` with name one of "
                        f"{', '.join(_OUTCOMES)}, or by what broke, `broke.<code>` (a key of `breaks`); not `{query.filter}`")
    sort = "scored_steps" if query.sort == SamplesSort.SCORED_STEPS else query.sort or None
    return read_page(query, lambda snapshot: client.list_episode_task_totals(
        query.run, part=_get_part(SamplesView.TASK_LIST, query), sort=sort, direction=query.direction or None,
        search=query.search or None, outcome=outcome, broke=broke, dataset=query.dataset or None, has_facts=True if broke else None,
        cursor=query.cursor, limit=query.limit,
        evidence_snapshot=snapshot))  # fmt: skip


def _read_task_history(client: Any, query: SamplesQuery) -> dict:
    """One task's `rows` per (step, writing) in a part, and its `points` (passed and failed per step)."""
    return read_page(query, lambda snapshot: client.get_episode_task_history(
        query.run, query.task, evidence_snapshot=snapshot, part=_get_part(SamplesView.TASK_HISTORY, query),
        dataset=query.dataset or None))  # fmt: skip


def _read_dataset_scores(client: Any, query: SamplesQuery) -> dict:
    """Each dataset's points and change; the part is eval unless `split` names train."""
    part = _get_part(SamplesView.DATASET_SCORES, query) if query.split else "eval"
    return read_page(query, lambda snapshot: client.get_episode_dataset_scores(query.run, part=part, evidence_snapshot=snapshot))


def _list_samples(client: Any, query: SamplesQuery) -> dict:
    return client.list_samples(query.run, step=query.step, result=query.result or None, reward=query.reward,
                               split=query.split or None, where=query.where or None, include=query.include,
                               grep=query.grep or None, cursor=query.cursor, limit=query.limit)  # fmt: skip


#: Said in a default `stats` answer, which carries both populations and, by `step` alone, the Episodes tab's means.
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
_STEP_MEANS = ("For the step's mean reward give `episodes_tab` `reward`, the Episodes tab's reward chart: the mean "
               "over the step's `reported` episodes, every split and outcome, each episode once (`total` counts "
               "episodes). The tab's \"Avg. reward\" averages only `graded` ones: when `graded` is fewer than "
               "`reported`, say which you give. If a step has no `episodes_tab`, give `every_split` `mean_reward` as "
               "a sample mean: the same `by`, `where` and `measure` over every split and outcome. Never give either "
               "as the trainer's reward")
#: Said when the tab's means are not read (rows by more than `step`, narrowed by `task` or `where`): never name them.
_EVERY_SPLIT = ("`rows_every_split` is the same `by`, `where` and `measure` over every split and outcome; its "
                "`mean_reward`, when measured, is a sample mean (the Episodes tab's means answer rows by `step` alone, "
                "so they are not read). Never give it as the trainer's reward")
#: Said in a narrowed `stats` answer (`split`, outcome or `all` asked): such rows came back bare, and a bare row's 64
#: samples read as "64 training episodes" (smoke round 16). `{scope}` names the samples; `{mean}` what the mean is not.
_NARROWED_ROWS = ("`rows`: {scope}, as asked, not the default read's populations: call its counts samples, never "
                  "episodes, and never give its `mean_reward` as {mean}. For those read `stats` again with only `run` "
                  "and, for one step, `where` `step=N`: that answer carries the Episodes tab's step means and the "
                  "trainer's samples, each named.")
#: `{mean}` of a narrowed read: every split and outcome's sample mean is a step's sample mean (`_STEP_MEANS`), not its
#: episode mean; any narrower read's is neither.
_NOT_STEP_MEAN = "a step's mean reward or as the trainer's reward"
_SAMPLE_MEAN_ONLY = ("the trainer's reward; it is a sample mean over every split and outcome, the step's episode mean "
                     "is the Episodes tab's")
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
    return {"step_episode_means_error": (f"the Episodes tab's episode means were not read ({reason}). For the step's "
                                         "mean reward give `every_split` as a sample mean, or say it was not read")}


def _check_task_id(view: SamplesView, query: SamplesQuery) -> None:
    """stats and tasks narrow to one task instance by its id (the routes' `task`), which a page's `task_key` is not."""
    if not query.task:
        return
    try:
        UUID(query.task)
    except ValueError:
        raise ToolError(f"samples view={view.value} takes `task` as a task instance id (`task_id` from view=tasks), "
                        f"not `{query.task}`: a `task_key` narrows only `episodes` view=list and step_tasks") from None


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


def _read_sample(client: Any, query: SamplesQuery) -> dict:
    """One sample whole, or with `turns` only those turns, whole, and `next_start` (plan D5)."""
    if not query.turns:
        return client.get_sample(query.sample)
    try:
        start, end = turn_range.parse_turn_range(query.turns)
    except ValueError as exc:
        raise ToolError(str(exc)) from None
    return client.get_sample_turns(query.sample, start=start, end=end)


#: `failures`, `list`, `capture`, `best_checkpoint` and `points` answer the whole step's or the run's rows: a page's
#: `task` dropped there reads as that task's. A sample's own views name one sample, never a narrowed list.
_TASK_READS = frozenset(SamplesView) - {
    SamplesView.TASK_LIST, SamplesView.FAILURES, SamplesView.LIST, SamplesView.CAPTURE, SamplesView.BEST_CHECKPOINT,
    SamplesView.POINTS, SamplesView.POINTS_CAPTURE, SamplesView.DATASET_SCORES}
#: The run-wide task list's own arguments, as the tab sends them (`episodes` reads the rest of the page's).
_PAGE_ARGUMENTS: tuple[tuple[str, str, frozenset[SamplesView]], ...] = (
    ("task", "task", _TASK_READS),
    *((name, name, frozenset({SamplesView.TASK_LIST})) for name in ("filter", "search", "sort", "direction")),
    ("dataset", "dataset", frozenset({SamplesView.TASK_LIST, SamplesView.TASK_HISTORY})),
    # The step task rows' own (`episodes` view=step_tasks): refused, never dropped.
    *((name, field_name, frozenset()) for name, field_name in (("task_search", "task_search"),
                                                              ("mixed_only", "show_mixed_only"),
                                                              ("then_by", "then_by"))),
    # verdict's route reads the sample as it is now and takes no snapshot.
    ("snapshot", "snapshot", frozenset({SamplesView.TASK_LIST, SamplesView.TASK_HISTORY, SamplesView.DATASET_SCORES})),
)

#: Each view: the arguments it needs, and its read.
READS: dict[SamplesView, tuple[tuple[str, ...], Callable[[Any, SamplesQuery], dict]]] = {
    SamplesView.TASK_LIST: (("run",), _list_task_totals),
    SamplesView.TASK_HISTORY: (("run", "task"), _read_task_history),
    SamplesView.DATASET_SCORES: (("run",), _read_dataset_scores),
    SamplesView.TOKENS: (("sample",), lambda c, q: c.get_sample_tokens(q.sample, start=q.start, end=q.end)),
    SamplesView.HARDWARE: (("sample",), lambda c, q: c.get_sample_hardware(q.sample)),
    SamplesView.FAILURES: (("run", "step"), lambda c, q: c.get_step_failures(q.run, step=q.step,
                                                                              split=q.split or None)),
    SamplesView.VERDICT: (("sample",), lambda c, q: c.get_sample_verdict(q.sample)),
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
    SamplesView.BEST_CHECKPOINT: (("run", "metric"), lambda c, q: c.get_best_checkpoint(
        q.run, q.metric, mode=q.mode or "max")),
    SamplesView.POINTS: ((), _read_points),
    SamplesView.POINTS_CAPTURE: (("run",), lambda c, q: c.get_sample_points_capture(q.run)),
}
#: `/episode-task-totals` takes `limit` up to 500.
VIEWS = ViewTable(tool="samples", reads=READS, page_arguments=_PAGE_ARGUMENTS, limits={SamplesView.TASK_LIST: 500})


class SamplesToolMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into ResearchReadService."""

    def read_samples(self, view: SamplesView, query: SamplesQuery) -> dict:
        """One view's answer, as its route gives it (rl-next W34, D49, D61). `turns` off view=show is refused, never
        read as the whole."""
        view = SamplesView(view)
        if isinstance(query.step, str):
            raise ToolError(f"`step` is a step number; `step=all` reads every step on `episodes` view=list, not "
                            f"samples view={view.value}")
        if query.turns and view is not SamplesView.SHOW:
            raise ToolError(f"`turns` reads some turns of one sample: use view=show with `sample`, not "
                            f"view={view.value}")
        answer = VIEWS.read(self.source.client, view, query)
        if view in (SamplesView.TASKS, SamplesView.TASK_LIST) and _is_default_population(query) and not query.cursor:
            answer = add_split_note(self.source.client, query.run, answer, rows="tasks", how="read with `split` `eval`")
        return self._envelope(answer, next_cursor=answer.pop("next_cursor", None))
