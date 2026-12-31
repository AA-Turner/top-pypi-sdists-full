"""SampleReadsMixin, Client's methods: the sample store's reads (samples, one sample, compare, stats, capture,
weights, tasks, logs, tokens, best checkpoint), each a dict as the route answers it, and SamplesResource
(client.samples), the same reads as the contract's models (twin: app/runs/samples). A sample is one saved row."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from probe.generated.api_paths import (
    RUN_CHECKPOINTS_BEST,
    RUN_SAMPLES,
    RUN_SAMPLES_CAPTURE,
    RUN_SAMPLES_EXPORT,
    RUN_SAMPLES_FAILURES,
    RUN_SAMPLES_STATS,
    RUN_SAMPLES_WEIGHTS,
    RUN_TASK,
    RUN_TASKS,
    RUN_TASK_CURVE,
    RUN_TASK_SAMPLES,
    SAMPLE,
    SAMPLES_COMPARE,
    SAMPLE_HARDWARE,
    SAMPLE_LOGS,
    SAMPLE_TOKENS,
    SAMPLE_TURNS,
    SAMPLE_VERDICT,
)

from ...resource import Resource

#: What a scored rollout with no pass/fail says to do (H3): a mark for new runs, an edit for this one.
NO_PASS_FAIL_FIX = ("no check and no pass mark: `PROBE_PASS_MARK` for new runs; "
                    '`probe run edit RUN set_pass_mark --mark X --reason "…"` for this one (`--yes` applies)')

if TYPE_CHECKING:
    from .....generated.samples import (
        BestCheckpoint,
        Capture,
        SampleCompare,
        SampleList,
        SampleLog,
        SampleOut,
        SampleStats,
        SampleTokens,
        TaskCurve,
        TaskDetail,
        TaskList,
        WeightList,
    )
    from .....generated.samples.episodes import BranchTurns
    from .....generated.samples.failures import RolloutVerdict, StepFailures


def _build_query(**values: Any) -> dict[str, Any]:
    """Query parameters with None dropped and lists joined by commas (`by=step,result`); a tuple is
    a repeated parameter (`at=...&at=...`)."""
    query: dict[str, Any] = {}
    for name, value in values.items():
        if value is None or value == [] or value == ():
            continue
        if isinstance(value, bool):
            query[name] = "true" if value else "false"
        elif isinstance(value, tuple):
            query[name] = [str(item) for item in value]
        elif isinstance(value, list):
            query[name] = ",".join(str(item) for item in value)
        else:
            query[name] = value
    return query


def _build_where(where: Mapping[str, Any] | Iterable[str] | None) -> list[str] | None:
    """`--where scenario.set=P2` filters as the routes take them: `key:value` items."""
    if where is None:
        return None
    if isinstance(where, Mapping):
        return [f"{key}:{value}" for key, value in where.items()]
    return [item.replace("=", ":", 1) if ":" not in item else item for item in where]


def _build_sample_query(*, task_id: str | None = None, where: Any = None, include: Iterable[str] | None = None,
                        **values: Any) -> dict[str, Any]:
    """The filters every sample read shares, as the routes take them (`include=rewound` is `include_rewound`)."""
    wanted = list(include or ())
    return _build_query(
        **values,
        task=task_id,
        where=_build_where(where),
        include=[item for item in wanted if item != "rewound"],
        include_rewound=True if "rewound" in wanted else None,
    )


def _get_contract():
    """The sample contract's models, imported on first typed read (about 80 ms)."""
    from .....generated import samples

    return samples


def _quote(value: str) -> str:
    return quote(str(value), safe="")


def add_pass_fail_fix(verdict: dict) -> dict:
    """A verdict as the server sent it, with `next`: the fix (H3), only when the server says no check and no mark
    judged it (`verdict_source` `none`, `pass_mark` None) and it holds a finite, graded reward (grade status graded
    or absent; an errored one too: the rule judges a valid reward whatever broke). An older server that sends no
    `verdict_source` gets no fix: never guessed."""
    from .....generated.samples.episodes import VerdictSource
    from .....generated.samples.evidence.evidence import GradeStatus

    reward = verdict.get("reward")
    is_scored = isinstance(reward, (int, float)) and not isinstance(reward, bool) and math.isfinite(reward)
    is_graded = verdict.get("grade_status") in (None, GradeStatus.GRADED)
    if (verdict.get("verdict_source") == VerdictSource.NONE and verdict.get("pass_mark") is None and is_scored
            and is_graded):
        verdict.setdefault("next", NO_PASS_FAIL_FIX)
    return verdict


class SampleReadsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def list_samples(
        self,
        run_id: str,
        *,
        step: int | None = None,
        step_from: int | None = None,
        step_to: int | None = None,
        split: str | None = None,
        result: str | None = None,
        outcome: str | None = None,
        reward: float | None = None,
        task_id: str | None = None,
        where: Mapping[str, Any] | Iterable[str] | None = None,
        include: Iterable[str] | None = None,
        stale_after: str | None = None,
        grep: str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> dict:
        """`GET /v1/runs/{id}/samples`: a page of sample rows (`SampleList`), the response cut to
        4 KiB. ``include``: `dropped`, and `rewound` for the abandoned sample; ``stale_after``: the
        in-flight rows silent this long (`10m`); ``grep``: text in the response, turns or log tail."""
        query = _build_sample_query(
            step=step, step_from=step_from, step_to=step_to, split=split, result=result, outcome=outcome,
            reward=reward, task_id=task_id, where=where, include=include, stale_after=stale_after, grep=grep,
            cursor=cursor, limit=limit,
        )
        return self.transport.get(RUN_SAMPLES.format(run_ref=_quote(run_id)), params=query)

    def export_samples(
        self,
        run_id: str,
        *,
        export_format: str = "probe",
        cursor: str | None = None,
        **filters: Any,
    ) -> dict:
        """`GET /v1/runs/{id}/samples/export`: a page of the run's samples whole (`SampleExportPage`: `items`,
        `next_cursor`, `skipped`), up to 100, ``export_format`` `probe` (list rows with complete turns) or `atif`
        (ATIF trajectories). ``filters`` are `list_samples`'s; the population is the list's. A server older than
        the route answers 404 (`NotFoundError`)."""
        query = _build_sample_query(cursor=cursor, **filters)
        query["format"] = export_format
        return self.transport.get(RUN_SAMPLES_EXPORT.format(run_ref=_quote(run_id)), params=query)

    def get_sample_hardware(self, sample_id: str) -> dict:
        return self.transport.get(SAMPLE_HARDWARE.format(sample_id=_quote(sample_id)))

    def get_sample(self, sample_id: str) -> dict:
        """`GET /v1/samples/{id}`: one merged sample, its text whole (`SampleOut`)."""
        return self.transport.get(SAMPLE.format(sample_id=_quote(sample_id)))

    def get_sample_log(self, sample_id: str) -> dict:
        """`GET /v1/samples/{id}/logs`: one sample's full log (`SampleLog`)."""
        return self.transport.get(SAMPLE_LOGS.format(sample_id=_quote(sample_id)))

    def get_sample_tokens(self, sample_id: str, *, start: int | None = None, end: int | None = None) -> dict:
        """`GET /v1/samples/{id}/tokens`: a slice of its per-token arrays (`SampleTokens`)."""
        query = _build_query(start=start, end=end)
        return self.transport.get(SAMPLE_TOKENS.format(sample_id=_quote(sample_id)), params=query)

    def get_sample_turns(self, sample_id: str, *, start: int | None = None, end: int | None = None) -> dict:
        """`GET /v1/samples/{id}/turns`: a window of one sample's turns whole, ``start`` to ``end`` (exclusive, at
        most 50), with `next_start` (`BranchTurns`); a start past the last turn is 422 (`ValidationError`)."""
        query = _build_query(start=start, end=end)
        return self.transport.get(SAMPLE_TURNS.format(sample_id=_quote(sample_id)), params=query)

    def get_step_failures(self, run_id: str, *, step: int, split: str | None = None) -> dict:
        """`GET /v1/runs/{id}/samples/failures`: why one step's rollouts failed (`StepFailures`): reasons with counts,
        the run's top reasons, each task's trend and each failed rollout's reason. ``split``: train (default) or eval."""
        query = _build_query(step=step, split=split)
        return self.transport.get(RUN_SAMPLES_FAILURES.format(run_ref=_quote(run_id)), params=query)

    def get_sample_verdict(self, sample_id: str) -> dict:
        """`GET /v1/samples/{id}/verdict`: why the rollout this sample belongs to passed or failed (`RolloutVerdict`);
        any sample of a multi-sample rollout answers its grade sample's verdict, named by `sample_id`. With no pass/fail
        on a scored rollout, `next` names the fix (`add_pass_fail_fix`)."""
        return add_pass_fail_fix(dict(self.transport.get(SAMPLE_VERDICT.format(sample_id=_quote(sample_id)))))

    def compare_samples(
        self,
        task_id: str,
        at: Iterable[str],
        *,
        match: Iterable[str] | None = None,
        split: str | None = None,
    ) -> dict:
        """`GET /v1/samples/compare`: one task instance at each ``at`` (`RUN@step:0`,
        `RUN@version:41`, `RUN@checkpoint:best(eval/val)`), as `SampleCompare`."""
        query = _build_query(task=task_id, at=tuple(at), match=tuple(match or ()), split=split)
        return self.transport.get(SAMPLES_COMPARE, params=query)

    def get_sample_stats(
        self,
        run_ids: str | Iterable[str],
        *,
        by: Iterable[str] = ("step",),
        measure: Iterable[str] = ("mean_reward", "count"),
        where: Mapping[str, Any] | Iterable[str] | None = None,
        pass_rule: str | None = None,
        include: Iterable[str] | None = None,
        split: str | None = None,
        task: str | None = None,
        evidence_snapshot: str | None = None,
        should_pin_snapshot: bool = False,
    ) -> dict:
        """`GET /v1/runs/{id}/samples/stats`: grouped measures (`SampleStats`). Several runs read
        side by side (`runs=a,b`). `task`: one task instance's samples (its id). With
        `should_pin_snapshot`, one run's answer carries its `evidence_snapshot` (none if the run
        moved during the read); given back, a read is that moment's or a 409."""
        runs = [run_ids] if isinstance(run_ids, str) else list(run_ids)
        query = _build_query(
            by=list(by),
            measure=list(measure),
            where=_build_where(where),
            **{"pass": pass_rule},
            include=list(include or ()),
            split=split,
            task=task,
            evidence_snapshot=evidence_snapshot,
            pin_snapshot=should_pin_snapshot or None,
            runs=runs if len(runs) > 1 else None,
        )
        return self.transport.get(RUN_SAMPLES_STATS.format(run_ref=_quote(runs[0])), params=query)

    def get_sample_capture(self, run_id: str) -> dict:
        """`GET /v1/runs/{id}/samples/capture`: is the capture complete? Yes or no, with the first
        reasons (`Capture`)."""
        return self.transport.get(RUN_SAMPLES_CAPTURE.format(run_ref=_quote(run_id)))

    def list_weight_versions(self, run_id: str) -> dict:
        """`GET /v1/runs/{id}/samples/weights`: every weight push and its checkpoint (`WeightList`)."""
        return self.transport.get(RUN_SAMPLES_WEIGHTS.format(run_ref=_quote(run_id)))

    def list_sample_tasks(
        self,
        run_id: str,
        *,
        sort: str | None = None,
        split: str | None = None,
        where: Mapping[str, Any] | Iterable[str] | None = None,
        runs: Iterable[str] | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        task: str | None = None,
    ) -> dict:
        """`GET /v1/runs/{id}/tasks`: the run's task instances with their totals (`TaskList`); `split` train (the
        default), eval or sft; `task` one task instance (its id)."""
        query = _build_query(
            sort=sort, split=split, where=_build_where(where), runs=list(runs or ()), cursor=cursor, limit=limit,
            task=task,
        )
        return self.transport.get(RUN_TASKS.format(run_ref=_quote(run_id)), params=query)

    def get_sample_task(self, run_id: str, task_id: str) -> dict:
        """`GET /v1/runs/{id}/tasks/{task_id}`: what the task is, with its totals (`TaskDetail`)."""
        return self.transport.get(RUN_TASK.format(run_ref=_quote(run_id), task_id=_quote(task_id)))

    def list_task_samples(
        self, run_id: str, task_id: str, *, split: str | None = None, cursor: str | None = None
    ) -> dict:
        """`GET /v1/runs/{id}/tasks/{task_id}/samples`: every sample of one task (`SampleList`); `split` train, eval
        or sft (default train, or eval on a run with no train samples)."""
        query = _build_query(split=split, cursor=cursor)
        return self.transport.get(RUN_TASK_SAMPLES.format(run_ref=_quote(run_id), task_id=_quote(task_id)), params=query)

    def get_task_curve(
        self,
        run_id: str,
        task_id: str,
        *,
        measure: Iterable[str] = ("mean_reward", "min", "max", "count"),
        runs: Iterable[str] | None = None,
        split: str | None = None,
    ) -> dict:
        """`GET /v1/runs/{id}/tasks/{task_id}/curve`: one point per step, per run (`TaskCurve`); `split` train (the
        default), eval or sft."""
        query = _build_query(measure=list(measure), runs=list(runs or ()), split=split)
        return self.transport.get(RUN_TASK_CURVE.format(run_ref=_quote(run_id), task_id=_quote(task_id)), params=query)

    def get_best_checkpoint(self, run_id: str, metric: str, *, mode: str = "max", is_from_evals: bool = False) -> dict:
        """`GET /v1/runs/{id}/checkpoints/best`: the checkpoint whose step's value of ``metric`` is
        best, with its lineage (`BestCheckpoint`). Never a guess: a named metric. ``is_from_evals``:
        read it from the eval runs that used each checkpoint, not from this run's own points."""
        query = _build_query(metric=metric, mode=mode, from_evals=is_from_evals or None)
        return self.transport.get(RUN_CHECKPOINTS_BEST.format(run_ref=_quote(run_id)), params=query)


class SamplesResource(Resource):
    """`client.samples`: the sample reads as the contract's models (`probe.generated.samples`)."""

    def get_hardware(self, sample_id: str):
        """Recorded serving GPU observations for exactly this sample."""
        from probe.generated.samples.hardware import SampleHardware

        return self._to_model(SampleHardware, self._client.get_sample_hardware(sample_id))

    __slots__ = ()

    def list(self, run_id: str, **filters: Any) -> "SampleList":
        """A page of a run's samples (`Client.list_samples`)."""
        return self._to_model(_get_contract().SampleList, self._client.list_samples(run_id, **filters))

    def get(self, sample_id: str) -> "SampleOut":
        return self._to_model(_get_contract().SampleOut, self._client.get_sample(sample_id))

    def get_log(self, sample_id: str) -> "SampleLog":
        return self._to_model(_get_contract().SampleLog, self._client.get_sample_log(sample_id))

    def get_tokens(self, sample_id: str, *, start: int | None = None, end: int | None = None) -> "SampleTokens":
        return self._to_model(_get_contract().SampleTokens, self._client.get_sample_tokens(sample_id, start=start, end=end))

    def compare(self, task_id: str, at: Iterable[str], **options: Any) -> "SampleCompare":
        return self._to_model(_get_contract().SampleCompare, self._client.compare_samples(task_id, at, **options))

    def get_stats(self, run_ids: str | Iterable[str], **options: Any) -> "SampleStats":
        return self._to_model(_get_contract().SampleStats, self._client.get_sample_stats(run_ids, **options))

    def get_capture(self, run_id: str) -> "Capture":
        return self._to_model(_get_contract().Capture, self._client.get_sample_capture(run_id))

    def list_weights(self, run_id: str) -> "WeightList":
        return self._to_model(_get_contract().WeightList, self._client.list_weight_versions(run_id))

    def list_tasks(self, run_id: str, **options: Any) -> "TaskList":
        return self._to_model(_get_contract().TaskList, self._client.list_sample_tasks(run_id, **options))

    def get_task(self, run_id: str, task_id: str) -> "TaskDetail":
        return self._to_model(_get_contract().TaskDetail, self._client.get_sample_task(run_id, task_id))

    def list_task_samples(
        self, run_id: str, task_id: str, *, split: str | None = None, cursor: str | None = None
    ) -> "SampleList":
        return self._to_model(_get_contract().SampleList,
                              self._client.list_task_samples(run_id, task_id, split=split, cursor=cursor))

    def get_task_curve(self, run_id: str, task_id: str, **options: Any) -> "TaskCurve":
        return self._to_model(_get_contract().TaskCurve, self._client.get_task_curve(run_id, task_id, **options))

    def get_sample_turns(self, sample_id: str, *, start: int | None = None, end: int | None = None) -> "BranchTurns":
        """A window of one sample's turns (`Client.get_sample_turns`)."""
        from probe.generated.samples.episodes import BranchTurns

        return self._to_model(BranchTurns, self._client.get_sample_turns(sample_id, start=start, end=end))

    def get_step_failures(self, run_id: str, *, step: int, split: str | None = None) -> "StepFailures":
        """Why one step's rollouts failed (`Client.get_step_failures`)."""
        from probe.generated.samples.failures import StepFailures

        return self._to_model(StepFailures, self._client.get_step_failures(run_id, step=step, split=split))

    def get_sample_verdict(self, sample_id: str) -> "RolloutVerdict":
        """The verdict of the rollout a sample belongs to (`Client.get_sample_verdict`)."""
        from probe.generated.samples.failures import RolloutVerdict

        return self._to_model(RolloutVerdict, self._client.get_sample_verdict(sample_id))

    def get_best_checkpoint(self, run_id: str, metric: str, **options: Any) -> "BestCheckpoint":
        return self._to_model(_get_contract().BestCheckpoint, self._client.get_best_checkpoint(run_id, metric, **options))
