"""External job runs — runs an external runner executes and reports.

A preview: the contract may change before it joins the public API.
"""

from __future__ import annotations

# Python internals
from dataclasses import dataclass, fields
from datetime import datetime
from typing import TYPE_CHECKING, Any, Awaitable, Literal, Mapping, overload

# Current package
from dlthub_sdk._glue.base import Collection
from dlthub_sdk._glue.context import Async, M, Sync, _Ctx
from dlthub_sdk.domain.job_runs import ExternalRunDetails, JobRun, JobRunStatus

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.api.models import ExternalJobRunResponse

#: How an external runner may end a run.
ExternalRunEnd = Literal[
    JobRunStatus.COMPLETED, JobRunStatus.FAILED, JobRunStatus.CANCELLED
]


@dataclass(frozen=True, repr=False)
class ExternalJobRun(JobRun[M]):
    """A run of an externally controlled job, as its external runner reported it.

    Only its external runner ends it, with :meth:`ExternalJobRuns.finish`: dltHub
    refuses :meth:`cancel` for it.
    """

    # doc: sdk
    bootstrap: Mapping[str, Any] | None
    """The document the external runner hands our runner as ``bootstrap.json``,
    written as is; answered only by :meth:`ExternalJobRuns.start`, and `None` once
    the run has ended. It carries the run's credentials: keep it secret.
    """

    @staticmethod
    def _from_external_payload(
        ctx: _Ctx[Any], payload: ExternalJobRunResponse
    ) -> ExternalJobRun[Any]:
        run = JobRun._from_payload(ctx, payload)
        bootstrap = payload.bootstrap
        return ExternalJobRun._bind(
            ctx,
            ExternalJobRun(
                **{f.name: getattr(run, f.name) for f in fields(JobRun)},
                bootstrap=bootstrap.to_dict() if bootstrap else None,
            ),
        )


class ExternalJobRuns(Collection[M]):
    """The runs external runners report in one workspace."""

    _entity = ExternalJobRun

    @overload
    def start(
        self: ExternalJobRuns[Sync],
        *,
        job_ref: str,
        external_id: str,
        started_at: datetime,
        trigger: str,
        dlt_version: str,
        refresh: bool = False,
        previous_job_run_id: str | None = None,
        details: ExternalRunDetails | None = None,
        runner_bootstrap_version: int | None = None,
    ) -> ExternalJobRun[Sync]: ...

    @overload
    def start(
        self: ExternalJobRuns[Async],
        *,
        job_ref: str,
        external_id: str,
        started_at: datetime,
        trigger: str,
        dlt_version: str,
        refresh: bool = False,
        previous_job_run_id: str | None = None,
        details: ExternalRunDetails | None = None,
        runner_bootstrap_version: int | None = None,
    ) -> Awaitable[ExternalJobRun[Async]]: ...

    def start(
        self,
        *,
        job_ref: str,
        external_id: str,
        started_at: datetime,
        trigger: str,
        dlt_version: str,
        refresh: bool = False,
        previous_job_run_id: str | None = None,
        details: ExternalRunDetails | None = None,
        runner_bootstrap_version: int | None = None,
    ) -> ExternalJobRun[Any] | Awaitable[ExternalJobRun[Any]]:
        """Report that an external runner is about to run an externally controlled job.

        Repeating a start with the same ``external_id`` answers the run it
        recorded, so a retried start is safe.

        Args:
            job_ref: The job to run, by its ref.
            external_id: The run's id on the external runner, unique per workspace.
            started_at: When the external runner started the run.
            trigger: What fired the run, e.g. ``manual:<job_ref>``.
            dlt_version: The dlt version installed where the job runs.
            refresh: Whether to start the run as a refresh.
            previous_job_run_id: For a follow-up, the run it follows.
            details: What the external runner reports about the run.
            runner_bootstrap_version: The newest bootstrap version the runner
                reads, from ``dlt_runtime.external.runner_bootstrap_version()``.

        Returns:
            The run and its bootstrap; awaitable in async mode. A repeated start
            for a run that has ended carries no bootstrap.

        Raises:
            BadRequest: The job is archived or not externally controlled, the
                details pass 16 KB, or the runner is too old for dltHub
                (``code`` is ``runner_too_old``).
            Conflict: The job would not take the run, e.g. it is paused or at its
                concurrency limit; ``code`` says why, and no run is recorded.
            NotAuthorized: Only the owner of the workspace's organization reports
                external runs.
            NotFound: No job with that ref.
            ServerError: The run could not be started on its data plane.
            ScopeMissing: Reached without a workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        wire_details = details._to_wire() if details else None
        return self._ctx.run(
            lambda t: t.create_external_job_run(
                workspace_id=workspace_id,
                job_ref=job_ref,
                external_id=external_id,
                started_at=started_at,
                trigger=trigger,
                dlt_version=dlt_version,
                refresh=refresh,
                previous_job_run_id=previous_job_run_id,
                external_details=wire_details,
                runner_bootstrap_version=runner_bootstrap_version,
            ),
            ExternalJobRun._from_external_payload,
        )

    @overload
    def get(self: ExternalJobRuns[Sync], *, id: str) -> ExternalJobRun[Sync]: ...

    @overload
    def get(
        self: ExternalJobRuns[Async], *, id: str
    ) -> Awaitable[ExternalJobRun[Async]]: ...

    def get(self, *, id: str) -> ExternalJobRun[Any] | Awaitable[ExternalJobRun[Any]]:
        """Return one external run by id; it never carries a bootstrap.

        Args:
            id: The run's uuid.

        Returns:
            The run; awaitable in async mode.

        Raises:
            BadRequest: The id is not a uuid.
            NotFound: No external run with that id in this workspace.
            ScopeMissing: Reached without a workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        return self._ctx.run(
            lambda t: t.get_external_job_run(workspace_id=workspace_id, run_id=id),
            ExternalJobRun._from_external_payload,
        )

    @overload
    def finish(
        self: ExternalJobRuns[Sync],
        *,
        id: str,
        status: ExternalRunEnd,
        finished_at: datetime,
        details: ExternalRunDetails | None = None,
    ) -> ExternalJobRun[Sync]: ...

    @overload
    def finish(
        self: ExternalJobRuns[Async],
        *,
        id: str,
        status: ExternalRunEnd,
        finished_at: datetime,
        details: ExternalRunDetails | None = None,
    ) -> Awaitable[ExternalJobRun[Async]]: ...

    def finish(
        self,
        *,
        id: str,
        status: ExternalRunEnd,
        finished_at: datetime,
        details: ExternalRunDetails | None = None,
    ) -> ExternalJobRun[Any] | Awaitable[ExternalJobRun[Any]]:
        """Report how an external run ended.

        A run that already ended is answered as recorded.

        Args:
            id: The run's uuid, as its start answered it.
            status: How the run ended.
            finished_at: When the external runner ended the run.
            details: Merged into the start's details; ``error`` says why a
                failed run failed.

        Returns:
            The ended run; awaitable in async mode.

        Raises:
            BadRequest: The run is not external, or the details together pass
                16 KB.
            NotAuthorized: Only the owner of the workspace's organization reports
                external runs.
            NotFound: No such run in this workspace.
            ServerError: The run's end could not be applied.
            ScopeMissing: Reached without a workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        wire_details = details._to_wire() if details else None
        return self._ctx.run(
            lambda t: t.finish_external_job_run(
                workspace_id=workspace_id,
                run_id=id,
                status=status.value,
                finished_at=finished_at,
                external_details=wire_details,
            ),
            ExternalJobRun._from_external_payload,
        )
