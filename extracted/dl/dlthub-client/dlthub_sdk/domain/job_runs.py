"""Job runs: one execution of a job, and its outcome."""

from __future__ import annotations

# Python internals
from collections.abc import AsyncIterable, Awaitable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, overload
from uuid import UUID

# Current package
from dlthub_sdk._glue.base import Collection, Entity
from dlthub_sdk._glue.context import Async, Listing, M, Sync, _Ctx
from dlthub_sdk._glue.enums import EntityKind, StrEnum
from dlthub_sdk.domain import _narrow
from dlthub_sdk.domain.logs import LogLine

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.api.models import (
        CancelJobRunsResponse,
        DetailedJobRunResponse,
        ExternalJobRunResponse,
        ExternalRunDetails as ExternalRunDetailsPayload,
        PipelineRunSummaryResponse,
    )

    #: A get and a list answer the detailed run; an external run's reports answer
    #: the same fields and its bootstrap.
    JobRunPayload = DetailedJobRunResponse | ExternalJobRunResponse
    # Current package
    from dlthub_sdk._gen.telemetry.models import (
        JobResultResponse,
        JobResultTraceResponse,
    )


class JobRunStatus(StrEnum):
    """The state of a job run."""

    PENDING = "pending"
    """Accepted, not yet started."""
    STARTING = "starting"
    """The runtime places it on a compute backend."""
    RUNNING = "running"
    """The job run is in progress."""
    CANCELLING = "cancelling"
    """A cancel was requested and is not yet effective."""
    COMPLETED = "completed"
    """The job run succeeded."""
    FAILED = "failed"
    """The job run failed."""
    CANCELLED = "cancelled"
    """Stopped on request, or because it exceeded its maximum run time."""
    SKIPPED = "skipped"
    """The runtime recorded it but did not run it. The runtime normally reports a
    declined start through :class:`TriggerStatus` and creates no job run.
    """
    UNKNOWN = "unknown"
    """A status that this SDK version does not know."""


#: The statuses that a job run never leaves. Any other status can still change.
TERMINAL_STATUSES = frozenset(
    {
        JobRunStatus.COMPLETED,
        JobRunStatus.FAILED,
        JobRunStatus.CANCELLED,
        JobRunStatus.SKIPPED,
    }
)

#: The terminal statuses that did not succeed. SKIPPED is terminal but not a
#: failure: nothing was attempted.
FAILED_STATUSES = frozenset({JobRunStatus.FAILED, JobRunStatus.CANCELLED})


@dataclass(frozen=True)
class PipelineRunSummary:
    """One dlt pipeline that a job run ran, as telemetry reported it.

    A job run runs every pipeline that its job calls, so a job that loads two
    sources reports two. A job run carries one entry per dlt pipeline name that it
    reported. A pipeline that ran more than once shows its latest report.
    Telemetry adds an entry after the pipeline reports. A new job run has no
    entries yet. A job run whose job never reached a pipeline never gets one.
    """

    pipeline_name: str
    """Name of the dlt pipeline."""
    pipeline_run_id: str | None
    """Telemetry ID of the pipeline run."""
    transaction_id: str | None
    """Transaction ID of the pipeline run."""
    destination_name: str | None
    """Name of the destination the pipeline wrote to."""
    dataset_name: str | None
    """Name of the dataset the pipeline wrote to."""
    # doc: sdk
    status: str | None
    """What the pipeline run ended as. Free-form: it is dlt's own wording, not
    :class:`JobRunStatus`.
    """
    total_rows: int | None
    """Total number of rows loaded by the pipeline."""
    duration_ms: int | None
    """Duration of the pipeline run in milliseconds."""
    started_at: datetime | None
    """When the pipeline run started."""
    finished_at: datetime | None
    """When the pipeline run finished."""

    @staticmethod
    def _from_payload(payload: PipelineRunSummaryResponse) -> PipelineRunSummary:
        return PipelineRunSummary(
            pipeline_name=payload.pipeline_name,
            pipeline_run_id=(
                str(payload.pipeline_run_id)
                if isinstance(payload.pipeline_run_id, UUID)
                else None
            ),
            transaction_id=_narrow.text(payload.transaction_id),
            destination_name=_narrow.text(payload.destination_name),
            dataset_name=_narrow.text(payload.dataset_name),
            status=_narrow.text(payload.status),
            total_rows=_narrow.whole(payload.total_rows),
            duration_ms=_narrow.whole(payload.duration_ms),
            started_at=_narrow.moment(payload.started_at),
            finished_at=_narrow.moment(payload.finished_at),
        )


@dataclass(frozen=True)
class ExternalRunDetails:
    """What an external runner reports about a run it executed; shown, never billed."""

    logs_url: str | None = None
    """The run's logs on the external runner."""
    job_run_url: str | None = None
    """The run's page on the external runner."""
    error: str | None = None
    """Why the run failed, as the external runner reported it."""
    # doc: sdk
    extra: Mapping[str, Any] = field(default_factory=dict)
    """Any further keys the external runner reported, as JSON values; shown as is."""

    @staticmethod
    def _from_payload(payload: ExternalRunDetailsPayload) -> ExternalRunDetails:
        return ExternalRunDetails(
            logs_url=_narrow.text(payload.logs_url),
            job_run_url=_narrow.text(payload.job_run_url),
            error=_narrow.text(payload.error),
            extra=dict(payload.additional_properties),
        )

    def _to_wire(self) -> dict[str, Any]:
        named = {
            "logs_url": self.logs_url,
            "job_run_url": self.job_run_url,
            "error": self.error,
        }
        return {**self.extra, **{k: v for k, v in named.items() if v is not None}}


@dataclass(frozen=True)
class CancelledRun:
    """One job run that a bulk cancel stopped."""

    job_ref: str
    """Job reference of the cancelled run."""
    job_run_id: str
    """ID of the cancelled run."""
    job_run_number: int
    """Number of the run within its job; numbers repeat across jobs."""
    previous_status: JobRunStatus
    """Status of the run when the cancel request arrived."""


@dataclass(frozen=True)
class CancelReport:
    """What a bulk cancel did."""

    cancelled: tuple[CancelledRun, ...]
    """The job runs asked to stop, now cancelling. In a dry run, the job runs that the
    call selects.
    """
    not_running: tuple[str, ...]
    """Job refs that had nothing to stop, which is not an error."""

    @staticmethod
    def _from_payload(
        _ctx: _Ctx[Any], payload: CancelJobRunsResponse, job_refs: Sequence[str]
    ) -> CancelReport:
        cancelled = tuple(
            CancelledRun(
                job_ref=item.job_ref,
                job_run_id=str(item.job_run_id),
                job_run_number=item.job_run_number,
                previous_status=JobRunStatus(str(item.previous_status)),
            )
            for item in payload.succeeded
        )
        stopped = {run.job_ref for run in cancelled}
        return CancelReport(
            cancelled=cancelled,
            not_running=tuple(ref for ref in job_refs if ref not in stopped),
        )


@dataclass(frozen=True)
class JobResultTrace:
    """The whole job result that a job run delivered, as the job sent it.

    :class:`JobResult` carries the summary fields. This class carries the whole
    result as the job delivered it. This is where the tool calls of an agent run
    are, per turn.
    """

    job_run_id: str
    """The job run that declared it."""
    result: Mapping[str, Any]
    """The result exactly as delivered: the declared output and, for an agent job,
    its agent trace (turns, tool calls, token counts, stop reason). The runtime
    stores it verbatim and declares no shape for it, so the SDK leaves it opaque.
    """


@dataclass(frozen=True)
class JobResult:
    """The structured result that a job run declared.

    A job run yields at most one, and most do not. A plain pipeline job declares
    none, and an agent job reports its own outcome here. The agent fields are
    ``None`` for any other kind of result.
    """

    job_run_id: str
    """Job run that declared the result."""
    job_ref: str
    """The job that declared the result."""
    result_type: str
    """`job.{category}.{name}`, for example `job.background_agent.{name}`."""
    engine_version: int
    """Result format version; 1 when not declared."""
    result: Any
    """The job's declared output. Shape is job-defined."""
    agent_status: str | None
    """The agent's self-report, which may legitimately disagree with the run's own
    status: a failed agent inside a succeeded run is normal.
    """
    summary: str | None
    """Model-authored markdown, unbounded. Untrusted — render as user content."""
    model: str | None
    """Model the agent ran with. `None` when the result carries no agent trace, as for
    non-agent jobs.
    """
    loop_type: str | None
    """Agent loop that ran. `None` when the result carries no agent trace, as for
    non-agent jobs.
    """
    input_tokens: int | None
    """Input tokens the agent used. `None` when the result carries no agent trace, as
    for non-agent jobs.
    """
    output_tokens: int | None
    """Output tokens the agent used. `None` when the result carries no agent trace, as
    for non-agent jobs.
    """
    total_tokens: int | None
    """Total tokens the agent used. `None` when the result carries no agent trace, as
    for non-agent jobs.
    """
    cost_usd: str | None
    """Cost in USD the agent reported, as a decimal string. `None` when the result
    carries no agent trace, as for non-agent jobs.
    """
    turn_count: int | None
    """Number of turns the agent took. `None` when the result carries no agent trace, as
    for non-agent jobs.
    """
    stop_reason: str | None
    """Why the agent stopped. `None` when the result carries no agent trace, as for
    non-agent jobs.
    """
    created_at: datetime
    """When the result was first stored, UTC."""
    updated_at: datetime
    """When the result was last stored, UTC."""

    @staticmethod
    def _from_payload(_ctx: _Ctx[Any], payload: JobResultResponse) -> JobResult:
        return JobResult(
            job_run_id=str(payload.job_run_id),
            job_ref=payload.job_ref,
            result_type=payload.result_type,
            engine_version=payload.engine_version,
            result=_narrow.data(payload.result),
            agent_status=_narrow.text(payload.agent_status),
            summary=_narrow.text(payload.summary),
            model=_narrow.text(payload.model),
            loop_type=_narrow.text(payload.loop_type),
            input_tokens=_narrow.whole(payload.input_tokens),
            output_tokens=_narrow.whole(payload.output_tokens),
            total_tokens=_narrow.whole(payload.total_tokens),
            cost_usd=_narrow.text(payload.cost_usd),
            turn_count=_narrow.whole(payload.turn_count),
            stop_reason=_narrow.text(payload.stop_reason),
            created_at=payload.created_at,
            updated_at=payload.updated_at,
        )


@dataclass(frozen=True, repr=False)
class JobRun(Entity[M]):
    """One execution of a job."""

    number: int
    """Number of the run within its job, counting up from 1; numbers repeat across jobs.
    """
    id: str
    """Unique ID (a UUID)."""
    job_ref: str
    """Canonical job reference, unique per workspace."""
    status: JobRunStatus
    """The status of the run."""
    trigger: str
    """The trigger the run fired with, e.g. `schedule:0 8 * * *`, `manual:jobs.my_job`,
    `job.success:jobs.upstream`.
    """
    profile: str
    """The name of the profile that was used for the run."""
    started_at: datetime | None
    """When the run started; `None` until it has. While an external run is running, when
    its external runner reported the start.
    """
    finished_at: datetime | None
    """When the run finished; `None` until it has."""
    duration_seconds: float | None
    """Duration of the run in seconds, possibly fractional; `None` until it has
    finished.
    """
    max_run_time_seconds: int | None
    """Maximum allowed run duration in seconds for this job version."""
    interval_start: datetime | None
    """Start of the interval the run processes; `None` for a job without intervals."""
    interval_end: datetime | None
    """End of the interval the run processes; `None` for a job without intervals."""
    pipeline_run_summaries: tuple[PipelineRunSummary, ...]
    """One entry per dlt pipeline name the run reported; a pipeline that ran more than
    once shows its latest report. In no particular order, and empty until telemetry
    has received the reports.
    """
    previous_job_run_id: str | None
    """The upstream run whose completion started this one, through a `job.success:` /
    `job.fail:` trigger or a freshness dependency; `None` for a run started manually,
    by its own schedule, or by a trigger request.
    """
    external_id: str | None
    """The run's id on the external runner that ran it, e.g. a Snowflake job service;
    `None` for a run dltHub started.
    """
    external_details: ExternalRunDetails | None
    """What the external runner reported about the run; `None` for a run dltHub started.
    """
    created_at: datetime
    """When it was created."""

    _identity = ("number", "id")
    _kind = EntityKind.JOB_RUN

    @property
    def finished(self) -> bool:
        """Whether the status can no longer change.

        Returns:
            True when the job run is in a terminal status.
        """
        return self.status in TERMINAL_STATUSES

    @property
    def failed(self) -> bool:
        """Whether the job run finished without success.

        A SKIPPED job run is finished but not failed: the runtime attempted nothing.

        Returns:
            True when the job run is in a terminal status other than COMPLETED or
            SKIPPED.
        """
        return self.status in FAILED_STATUSES

    @overload
    def cancel(self: JobRun[Sync]) -> JobRun[Sync]: ...

    @overload
    def cancel(self: JobRun[Async]) -> Awaitable[JobRun[Async]]: ...

    def cancel(self) -> JobRun[Any] | Awaitable[JobRun[Any]]:
        """Ask the runtime to stop this job run.

        The job run moves to ``CANCELLING`` first, and to ``CANCELLED`` when it
        stops. A failed job run that is waiting to retry stays failed, and the
        retry does not start.

        Returns:
            A fresh snapshot, usually ``CANCELLING`` and not ``CANCELLED``. Async
            mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request, for example because the
                job run already finished with no retry waiting. `message`, `code`
                and `fields` say why.
            Conflict: The current state does not allow the call, for example an
                archived workspace. `code` and `message` say why.
            NotFound: The job run no longer exists.
        """
        workspace_id = self._ctx.require_workspace()
        run_id = self.id
        return self._ctx.run(
            lambda t: t.cancel_run(workspace_id=workspace_id, run_id=run_id),
            JobRun._from_payload,
        )

    @overload
    def logs(self: JobRun[Sync]) -> Iterable[LogLine]: ...

    @overload
    def logs(self: JobRun[Async]) -> AsyncIterable[LogLine]: ...

    def logs(self) -> Iterable[LogLine] | AsyncIterable[LogLine]:
        """Read the stored log of the job run, oldest line first.

        Lines arrive as the body does, so a long log is never held whole. The
        runtime stores the complete log after the job run ends. Until then, this
        call raises. :meth:`stream_logs` follows a live job run. Errors from the
        runtime raise when the iteration starts, not in this call.

        Returns:
            An iterable of log lines. Async mode returns an async iterable.

        Raises:
            NotFound: The job run has no stored log, because it does not exist or
                because the runtime did not store the complete log yet.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        run_id = self.id
        return self._ctx.stream(
            lambda t: t.read_logs(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                run_id=run_id,
            ),
            LogLine._from_payload,
        )

    @overload
    def stream_logs(
        self: JobRun[Sync], *, follow: bool = True
    ) -> Iterable[LogLine]: ...

    @overload
    def stream_logs(
        self: JobRun[Async], *, follow: bool = True
    ) -> AsyncIterable[LogLine]: ...

    def stream_logs(
        self, *, follow: bool = True
    ) -> Iterable[LogLine] | AsyncIterable[LogLine]:
        """Follow the log of the job run live, until it reaches a terminal status.

        It reads the live log, so it works while the job run is active and stops
        when the job run ends. The runtime waits up to about a minute for a backend
        that did not start to report yet. Errors from the runtime raise when the
        iteration starts, not in this call.

        Args:
            follow: Whether to read until the job run ends. False replays the
                reported lines and stops. The runtime does not mark the end, so a
                slow producer can end it early.

        Returns:
            An iterable of log lines. Async mode returns an async iterable.

        Raises:
            ApiError: The runtime did not follow this job run. The job run is
                unknown, its backend never reported, its backend has no live
                logs, or the stream failed. The runtime reports this inside a
                successful response, so the error can come after some lines.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        run_id = self.id
        return self._ctx.stream(
            lambda t: t.stream_logs(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                run_id=run_id,
                follow=follow,
            ),
            LogLine._from_payload,
        )

    @overload
    def wait(self: JobRun[Sync], *, timeout: float | None = None) -> JobRun[Sync]: ...

    @overload
    def wait(
        self: JobRun[Async], *, timeout: float | None = None
    ) -> Awaitable[JobRun[Async]]: ...

    def wait(
        self, *, timeout: float | None = None
    ) -> JobRun[Any] | Awaitable[JobRun[Any]]:
        """Poll until the job run stops changing, and return its final state.

        It stops at any terminal status, so a failed or cancelled job run returns
        and does not raise. :attr:`status` tells which status it is. It checks
        about every second at first, then backs off to every ten seconds. A short
        job run returns almost at once, and a long one costs few requests.

        Args:
            timeout: The most seconds to wait. ``None``, the default, waits until
                the job run ends.

        Returns:
            A snapshot in a terminal status. Async mode returns an awaitable.

        Raises:
            NotFound: The job run no longer exists.
            ScopeMissing: No workspace in scope.
            ValueError: A negative ``timeout``.
            WaitTimeout: The job run was still active at the deadline. Nothing
                cancels it, so a retry of the wait is safe.
        """
        workspace_id = self._ctx.require_workspace()
        run_id = self.id
        return self._ctx.poll(
            lambda t: t.get_run(workspace_id=workspace_id, run_id=run_id),
            JobRun._from_payload,
            lambda run: run.finished,
            timeout=timeout,
            subject=f"job run {self.number} did not finish",
        )

    @overload
    def result(self: JobRun[Sync]) -> JobResult: ...

    @overload
    def result(self: JobRun[Async]) -> Awaitable[JobResult]: ...

    def result(self) -> JobResult | Awaitable[JobResult]:
        """Read the structured result that this job run declared.

        Returns:
            The result. Async mode returns an awaitable.

        Raises:
            NotFound: The job run declared none. This is the normal case for a job
                that reports no result, and does not mean that the job run is
                missing.
            ScopeMissing: No workspace in scope.
        """
        return JobRuns(self._ctx).result(id=self.id)

    @overload
    def trace(self: JobRun[Sync]) -> JobResultTrace: ...

    @overload
    def trace(self: JobRun[Async]) -> Awaitable[JobResultTrace]: ...

    def trace(self) -> JobResultTrace | Awaitable[JobResultTrace]:
        """Read the whole result that this job run delivered, trace included.

        Returns:
            The whole result. Async mode returns an awaitable.

        Raises:
            ApiError: The result is too large to serve (``code``
                ``job_result_trace_too_large``). :meth:`result` still reads the
                summary fields.
            NotFound: The job run declared no result. This is the normal case for
                a job that reports none, and does not mean that the job run is
                missing.
            ScopeMissing: No workspace in scope.
        """
        return JobRuns(self._ctx).trace(id=self.id)

    @staticmethod
    def _from_payload(ctx: _Ctx[Any], payload: JobRunPayload) -> JobRun[Any]:
        return JobRun._bind(
            ctx,
            JobRun(
                number=payload.number,
                id=str(payload.id),
                job_ref=payload.job.job_ref,
                status=JobRunStatus(str(payload.status)),
                trigger=payload.trigger,
                profile=payload.profile,
                started_at=payload.started_at,
                finished_at=payload.finished_at,
                duration_seconds=payload.duration_seconds,
                max_run_time_seconds=getattr(
                    payload.job_version, "max_run_time_seconds", None
                ),
                interval_start=(
                    payload.interval_start
                    if isinstance(payload.interval_start, datetime)
                    else None
                ),
                interval_end=(
                    payload.interval_end
                    if isinstance(payload.interval_end, datetime)
                    else None
                ),
                pipeline_run_summaries=tuple(
                    PipelineRunSummary._from_payload(summary)
                    for summary in payload.pipeline_run_summaries
                )
                if isinstance(payload.pipeline_run_summaries, list)
                else (),
                previous_job_run_id=(
                    str(payload.previous_job_run_id)
                    if isinstance(payload.previous_job_run_id, UUID)
                    else None
                ),
                external_id=_narrow.text(payload.external_id),
                external_details=(
                    ExternalRunDetails._from_payload(payload.external_details)
                    if payload.external_details
                    else None
                ),
                created_at=payload.created_at,
            ),
        )


class JobRuns(Collection[M]):
    """The job runs of one workspace, or of one job in it."""

    _entity = JobRun

    def _job(self, job_id: str | None) -> str | None:
        return self._ctx.job_id if job_id is None else job_id

    def _listing(
        self, job_id: str | None, number: int | None = None
    ) -> Listing[DetailedJobRunResponse]:
        workspace_id = self._ctx.require_workspace()
        wanted = self._job(job_id)
        return lambda t, limit, offset: t.list_runs(
            workspace_id=workspace_id,
            job_id=wanted,
            number=number,
            limit=limit,
            offset=offset,
        )

    @overload
    def get(self: JobRuns[Sync], *, id: str) -> JobRun[Sync]: ...

    @overload
    def get(self: JobRuns[Async], *, id: str) -> Awaitable[JobRun[Async]]: ...

    def get(self, *, id: str) -> JobRun[Any] | Awaitable[JobRun[Any]]:
        """Return one job run by ID.

        Job runs are addressed by UUID. :meth:`list` with ``number`` finds one by
        its number.

        Args:
            id: The UUID of the job run.

        Returns:
            The job run. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            NotFound: The job run does not exist in this workspace.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        return self._ctx.run(
            lambda t: t.get_run(workspace_id=workspace_id, run_id=id),
            JobRun._from_payload,
        )

    @overload
    def result(self: JobRuns[Sync], *, id: str) -> JobResult: ...

    @overload
    def result(self: JobRuns[Async], *, id: str) -> Awaitable[JobResult]: ...

    def result(self, *, id: str) -> JobResult | Awaitable[JobResult]:
        """Read the declared result of one job run, without reading the job run.

        Args:
            id: The UUID of the job run.

        Returns:
            The result. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            NotFound: The job run does not exist or declared no result. The runtime
                answers the same for both.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        return self._ctx.run(
            lambda t: t.get_job_run_result(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                run_id=id,
            ),
            JobResult._from_payload,
        )

    @overload
    def trace(self: JobRuns[Sync], *, id: str) -> JobResultTrace: ...

    @overload
    def trace(self: JobRuns[Async], *, id: str) -> Awaitable[JobResultTrace]: ...

    def trace(self, *, id: str) -> JobResultTrace | Awaitable[JobResultTrace]:
        """Read the whole result of one job run, without reading the job run.

        Args:
            id: The UUID of the job run.

        Returns:
            The whole result. Async mode returns an awaitable.

        Raises:
            ApiError: The result is too large to serve (``code``
                ``job_result_trace_too_large``). :meth:`result` still reads the
                summary fields.
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            NotFound: The job run does not exist or declared no result. The runtime
                answers the same for both.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()

        def parse(_ctx: _Ctx[Any], payload: JobResultTraceResponse) -> JobResultTrace:
            return JobResultTrace(job_run_id=id, result=payload.to_dict())

        return self._ctx.run(
            lambda t: t.get_job_run_result_trace(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                run_id=id,
            ),
            parse,
        )

    @overload
    def latest(self: JobRuns[Sync], *, job_id: str | None = None) -> JobRun[Sync]: ...

    @overload
    def latest(
        self: JobRuns[Async], *, job_id: str | None = None
    ) -> Awaitable[JobRun[Async]]: ...

    def latest(
        self, *, job_id: str | None = None
    ) -> JobRun[Any] | Awaitable[JobRun[Any]]:
        """Return the latest job run.

        Args:
            job_id: Only the job runs of this job. ``None`` uses the job in scope,
                or else the whole workspace without system jobs such as the
                workspace dashboard.

        Returns:
            The newest job run. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            NotFound: The workspace or the job has no job run yet.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        wanted = self._job(job_id)
        return self._ctx.run(
            lambda t: t.get_latest_run(workspace_id=workspace_id, job_id=wanted),
            JobRun._from_payload,
        )

    @overload
    def count(self: JobRuns[Sync], *, job_id: str | None = None) -> int: ...

    @overload
    def count(self: JobRuns[Async], *, job_id: str | None = None) -> Awaitable[int]: ...

    def count(self, *, job_id: str | None = None) -> int | Awaitable[int]:
        """Return the number of job runs, without reading them.

        Args:
            job_id: Only the job runs of this job. ``None`` uses the job in scope,
                or else the whole workspace without system jobs such as the
                workspace dashboard.

        Returns:
            The count, which saturates at 10,001. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            ScopeMissing: No workspace in scope.
        """
        return self._ctx.count(self._listing(job_id))

    @overload
    def list(
        self: JobRuns[Sync],
        *,
        job_id: str | None = None,
        number: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> Iterable[JobRun[Sync]]: ...

    @overload
    def list(
        self: JobRuns[Async],
        *,
        job_id: str | None = None,
        number: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> AsyncIterable[JobRun[Async]]: ...

    def list(
        self,
        *,
        job_id: str | None = None,
        number: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> Iterable[JobRun[Any]] | AsyncIterable[JobRun[Any]]:
        """Yield job runs newest first, page by page.

        Errors from the runtime raise when the iteration starts, not in this call.

        Args:
            job_id: Only the job runs of this job. ``None`` uses the job in scope,
                or else the whole workspace without system jobs such as the
                workspace dashboard.
            number: Only the job run with this number. Numbers repeat across jobs,
                so this filter needs a job.
            limit: The most items to return. ``None`` returns every item up to
                item 10,100, where the runtime stops paging.
            offset: The number of items that the runtime skips first.

        Returns:
            An iterable of job runs. Async mode returns an async iterable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            ScopeMissing: No workspace in scope.
            ValueError: A negative ``limit`` or ``offset``.
        """
        return self._ctx.page(
            self._listing(job_id, number),
            JobRun._from_payload,
            limit=limit,
            offset=offset,
        )

    @overload
    def cancel_all(
        self: JobRuns[Sync], *, job_refs: Sequence[str], dry_run: bool = False
    ) -> CancelReport: ...

    @overload
    def cancel_all(
        self: JobRuns[Async], *, job_refs: Sequence[str], dry_run: bool = False
    ) -> Awaitable[CancelReport]: ...

    def cancel_all(
        self, *, job_refs: Sequence[str], dry_run: bool = False
    ) -> CancelReport | Awaitable[CancelReport]:
        """Stop the active job runs of the named jobs.

        It addresses jobs, not job runs: it cancels every pending, starting or
        running job run of the named jobs. A ref that names no job, or has no
        active job run, is in ``not_running``.

        Args:
            job_refs: The jobs whose job runs to stop.
            dry_run: Whether to only report the plan. A dry run stops no job run.

        Returns:
            What the call cancelled and what was not running. Async mode returns
            an awaitable.

        Raises:
            ValueError: No job refs were given.
            ScopeMissing: No workspace in scope.
        """
        if not job_refs:
            raise ValueError("pass at least one job ref to cancel")
        workspace_id = self._ctx.require_workspace()
        refs = list(job_refs)
        return self._ctx.run(
            lambda t: t.cancel_runs(
                workspace_id=workspace_id, job_refs=refs, dry_run=dry_run
            ),
            lambda ctx, payload: CancelReport._from_payload(ctx, payload, refs),
        )
