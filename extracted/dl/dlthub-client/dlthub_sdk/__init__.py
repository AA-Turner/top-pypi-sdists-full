"""dltHub Runtime SDK.

    import dlthub_sdk

    runtime = dlthub_sdk.connect(token="...")
    ws = runtime.workspaces.get(id="...")
    for job in ws.jobs.list():
        print(job.job_ref, job.is_paused)

The same calls, awaited, from `connect_async`:

    runtime = dlthub_sdk.connect_async(token="...")
    ws = await runtime.workspaces.get(id="...")
    async for job in ws.jobs.list():
        print(job.job_ref, job.is_paused)

The entry point fixes the mode: nothing reached from `connect` returns an
awaitable. From `connect_async`, calls to the runtime return awaitables, and
listings return async iterables. Navigation, for example `ws.jobs`, never awaits.
"""

from __future__ import annotations

# Python internals
from collections.abc import Mapping

# Current package
from dlthub_sdk._glue.context import Async, Sync, _Ctx
from dlthub_sdk._glue.enums import TriggerStatus
from dlthub_sdk._glue.keep import KEEP, Keep
from dlthub_sdk._glue.urls import DEFAULT_BASE_URL as _DEFAULT_BASE_URL
from dlthub_sdk.credentials import AsyncCredentials, Credentials
from dlthub_sdk.domain.caller import Caller, OrganizationMembership
from dlthub_sdk.domain.configurations import Configuration, Configurations
from dlthub_sdk.domain.dataplanes import Dataplane, Dataplanes
from dlthub_sdk.domain.deployments import Deployment, Deployments
from dlthub_sdk.domain.external_job_runs import (
    ExternalJobRun,
    ExternalJobRuns,
    ExternalRunEnd,
    ExternalRunExitReason,
)
from dlthub_sdk.domain.files import FileEntry
from dlthub_sdk.domain.job_runs import (
    CancelledRun,
    CancelReport,
    ExternalRunDetails,
    JobResult,
    JobResultTrace,
    JobRun,
    JobRuns,
    JobRunStatus,
    PipelineRunSummary,
)
from dlthub_sdk.domain.jobs import (
    DeployManifest,
    DeployReport,
    Job,
    Jobs,
    JobType,
    TriggerResult,
)
from dlthub_sdk.domain.logs import LogIoStream, LogLine, LogSource, LogStage
from dlthub_sdk.domain.organizations import (
    Membership,
    Organization,
    OrganizationCaller,
    Organizations,
)
from dlthub_sdk.domain.runtime import Runtime
from dlthub_sdk.domain.telemetry import (
    DatasetActivity,
    LoadPackage,
    PipelineActivity,
    PipelineRun,
    PipelineRuns,
    PipelineRunStatus,
    PipelineRunTrace,
    PipelineTable,
    Telemetry,
    TelemetryStatus,
)
from dlthub_sdk.domain.variables import (
    WORKSPACE_PROFILE,
    Variable,
    VariableChange,
    VariableChangeStatus,
    Variables,
    VariableScope,
)
from dlthub_sdk.domain.workspaces import (
    Workspace,
    WorkspaceCaller,
    WorkspaceMember,
    Workspaces,
)
from dlthub_sdk.errors import (
    ApiError,
    BadRequest,
    ClientUpdate,
    Conflict,
    ConnectionFailed,
    DataplaneTokenRejected,
    DlthubError,
    FieldError,
    InvalidResponse,
    NotAuthenticated,
    NotAuthorized,
    NotFound,
    ScopeMissing,
    ServerError,
    TransportError,
    TransportTimeout,
    UnboundEntity,
    WaitTimeout,
)
from dlthub_sdk.version import __version__ as __version__


def connect(
    *,
    token: str | None = None,
    credentials: Credentials | None = None,
    base_url: str = _DEFAULT_BASE_URL,
    organization_id: str | None = None,
    verify_ssl: bool = True,
    headers: Mapping[str, str] | None = None,
    timeout: float | None = None,
) -> Runtime[Sync]:
    """Connect to the runtime for blocking use.

    Args:
        token: A personal or workspace API key (``dlt_u_`` or ``dlt_sa_`` prefix)
            or a user JWT, when the credential does not change. The SDK does not
            renew a JWT. A long-lived client needs an API key or ``credentials``.
        credentials: Where the SDK reads a rotating credential before each
            request. The SDK renews it once if the runtime rejects it. The call
            needs exactly one of this and ``token``.
        base_url: Base URL of the runtime. Set it for a local or staging runtime.
        organization_id: Default organization, so ``workspaces.list()`` needs no
            argument.
        verify_ssl: Whether the SDK verifies the TLS certificate of the runtime,
            on both planes.
        headers: Headers that the SDK sends with every request, on both planes.
        timeout: Seconds that a request may take, on both planes, before it
            raises :class:`TransportTimeout`. ``None`` waits without a limit.
            Uploads and log streams keep their own limits.

    Returns:
        A blocking :class:`Runtime`.

    Raises:
        ValueError: Both ``token`` and ``credentials``, or neither.
    """
    # Current package
    from dlthub_sdk._glue.transport import HttpTransport  # noqa: PLC0415

    return Runtime(
        _Ctx[Sync](
            transport=HttpTransport(
                token,
                base_url=base_url,
                credentials=credentials,
                verify_ssl=verify_ssl,
                headers=headers,
                timeout=timeout,
            ),
            base_url=base_url,
            organization_id=organization_id,
        )
    )


def connect_async(
    *,
    token: str | None = None,
    credentials: AsyncCredentials | None = None,
    base_url: str = _DEFAULT_BASE_URL,
    organization_id: str | None = None,
    verify_ssl: bool = True,
    headers: Mapping[str, str] | None = None,
    timeout: float | None = None,
) -> Runtime[Async]:
    """Connect to the runtime for awaited use.

    Args:
        token: As for :func:`connect`.
        credentials: As for :func:`connect`, awaited.
        base_url: Base URL of the runtime. Set it for a local or staging runtime.
        organization_id: Default organization, so ``workspaces.list()`` needs no
            argument.
        verify_ssl: As for :func:`connect`.
        headers: As for :func:`connect`.
        timeout: As for :func:`connect`.

    Returns:
        An awaiting :class:`Runtime`.

    Raises:
        ValueError: As for :func:`connect`.
    """
    # Current package
    from dlthub_sdk._glue.transport import AsyncHttpTransport  # noqa: PLC0415

    return Runtime(
        _Ctx[Async](
            transport=AsyncHttpTransport(
                token,
                base_url=base_url,
                credentials=credentials,
                verify_ssl=verify_ssl,
                headers=headers,
                timeout=timeout,
            ),
            base_url=base_url,
            organization_id=organization_id,
        )
    )


__all__ = [
    "KEEP",
    "WORKSPACE_PROFILE",
    "ApiError",
    "Async",
    "AsyncCredentials",
    "BadRequest",
    "Caller",
    "CancelReport",
    "CancelledRun",
    "ClientUpdate",
    "Configuration",
    "Configurations",
    "Conflict",
    "ConnectionFailed",
    "Credentials",
    "Dataplane",
    "DataplaneTokenRejected",
    "Dataplanes",
    "DatasetActivity",
    "DeployManifest",
    "DeployReport",
    "Deployment",
    "Deployments",
    "DlthubError",
    "ExternalJobRun",
    "ExternalJobRuns",
    "ExternalRunDetails",
    "ExternalRunEnd",
    "ExternalRunExitReason",
    "FieldError",
    "FileEntry",
    "InvalidResponse",
    "Job",
    "JobResult",
    "JobResultTrace",
    "JobRun",
    "JobRunStatus",
    "JobRuns",
    "JobType",
    "Jobs",
    "Keep",
    "LoadPackage",
    "LogIoStream",
    "LogLine",
    "LogSource",
    "LogStage",
    "Membership",
    "NotAuthenticated",
    "NotAuthorized",
    "NotFound",
    "Organization",
    "OrganizationCaller",
    "OrganizationMembership",
    "Organizations",
    "PipelineActivity",
    "PipelineRun",
    "PipelineRunStatus",
    "PipelineRunSummary",
    "PipelineRunTrace",
    "PipelineRuns",
    "PipelineTable",
    "Runtime",
    "ScopeMissing",
    "ServerError",
    "Sync",
    "Telemetry",
    "TelemetryStatus",
    "TransportError",
    "TransportTimeout",
    "TriggerResult",
    "TriggerStatus",
    "UnboundEntity",
    "Variable",
    "VariableChange",
    "VariableChangeStatus",
    "VariableScope",
    "Variables",
    "WaitTimeout",
    "Workspace",
    "WorkspaceCaller",
    "WorkspaceMember",
    "Workspaces",
    "connect",
    "connect_async",
]
