"""Read-only tools over what the runtime recorded of the pipelines of a workspace."""

from __future__ import annotations

# Python internals
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal, Mapping, Optional

# Current package
from dlthub_dlt_shim import Annotated
from dlthub_dlt_shim.mcp_context import TEnvironmentArgument, with_mcp_tool_telemetry
from dlthub_mcp._access import CONTEXT_READ
from dlthub_mcp._client import tool, tool_error, workspace
from dlthub_mcp._paging import PAGE_SIZE, page, skip
from dlthub_sdk import (
    DatasetActivity,
    PipelineActivity,
    PipelineRun,
    PipelineRunStatus,
    Sync,
)
from dlthub_sdk.domain.telemetry import FILTERABLE_STATUSES

#: Default number of days an activity listing covers.
ACTIVITY_DAYS = 30
#: Default number of rows an activity listing returns.
ACTIVITY_PAGE_SIZE = 50
#: Default number of days a listing covers, and the maximum.
WINDOW_DAYS = 7
MAX_WINDOW_DAYS = 365
#: Default number of trace characters returned, and the maximum.
TRACE_CHARS = 20_000
MAX_TRACE_CHARS = 200_000
#: The dlt steps a trace can carry, in the order they run.
TRACE_STEPS = ("extract", "normalize", "load")
#: What a step carries beyond its own outcome: metrics and load packages, whose
#: flattened schema update is one object per column of every table.
_STEP_BULK = "step_info"
#: Resolved config. dlt blanks only the values of fields with a secret hint.
#: `PipelineTrace.asdict` does not drop entry values, so a credential resolved into
#: a plain string keeps its value.
_CONFIG = "resolved_config_values"
#: The fields of a resolved config entry that carry the value itself.
_CONFIG_VALUES = ("value", "default_value")
#: How a step ended, led with so a cut step still says that much.
_STEP_LEAD = ("step", "step_exception", "exception_traces")


def _window(days: int) -> tuple[datetime, datetime]:
    """Turn a day count into the window the runtime requires.

    Args:
        days: How far back to look.

    Returns:
        The start and end of the window, in UTC.
    """
    end = datetime.now(timezone.utc)
    return end - timedelta(days=max(1, min(days, MAX_WINDOW_DAYS))), end


def _status(status: Optional[str]) -> Optional[PipelineRunStatus]:
    """Read a status filter, refusing one the runtime cannot filter on.

    Args:
        status: What the caller asked for.

    Returns:
        The status, or ``None`` when the caller named none.

    Raises:
        Exception: A ``ToolError`` naming what is filterable.
    """
    if status is None:
        return None
    filterable = sorted(s.value for s in FILTERABLE_STATUSES)
    wanted = PipelineRunStatus(status)
    if wanted not in FILTERABLE_STATUSES:
        raise tool_error(
            f"{status!r} is not a status the runtime filters on. "
            f"Use one of: {', '.join(filterable)}."
        )
    return wanted


@dataclass(frozen=True)
class PipelineRunTraceText:
    """The dlt trace of one pipeline run, as text an agent can read.

    Served as text, not as a structure. The runtime stores the trace verbatim and
    declares no shape for it. A cut nested object no longer parses.

    Attributes:
        pipeline_run_id: The pipeline run it belongs to.
        detail: Which slice of the trace this is.
        step: The step it was narrowed to, or ``None`` for all of them.
        trace: The requested slice as indented JSON, cut to ``max_chars``.
        truncated: Whether ``max_chars`` cut the text. A failing step is usually
            the last step, so a cut trace can miss its exception.
        total_chars: How long the requested slice is in full.
        omitted: What this slice left out, and how to ask for it. Empty for
            ``full``.
    """

    pipeline_run_id: str
    detail: str
    step: str | None
    trace: str
    truncated: bool
    total_chars: int
    omitted: tuple[str, ...]


def _without_values(entry: Any) -> Any:
    """Strip the value from one resolved config entry.

    Args:
        entry: One entry of a trace's resolved config.

    Returns:
        The entry without its value fields, or unchanged when it is not an
        object and there is no field to name.
    """
    if not isinstance(entry, dict):
        return entry
    return {k: v for k, v in entry.items() if k not in _CONFIG_VALUES}


def _slice(
    trace: Mapping[str, Any], detail: str, step: Optional[str]
) -> tuple[dict[str, Any], tuple[str, ...]]:
    """Cut a trace down to what was asked for.

    Args:
        trace: The trace as the runtime stored it.
        detail: ``summary``, ``config`` or ``full``.
        step: One dlt step, or ``None`` for all of them.

    Returns:
        The slice, and a note of what it left out.
    """
    held = dict(trace)
    omitted: list[str] = []

    steps = held.get("steps")
    if isinstance(steps, list):
        wanted = [
            s
            for s in steps
            if step is None or (isinstance(s, dict) and s.get("step") == step)
        ]
        if step is not None:
            dropped = len(steps) - len(wanted)
            if dropped:
                omitted.append(f"{dropped} other step(s). Pass step=None for all.")
        if detail != "full":
            # Checked on the kept steps only: an unrequested step needs no `full`.
            dropping = any(isinstance(s, dict) and s.get(_STEP_BULK) for s in wanted)
            wanted = [
                {k: v for k, v in s.items() if k != _STEP_BULK}
                if isinstance(s, dict)
                else s
                for s in wanted
            ]
            if dropping:
                omitted.append(
                    "per-step metrics and load packages. Pass detail='full'."
                )
        held["steps"] = wanted

    config = held.get(_CONFIG)
    if detail == "summary" and config:
        del held[_CONFIG]
        omitted.append("resolved config. Pass detail='config'.")
    elif isinstance(config, list):
        held[_CONFIG] = [_without_values(entry) for entry in config]

    return held, tuple(omitted)


def _ordered_step(step: Mapping[str, Any]) -> dict[str, Any]:
    """Lead a step with how it ended.

    Args:
        step: One step of a trace.

    Returns:
        The step, its outcome first and the rest alphabetical.
    """
    lead = {k: step[k] for k in _STEP_LEAD if k in step}
    return {**lead, **{k: v for k, v in sorted(step.items()) if k not in lead}}


def _ordered(trace: Mapping[str, Any]) -> dict[str, Any]:
    """Lead a trace with its steps, because truncation cuts the tail.

    Args:
        trace: A trace slice.

    Returns:
        The slice with ``steps`` first and the rest alphabetical.
    """
    steps = trace.get("steps")
    if isinstance(steps, list):
        steps = [_ordered_step(s) if isinstance(s, dict) else s for s in steps]
    lead = {"steps": steps} if "steps" in trace else {}
    return {**lead, **{k: v for k, v in sorted(trace.items()) if k != "steps"}}


@dataclass(frozen=True)
class TelemetryStatusInfo:
    """How current this workspace's telemetry is.

    Attributes:
        updated_at: When telemetry last recorded anything, or ``None`` when it
            never has.
        stale_seconds: How long ago that was, or ``None`` when nothing has been
            recorded. A large number means the reading stopped moving, not that
            nothing ran.
        reporting: Whether telemetry has ever recorded anything here at all.
    """

    updated_at: datetime | None
    stale_seconds: float | None
    reporting: bool


@with_mcp_tool_telemetry()
@tool
def dlthub_get_telemetry_status(
    environment: TEnvironmentArgument = None,
) -> Annotated[TelemetryStatusInfo, CONTEXT_READ]:
    """Get when dltHub telemetry last recorded data for the workspace.

    The result also says how stale this data is. While telemetry is stale or never
    reported, the other telemetry tools return empty results or low numbers.

    Args:
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The watermark and its age.

    Raises:
        Exception: A ``ToolError`` when the caller cannot read the telemetry of
            this workspace.
    """
    status = workspace().telemetry.status()
    updated_at = status.updated_at
    stale = None
    if updated_at is not None:
        # tzinfo is passed through, not defaulted: mixing naive and aware raises.
        stale = (datetime.now(updated_at.tzinfo) - updated_at).total_seconds()
    return TelemetryStatusInfo(
        updated_at=updated_at,
        stale_seconds=stale,
        reporting=updated_at is not None,
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_list_pipeline_runs(
    job_run_id: Optional[str] = None,
    pipeline_name: Optional[str] = None,
    status: Optional[Literal["succeeded", "failed"]] = None,
    dataset: Optional[str] = None,
    destination: Optional[str] = None,
    empty_only: bool = False,
    days: int = WINDOW_DAYS,
    limit: int = PAGE_SIZE,
    offset: int = 0,
    environment: TEnvironmentArgument = None,
) -> Annotated[list[PipelineRun[Sync]], CONTEXT_READ]:
    """List the dlt pipeline runs that dltHub telemetry recorded, newest first.

    Each pipeline run carries its ID, pipeline, status, row counts, timings and
    failed step. This tool is the only source of pipeline run IDs, which are not
    job run IDs. While telemetry is stale, recent pipeline runs are missing.
    `dlthub_get_pipeline_run` returns the tables and load packages.

    Args:
        job_run_id: Only the pipeline runs of this job run, by its ID from
            `dlthub_list_job_runs`.
        pipeline_name: Only this pipeline.
        status: Only pipeline runs with this status.
        dataset: Only pipeline runs that wrote to this dataset.
        destination: Only pipeline runs that wrote to this destination.
        empty_only: Only pipeline runs that loaded no rows.
        days: Days back, at most 365.
        limit: Page size, at most 100.
        offset: Rows to skip. A page shorter than `limit` is the last page.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The pipeline runs.

    Raises:
        Exception: A ``ToolError`` for a status the runtime cannot filter on.
    """
    since, until = _window(days)
    runs = workspace().telemetry.pipeline_runs.list(
        job_run_id=job_run_id,
        pipeline_name=pipeline_name,
        status=_status(status),
        dataset=dataset,
        destination=destination,
        empty_only=True if empty_only else None,
        since=since,
        until=until,
        limit=page(limit),
        offset=skip(offset),
    )
    return list(runs)


@with_mcp_tool_telemetry()
@tool
def dlthub_get_pipeline_run(
    pipeline_run_id: str, environment: TEnvironmentArgument = None
) -> Annotated[PipelineRun[Sync], CONTEXT_READ]:
    """Get one dlt pipeline run with its load packages and its tables.

    Each table carries its rows and write disposition. A partial load shows as
    incomplete load packages. `dlthub_get_pipeline_run_trace` returns the
    exceptions.

    Args:
        pipeline_run_id: Pipeline run ID from `dlthub_list_pipeline_runs`.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The pipeline run with its tables and load packages.

    Raises:
        Exception: A ``ToolError`` when the pipeline run does not exist, or the
            ID is not a UUID.
    """
    return workspace().telemetry.pipeline_runs.get(id=pipeline_run_id)


@with_mcp_tool_telemetry()
@tool
def dlthub_get_pipeline_run_trace(
    pipeline_run_id: str,
    detail: Literal["summary", "config", "full"] = "summary",
    step: Optional[Literal["extract", "normalize", "load"]] = None,
    max_chars: int = TRACE_CHARS,
    environment: TEnvironmentArgument = None,
) -> Annotated[PipelineRunTraceText, CONTEXT_READ]:
    """Get the dlt trace of a pipeline run as JSON text.

    The trace carries the timings of each step, the exception and its chain. The
    tool never returns config values. The steps come first, and each step starts
    with its exception. `omitted` lists what `detail` and `step` leave out.

    Args:
        pipeline_run_id: Pipeline run ID from `dlthub_list_pipeline_runs`.
        detail: `summary` returns the steps without metrics and load packages.
            `config` adds the resolved config keys. `full` also adds the metrics
            and load packages, which can be very large.
        step: Only this step.
        max_chars: Characters to return, at most 200000.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The requested slice of the trace, cut to `max_chars`.

    Raises:
        Exception: A ``ToolError`` when the pipeline run does not exist, or has
            no stored trace. A pipeline run that the runtime never linked to a
            job run has no stored trace.
    """
    held = workspace().telemetry.pipeline_runs.trace(id=pipeline_run_id)
    sliced, omitted = _slice(held.trace, detail, step)
    limit = max(1, min(max_chars, MAX_TRACE_CHARS))
    text = json.dumps(_ordered(sliced), indent=2, default=str)
    return PipelineRunTraceText(
        pipeline_run_id=pipeline_run_id,
        detail=detail,
        step=step,
        trace=text[:limit],
        truncated=len(text) > limit,
        total_chars=len(text),
        omitted=omitted,
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_list_pipelines(
    pipeline_name: Optional[str] = None,
    status: Optional[Literal["succeeded", "failed"]] = None,
    destination: Optional[str] = None,
    days: int = WINDOW_DAYS,
    limit: int = ACTIVITY_PAGE_SIZE,
    offset: int = 0,
    environment: TEnvironmentArgument = None,
) -> Annotated[list[PipelineActivity], CONTEXT_READ]:
    """List the dlt pipelines that dltHub telemetry recorded, one row per pipeline.

    Each row carries the pipeline run count, failures, success rate, rows, bytes,
    average duration and latest pipeline run in the window. The rows carry no
    pipeline run IDs (`dlthub_list_pipeline_runs`). Low counts can mean that
    telemetry is stale.

    Args:
        pipeline_name: Only this pipeline.
        status: Only pipelines whose latest pipeline run has this status.
        destination: Only pipelines whose latest pipeline run wrote to this
            destination.
        days: Days to aggregate, at most 365.
        limit: Page size, at most 100.
        offset: Rows to skip. A page shorter than `limit` is the last page.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        One row per pipeline.

    Raises:
        Exception: A ``ToolError`` for a status the runtime cannot filter on.
    """
    since, until = _window(days)
    return list(
        workspace().telemetry.pipelines(
            pipeline_name=pipeline_name,
            latest_status=_status(status),
            destination=destination,
            since=since,
            until=until,
            limit=page(limit),
            offset=skip(offset),
        )
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_list_datasets(
    dataset_name: Optional[str] = None,
    status: Optional[Literal["succeeded", "failed"]] = None,
    destination: Optional[str] = None,
    days: int = ACTIVITY_DAYS,
    limit: int = ACTIVITY_PAGE_SIZE,
    offset: int = 0,
    environment: TEnvironmentArgument = None,
) -> Annotated[list[DatasetActivity], CONTEXT_READ]:
    """List the datasets that dlt pipelines wrote to, one row per dataset.

    dltHub telemetry records the datasets. Each row carries the number of pipelines
    that wrote to the dataset. More than one pipeline means a shared dataset. Each
    row also carries pipeline runs, failures, rows, bytes, schema migrations and the
    latest pipeline run in the window. The rows carry no pipeline run IDs.

    Args:
        dataset_name: Only this dataset.
        status: Only datasets whose latest pipeline run has this status.
        destination: Only datasets whose latest pipeline run wrote to this
            destination.
        days: Days to aggregate, at most 365.
        limit: Page size, at most 100.
        offset: Rows to skip. A page shorter than `limit` is the last page.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        One row per dataset.

    Raises:
        Exception: A ``ToolError`` for a status the runtime cannot filter on.
    """
    since, until = _window(days)
    return list(
        workspace().telemetry.datasets(
            dataset_name=dataset_name,
            latest_status=_status(status),
            destination=destination,
            since=since,
            until=until,
            limit=page(limit),
            offset=skip(offset),
        )
    )


__tools__ = (
    dlthub_get_telemetry_status,
    dlthub_list_pipeline_runs,
    dlthub_get_pipeline_run,
    dlthub_get_pipeline_run_trace,
    dlthub_list_pipelines,
    dlthub_list_datasets,
)
