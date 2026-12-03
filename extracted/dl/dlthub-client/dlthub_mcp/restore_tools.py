"""Tools that restore the state of a deployed dlt pipeline into the local workspace.

The environment names the remote workspace with the job run. Restoring reads the
destination with the credentials of a profile of that environment and writes the
state where that profile keeps it.
"""

from __future__ import annotations

# Python internals
from typing import Optional

# Current package
from dlthub_dlt_shim import HAS_ENVIRONMENTS, Annotated
from dlthub_dlt_shim.mcp_context import (
    TEnvironmentArgument,
    TProfileArgument,
    create_tool_error_for_old_dlt,
    with_mcp_tool_telemetry,
)
from dlthub_mcp._access import RESTORE_ACCESS
from dlthub_mcp._client import tool, tool_error, workspace
from dlthub_mcp._restore import RestoredPipeline, restore_pipeline
from dlthub_mcp.telemetry_tools import ACTIVITY_DAYS, _window


def _check_profile_supported(profile: Optional[str]) -> None:
    # dlt before 1.33 cannot select a profile for a call, so the restore ignores it
    if profile is not None and not HAS_ENVIRONMENTS:
        raise create_tool_error_for_old_dlt("profile")


def _restore(
    pipeline_name: str, destination: Optional[str], dataset: Optional[str], seen: str
) -> RestoredPipeline:
    if not destination or not dataset:
        raise tool_error(
            f"Telemetry reported no destination and dataset for pipeline"
            f" {pipeline_name!r} in {seen}, so there is nothing to restore from."
        )
    return restore_pipeline(pipeline_name, destination, dataset)


@with_mcp_tool_telemetry()
@tool
def dlthub_restore_pipeline_from_job_run(
    job_run_id: str,
    pipeline_name: Optional[str] = None,
    environment: TEnvironmentArgument = None,
    profile: TProfileArgument = None,
) -> Annotated[RestoredPipeline, RESTORE_ACCESS]:
    """Restore a dlt pipeline from a job run into the local workspace.

    The tool pulls the state and the schemas from the destination of the pipeline.
    They replace the local state. Afterwards, the pipeline and dataset tools of dlt
    find the pipeline by name under the returned profile.

    Args:
        job_run_id: Job run ID from `dlthub_list_job_runs`.
        pipeline_name: Required when the job run ran more than one pipeline.
        environment: The environment whose remote workspace has the job run. The
            default is the environment of `profile`, else of the active profile.
        profile: The profile whose credentials dlt uses to read the destination.
            Its local state receives the pipeline. The default is the active
            profile, else the default write profile of the environment.

    Returns:
        The restored pipeline and the profile it was restored under.

    Raises:
        Exception: A ``ToolError`` naming the pipelines of the job run when the
            choice is ambiguous, or why the restore failed.
    """
    _check_profile_supported(profile)
    job_run = workspace().job_runs.get(id=job_run_id)
    pipelines = {p.pipeline_name: p for p in job_run.pipeline_run_summaries}
    if not pipelines:
        raise tool_error(
            f"Telemetry reported no pipelines for job run {job_run_id}. A job run"
            " that is still running can report its pipelines later."
        )
    eligible = ", ".join(sorted(pipelines))
    if pipeline_name is None:
        if len(pipelines) > 1:
            raise tool_error(
                f"Job run {job_run_id} ran several pipelines: {eligible}."
                " Pass pipeline_name to select one."
            )
        (summary,) = pipelines.values()
    elif pipeline_name in pipelines:
        summary = pipelines[pipeline_name]
    else:
        raise tool_error(
            f"Job run {job_run_id} ran no pipeline named {pipeline_name!r}."
            f" It ran: {eligible}."
        )
    return _restore(
        summary.pipeline_name,
        summary.destination_name,
        summary.dataset_name,
        f"job run {job_run_id}",
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_restore_pipeline(
    pipeline_name: str,
    days: int = ACTIVITY_DAYS,
    environment: TEnvironmentArgument = None,
    profile: TProfileArgument = None,
) -> Annotated[RestoredPipeline, RESTORE_ACCESS]:
    """Restore a dlt pipeline by name into the local workspace.

    The tool pulls the state and the schemas from the destination of the latest
    pipeline run that telemetry recorded. They replace the local state. Afterwards,
    the pipeline and dataset tools of dlt find the pipeline by name under the
    returned profile.

    Args:
        pipeline_name: The pipeline name, as `dlthub_list_pipelines` gives it.
        days: Days back to search for the latest pipeline run, at most 365.
        environment: The environment whose remote workspace has the telemetry. The
            default is the environment of `profile`, else of the active profile.
        profile: The profile whose credentials dlt uses to read the destination.
            Its local state receives the pipeline. The default is the active
            profile, else the default write profile of the environment.

    Returns:
        The restored pipeline and the profile it was restored under.

    Raises:
        Exception: A ``ToolError`` when telemetry recorded no pipeline run in the
            window, or why the restore failed.
    """
    _check_profile_supported(profile)
    since, until = _window(days)
    latest = next(
        iter(
            workspace().telemetry.pipeline_runs.list(
                pipeline_name=pipeline_name, since=since, until=until, limit=1
            )
        ),
        None,
    )
    if latest is None:
        raise tool_error(
            f"Telemetry recorded no pipeline run of {pipeline_name!r} in the last"
            f" {days} days. To see the pipelines that telemetry recorded, call"
            " dlthub_list_pipelines. To see whether telemetry reports, call"
            " dlthub_get_telemetry_status."
        )
    return _restore(
        pipeline_name,
        latest.destination_name,
        latest.dataset_name,
        f"pipeline run {latest.id}",
    )


__tools__ = (dlthub_restore_pipeline_from_job_run, dlthub_restore_pipeline)
