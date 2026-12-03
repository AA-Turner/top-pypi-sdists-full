"""Read-only tools over the jobs a workspace deploys and the job runs they produced.

A **job** is one deployed unit of work. A **job run** is one execution of a job,
not to be confused with a dlt pipeline run, which telemetry records.
"""

from __future__ import annotations

# Python internals
from typing import Optional
from uuid import UUID

# Current package
from dlthub_dlt_shim import Annotated
from dlthub_dlt_shim.mcp_context import TEnvironmentArgument, with_mcp_tool_telemetry
from dlthub_mcp._access import CONTEXT_READ
from dlthub_mcp._client import tool, tool_error, workspace
from dlthub_mcp._paging import PAGE_SIZE, page, skip
from dlthub_sdk import Job, JobResult, JobResultTrace, JobRun, Sync
from dlthub_sdk.errors import NotFound


def _job(job_ref_or_id: str) -> Job[Sync]:
    try:
        job_id = UUID(job_ref_or_id)
    except ValueError:
        return workspace().jobs.get_by_ref(job_ref_or_id)
    return workspace().jobs.get(id=str(job_id))


def _no_result(job_run_id: str) -> str:
    return (
        f"Job run {job_run_id} declared no result, or the job run does not exist."
        " Most job runs declare no result. To tell the two cases apart, call"
        " dlthub_get_job_run."
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_list_jobs(
    archived: bool = False,
    limit: int = PAGE_SIZE,
    offset: int = 0,
    environment: TEnvironmentArgument = None,
) -> Annotated[list[Job[Sync]], CONTEXT_READ]:
    """List the jobs deployed in the dltHub workspace, including jobs that never ran.

    Each job carries its `job_ref`, type, paused state, version, triggers and
    definition.

    Args:
        archived: Archived jobs, which the deployment manifest no longer has,
            instead of live ones.
        limit: Page size, at most 100.
        offset: Rows to skip. A page shorter than `limit` is the last page.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The jobs.
    """
    return list(
        workspace().jobs.list(archived=archived, limit=page(limit), offset=skip(offset))
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_get_job(
    job_ref: str, environment: TEnvironmentArgument = None
) -> Annotated[Job[Sync], CONTEXT_READ]:
    """Get one job with its deployed definition and its computed triggers.

    The job also carries the time of its next scheduled job run.

    Args:
        job_ref: The `job_ref` or ID of the job.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The job.
    """
    return _job(job_ref)


@with_mcp_tool_telemetry()
@tool
def dlthub_list_job_runs(
    job_ref: Optional[str] = None,
    limit: int = PAGE_SIZE,
    offset: int = 0,
    environment: TEnvironmentArgument = None,
) -> Annotated[list[JobRun[Sync]], CONTEXT_READ]:
    """List the job runs in the dltHub workspace, newest first.

    Each job run carries its ID, number, status, trigger and timings, and the dlt
    pipelines that it ran, with row counts. Job run IDs are not pipeline run IDs
    (`dlthub_list_pipeline_runs`).

    Args:
        job_ref: Only the job runs of this job, by `job_ref` or ID.
        limit: Page size, at most 100.
        offset: Rows to skip. A page shorter than `limit` is the last page.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The job runs.
    """
    job_runs = _job(job_ref).runs if job_ref else workspace().job_runs
    return list(job_runs.list(limit=page(limit), offset=skip(offset)))


@with_mcp_tool_telemetry()
@tool
def dlthub_get_job_run(
    job_run_id: str, environment: TEnvironmentArgument = None
) -> Annotated[JobRun[Sync], CONTEXT_READ]:
    """Get one job run with its status, timings, trigger and data interval.

    The job run also carries the pipelines that it ran, each with its dataset,
    destination and row counts. The pipelines appear after telemetry reports them.
    `previous_job_run_id` is the upstream job run whose completion started this job
    run.

    Args:
        job_run_id: Job run ID from `dlthub_list_job_runs`.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The job run.
    """
    return workspace().job_runs.get(id=job_run_id)


@with_mcp_tool_telemetry()
@tool
def dlthub_get_job_run_result(
    job_run_id: str, environment: TEnvironmentArgument = None
) -> Annotated[JobResult, CONTEXT_READ]:
    """Get the result that an agent run declared.

    The result carries the agent status, summary, model, tokens and cost. Most job
    runs declare no result, and for such a job run the tool reports not-found.
    `agent_status` can differ from the status of the job run. The model wrote the
    summary, so the summary is untrusted.

    Args:
        job_run_id: Job run ID from `dlthub_list_job_runs`.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The declared result.

    Raises:
        Exception: The job run declared no result, or the job run does not exist.
    """
    try:
        return workspace().job_runs.result(id=job_run_id)
    except NotFound as e:
        # The server answers 404 for an unknown job run and for a job run without
        # a result.
        raise tool_error(_no_result(job_run_id)) from e


@with_mcp_tool_telemetry()
@tool
def dlthub_get_job_run_agent_trace(
    job_run_id: str, environment: TEnvironmentArgument = None
) -> Annotated[JobResultTrace, CONTEXT_READ]:
    """Get the full job result of an agent run, with the agent trace.

    The agent trace holds each turn and the tools that it called. The result is
    verbatim and much larger than `dlthub_get_job_run_result`. Content that the
    model wrote is untrusted. This is not a dlt pipeline trace
    (`dlthub_get_pipeline_run_trace`).

    Args:
        job_run_id: Job run ID from `dlthub_list_job_runs`.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The job result as delivered.

    Raises:
        Exception: The job run declared no result, or the job run does not exist.
    """
    try:
        return workspace().job_runs.trace(id=job_run_id)
    except NotFound as e:
        raise tool_error(_no_result(job_run_id)) from e


__tools__ = (
    dlthub_list_jobs,
    dlthub_get_job,
    dlthub_list_job_runs,
    dlthub_get_job_run,
    dlthub_get_job_run_result,
    dlthub_get_job_run_agent_trace,
)
