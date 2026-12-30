"""Transport: the only layer that touches generated clients.

Each method wraps one generated operation and goes through :func:`_call` or
:func:`_acall`, which guard the network and unwrap the ``Response`` union, so
neither a generated error model nor an ``httpx`` error reaches a caller.
``domain`` reaches these through :class:`~dlthub_sdk._glue.context._Ctx`.
"""

from __future__ import annotations

# Python internals
import json
import time
from collections.abc import (
    AsyncGenerator,
    AsyncIterator,
    Awaitable,
    Callable,
    Generator,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
from io import BytesIO
from typing import TYPE_CHECKING, Any, BinaryIO, Generic, Protocol, TypeVar, cast
from urllib.parse import urlparse
from uuid import UUID

# Other libraries
import httpx

# Current package
from dlthub_sdk._gen.api.api.configurations import (
    get_configuration,
    get_configuration_latest,
    issue_upload_configuration,
    list_configurations,
)
from dlthub_sdk._gen.api.api.dataplanes import list_dataplanes
from dlthub_sdk._gen.api.api.deployments import (
    get_deployment,
    get_deployment_latest,
    issue_upload_deployment,
    list_deployments,
)
from dlthub_sdk._gen.api.api.external_job_runs import (
    create_external_job_run,
    finish_external_job_run,
    get_external_job_run,
)
from dlthub_sdk._gen.api.api.job_runs import (
    cancel_job_run,
    cancel_job_runs,
    create_job_run,
    get_job_run,
    list_job_runs,
)
from dlthub_sdk._gen.api.api.jobs import (
    archive_job,
    get_job,
    list_jobs,
    pause_job,
    publish_job,
    resume_job,
    trigger_jobs,
    unarchive_job,
    unpublish_job,
)
from dlthub_sdk._gen.api.api.me import get_me, get_organization_me, get_workspace_me
from dlthub_sdk._gen.api.api.organizations import (
    get_organization,
    list_organizations,
    set_region_organization,
)
from dlthub_sdk._gen.api.api.workspaces import (
    archive_workspace,
    create_workspace,
    deploy_workspace,
    get_workspace,
    issue_dataplane_token_workspace,
    list_workspace_members,
    list_workspaces,
    unarchive_workspace,
    update_workspace,
)
from dlthub_sdk._gen.api.client import AuthenticatedClient, Client
from dlthub_sdk._gen.api.models import (
    CancelJobRunsRequest,
    CancelJobRunsResponse,
    ConfigurationResponse,
    CreateExternalJobRunRequest,
    CreateJobRunRequest,
    CreateWorkspaceRequest,
    DataplaneCatalog,
    DataplaneResponse,
    DeploymentResponse,
    DeployWorkspaceRequest,
    DeployWorkspaceRequestJobsItem,
    DeployWorkspaceResponse,
    DetailedJobResponse,
    DetailedJobRunResponse,
    ExternalJobRunResponse,
    ExternalRunDetails,
    ExternalRunExitReason,
    FinishExternalJobRunRequest,
    FinishExternalJobRunRequestStatus,
    IssueDataplaneTokenWorkspaceResponse,
    IssueUploadConfigurationResponse,
    IssueUploadDeploymentResponse,
    JobResponse,
    ListPageConfigurationResponse,
    ListPageDeploymentResponse,
    ListPageDetailedJobResponse,
    ListPageDetailedJobRunResponse,
    ListPageOrganizationResponse,
    ListPageOrganizationWorkspaceResponse,
    ListPageWorkspaceMemberResponse,
    MeResponse,
    OrganizationMeResponse,
    OrganizationResponse,
    RunStatus as GenRunStatus,
    SetRegionOrganizationRequest,
    TriggerJobsRequest,
    TriggerJobsResponse,
    UpdateWorkspaceRequest,
    WorkspaceMeResponse,
    WorkspaceResponse,
)
from dlthub_sdk._gen.api.types import UNSET as API_UNSET
from dlthub_sdk._gen.dataplane_api.api.files import (
    get_configuration_files,
    get_deployment_files,
)
from dlthub_sdk._gen.dataplane_api.api.uploads import (
    upload_configuration,
    upload_deployment,
)
from dlthub_sdk._gen.dataplane_api.api.variables import (
    list_workspace_variables,
    update_workspace_variables,
)
from dlthub_sdk._gen.dataplane_api.client import (
    AuthenticatedClient as DataplaneApiClient,
)
from dlthub_sdk._gen.dataplane_api.models import (
    ConfigurationResponse as DataplaneConfigurationResponse,
    DeploymentResponse as DataplaneDeploymentResponse,
    ManifestFilesResponse,
    PlainVariableUpsert,
    SecretVariableUpsert,
    UpdatedVariablesResponse,
    UpdateWorkspaceVariablesRequest,
    UploadConfigurationBody,
    UploadDeploymentRequest,
    WorkspaceVariablesResponse,
)
from dlthub_sdk._gen.dataplane_api.types import UNSET as DATAPLANE_UNSET, File
from dlthub_sdk._gen.logs.models import LogLine
from dlthub_sdk._gen.telemetry.api.default import (
    get_job_run_result,
    get_job_run_result_trace,
    get_pipeline_run,
    get_pipeline_run_trace,
    get_workspace_watermark,
    list_dataset_stats,
    list_pipeline_runs,
    list_pipeline_stats,
)
from dlthub_sdk._gen.telemetry.client import AuthenticatedClient as TelemetryClient
from dlthub_sdk._gen.telemetry.models import (
    DetailedPipelineRunResponse,
    JobResultResponse,
    JobResultTraceResponse,
    ListPageDatasetStatsResponse,
    ListPagePipelineRunResponse,
    ListPagePipelineStatsResponse,
    PipelineRunStatus as GenPipelineRunStatus,
    PipelineRunTraceResponse,
    TelemetryWatermarkResponse,
)
from dlthub_sdk._gen.telemetry.types import UNSET as TELEMETRY_UNSET
from dlthub_sdk._glue.enums import EntityKind, TriggerStatus
from dlthub_sdk._glue.keep import KEEP, Keep
from dlthub_sdk._glue.urls import DEFAULT_BASE_URL, segment
from dlthub_sdk.credentials import AsyncCredentials, Credentials, _AsyncStatic, _Static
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
    ServerError,
    TransportError,
    TransportTimeout,
)
from dlthub_sdk.version import USER_AGENT

T = TypeVar("T")
U = TypeVar("U")
V = TypeVar("V")
#: The error models an operation declares alongside its success model.
E = TypeVar("E")
#: What a reply parsed to, invariant so a mismatched _Op cannot type-check.
P = TypeVar("P")


class _Reply(Protocol[P]):
    """What :func:`_unwrap` reads from a generated response, on either plane.

    ``P`` is invariant on purpose: it is what makes a mismatched :class:`_Op`
    a type error rather than an ``InvalidResponse`` at runtime.
    """

    status_code: HTTPStatus
    content: bytes
    parsed: P

    @property
    def headers(self) -> Mapping[str, str]: ...


@dataclass
class _Minted:
    """The data-plane client of a workspace, and when its token expires."""

    client: DataplaneApiClient
    expires_at: int


#: Re-mint this many seconds before expiry, so a call cannot race the deadline.
_TOKEN_MARGIN = 60


def _cached_dataplane(
    held: _Minted | None, *, remint: bool
) -> DataplaneApiClient | None:
    """The cache test both transports start with.

    Args:
        held: What the cache holds for this workspace, if anything.
        remint: Whether to ignore a cached token, however fresh.

    Returns:
        The held client while its token is good for another `_TOKEN_MARGIN`
        seconds, else ``None``.
    """
    if held is None or remint:
        return None
    if held.expires_at <= time.time() + _TOKEN_MARGIN:
        return None
    return held.client


def _hold_dataplane(
    minted: IssueDataplaneTokenWorkspaceResponse,
    dataplane_url: str,
    verify_ssl: bool,
    headers: Mapping[str, str],
    timeout: httpx.Timeout | None,
    *,
    asynchronous: bool,
) -> _Minted:
    """Wrap a freshly minted token in the client that carries it.

    Args:
        minted: The token that the runtime just issued.
        dataplane_url: Data plane that the client reaches.
        verify_ssl: The caller's TLS choice, which applies on both planes.
        headers: Headers sent with every request.
        timeout: The caller's request timeout, which applies on both planes.
        asynchronous: Whether the client serves the async transport.

    Returns:
        The client to cache for this workspace.
    """
    return _Minted(
        client=DataplaneApiClient(
            base_url=dataplane_url,
            token=minted.token,
            timeout=timeout,
            verify_ssl=verify_ssl,
            headers=dict(headers),
            httpx_args={"event_hooks": _event_hooks(asynchronous)},
        ),
        expires_at=minted.expires_at,
    )


def _as_telemetry(client: DataplaneApiClient) -> TelemetryClient:
    """Reuse the data plane's client for a telemetry call.

    Telemetry is another service on the same host behind the same
    `DataplaneUserJwt`, and its generated ops touch only `get_httpx_client`
    and `raise_on_unexpected_status`. The two generated `AuthenticatedClient`
    classes are identical in shape but not in name, so this narrows once
    rather than at every call.

    Args:
        client: The minted data-plane client.

    Returns:
        The same client, typed for the telemetry operations.
    """
    return cast(TelemetryClient, client)


def _logs_path(route: str, workspace_id: str, run_id: str) -> str:
    """Complete one of the log routes, and escape both IDs.

    Args:
        route: The route template.
        workspace_id: Whose logs to read.
        run_id: The job run whose log is read.

    Returns:
        The path to request.
    """
    return route.format(workspace_id=segment(workspace_id), run_id=segment(run_id))


def _bearer(request: httpx.Request, token: str) -> None:
    """Attach a credential to one request.

    Args:
        request: The request going out.
        token: The credential to present.
    """
    request.headers["Authorization"] = f"Bearer {token}"


@dataclass(frozen=True)
class _Op(Generic[T]):
    """The success model and entity kind of one operation, for both transports."""

    model: type[T]
    kind: EntityKind
    #: Answered by the data plane, whose token the runtime issued, not the caller.
    dataplane: bool = False


_ORGANIZATION: _Op[OrganizationResponse] = _Op(
    OrganizationResponse, EntityKind.ORGANIZATION
)
_ORGANIZATION_LIST: _Op[ListPageOrganizationResponse] = _Op(
    ListPageOrganizationResponse, EntityKind.ORGANIZATION
)
#: `/me` answers 403 to a workspace API key.
_CURRENT_USER: _Op[MeResponse] = _Op(MeResponse, EntityKind.ORGANIZATION)
_ORGANIZATION_ME: _Op[OrganizationMeResponse] = _Op(
    OrganizationMeResponse, EntityKind.ORGANIZATION
)
_WORKSPACE_ME: _Op[WorkspaceMeResponse] = _Op(WorkspaceMeResponse, EntityKind.WORKSPACE)
_CONFIGURATION: _Op[ConfigurationResponse] = _Op(
    ConfigurationResponse, EntityKind.CONFIGURATION
)
_CONFIGURATION_LIST: _Op[ListPageConfigurationResponse] = _Op(
    ListPageConfigurationResponse, EntityKind.WORKSPACE
)
_CONFIGURATION_FILES: _Op[ManifestFilesResponse] = _Op(
    ManifestFilesResponse, EntityKind.CONFIGURATION, dataplane=True
)
_DEPLOYMENT: _Op[DeploymentResponse] = _Op(DeploymentResponse, EntityKind.DEPLOYMENT)
#: The upload answers with the class of the data plane, which `isinstance` tells
#: apart from the control-plane class, so an upload needs its own op.
_DP_DEPLOYMENT: _Op[DataplaneDeploymentResponse] = _Op(
    DataplaneDeploymentResponse, EntityKind.DEPLOYMENT, dataplane=True
)
_DP_CONFIGURATION: _Op[DataplaneConfigurationResponse] = _Op(
    DataplaneConfigurationResponse, EntityKind.CONFIGURATION, dataplane=True
)
_DEPLOYMENT_FILES: _Op[ManifestFilesResponse] = _Op(
    ManifestFilesResponse, EntityKind.DEPLOYMENT, dataplane=True
)
_DEPLOYMENT_LIST: _Op[ListPageDeploymentResponse] = _Op(
    ListPageDeploymentResponse, EntityKind.WORKSPACE
)
_BULK_CANCEL: _Op[CancelJobRunsResponse] = _Op(
    CancelJobRunsResponse, EntityKind.WORKSPACE
)
#: The runtime answers with a bare array, so the check is against ``list``.
_DATAPLANE_LIST: _Op[DataplaneCatalog] = _Op(DataplaneCatalog, EntityKind.DATAPLANE)
_RUN: _Op[DetailedJobRunResponse] = _Op(DetailedJobRunResponse, EntityKind.JOB_RUN)
_RUN_LIST: _Op[ListPageDetailedJobRunResponse] = _Op(
    ListPageDetailedJobRunResponse, EntityKind.WORKSPACE
)
_DATAPLANE_TOKEN: _Op[IssueDataplaneTokenWorkspaceResponse] = _Op(
    IssueDataplaneTokenWorkspaceResponse, EntityKind.WORKSPACE
)
#: Addressed by job ID, so a refusal to start reports as that job.
_STARTED_RUN: _Op[DetailedJobRunResponse] = _Op(DetailedJobRunResponse, EntityKind.JOB)
_EXTERNAL_RUN: _Op[ExternalJobRunResponse] = _Op(
    ExternalJobRunResponse, EntityKind.JOB_RUN
)
#: Addressed by job ref, so a refusal to start reports as that job.
_STARTED_EXTERNAL_RUN: _Op[ExternalJobRunResponse] = _Op(
    ExternalJobRunResponse, EntityKind.JOB
)
_VARIABLE_CHANGE: _Op[UpdatedVariablesResponse] = _Op(
    UpdatedVariablesResponse, EntityKind.VARIABLE, dataplane=True
)
_TELEMETRY_WATERMARK: _Op[TelemetryWatermarkResponse] = _Op(
    TelemetryWatermarkResponse, EntityKind.WORKSPACE, dataplane=True
)
_PIPELINE_RUN: _Op[DetailedPipelineRunResponse] = _Op(
    DetailedPipelineRunResponse, EntityKind.PIPELINE_RUN, dataplane=True
)
#: Addressed by job run ID, so a missing result reports as that job run.
_JOB_RESULT: _Op[JobResultResponse] = _Op(
    JobResultResponse, EntityKind.JOB_RUN, dataplane=True
)
#: Addressed by job run ID too, so a missing envelope reports as that job run.
_JOB_RESULT_TRACE: _Op[JobResultTraceResponse] = _Op(
    JobResultTraceResponse, EntityKind.JOB_RUN, dataplane=True
)
_PIPELINE_RUN_LIST: _Op[ListPagePipelineRunResponse] = _Op(
    ListPagePipelineRunResponse, EntityKind.WORKSPACE, dataplane=True
)
_PIPELINE_RUN_TRACE: _Op[PipelineRunTraceResponse] = _Op(
    PipelineRunTraceResponse, EntityKind.PIPELINE_RUN, dataplane=True
)
_PIPELINE_OVERVIEW: _Op[ListPagePipelineStatsResponse] = _Op(
    ListPagePipelineStatsResponse, EntityKind.WORKSPACE, dataplane=True
)
_DATASET_OVERVIEW: _Op[ListPageDatasetStatsResponse] = _Op(
    ListPageDatasetStatsResponse, EntityKind.WORKSPACE, dataplane=True
)
_VARIABLES: _Op[WorkspaceVariablesResponse] = _Op(
    WorkspaceVariablesResponse, EntityKind.WORKSPACE, dataplane=True
)
_TRIGGERED_JOBS: _Op[TriggerJobsResponse] = _Op(
    TriggerJobsResponse, EntityKind.WORKSPACE
)
_WORKSPACE: _Op[WorkspaceResponse] = _Op(WorkspaceResponse, EntityKind.WORKSPACE)
_WORKSPACE_LIST: _Op[ListPageOrganizationWorkspaceResponse] = _Op(
    ListPageOrganizationWorkspaceResponse, EntityKind.ORGANIZATION
)
_WORKSPACE_MEMBER_LIST: _Op[ListPageWorkspaceMemberResponse] = _Op(
    ListPageWorkspaceMemberResponse, EntityKind.WORKSPACE
)
_JOB_DETAIL: _Op[DetailedJobResponse] = _Op(DetailedJobResponse, EntityKind.JOB)
_JOB_LIST: _Op[ListPageDetailedJobResponse] = _Op(
    ListPageDetailedJobResponse, EntityKind.WORKSPACE
)
_JOB: _Op[JobResponse] = _Op(JobResponse, EntityKind.JOB)
_LOG: _Op[LogLine] = _Op(LogLine, EntityKind.JOB_RUN, dataplane=True)
# The statuses that a bulk cancel looks for. A cancelling job run already stops.
_ACTIVE_RUN_STATUSES = [
    GenRunStatus.PENDING,
    GenRunStatus.STARTING,
    GenRunStatus.RUNNING,
]
# The widest page that the runtime serves, so a ref lookup is one call for most
# workspaces.
_LOOKUP_PAGE = 1000

#: The logs service is on the data plane of the workspace, so its reads use the
#: client already minted for that plane, not a second one.
_LOGS_READ = "/logs/v1/workspaces/{workspace_id}/job-runs/{run_id}/logs"
_LOGS_STREAM = "/logs/v1/workspaces/{workspace_id}/job-runs/{run_id}/log-stream"
_NDJSON = "application/x-ndjson"
_SSE = "text/event-stream"

#: A live stream is idle between lines, so only the connect half can time out.
_STREAM_TIMEOUT = httpx.Timeout(30.0, read=None)

#: Without follow, the stream replays the stored lines and stops. The runtime never
#: marks where the replay ends, so a gap this long stands in for it.
_REPLAY_TIMEOUT = httpx.Timeout(30.0, read=1.0)

#: A workspace can be large and the server parses the tarball before answering.
_UPLOAD_TIMEOUT = httpx.Timeout(300.0, connect=30.0)

_TAR_MIME = "application/x-tar"
_JSON_MIME = "application/json"

_DEPLOY_REPORT: _Op[DeployWorkspaceResponse] = _Op(
    DeployWorkspaceResponse, EntityKind.JOB
)
_DEPLOYMENT_UPLOAD: _Op[IssueUploadDeploymentResponse] = _Op(
    IssueUploadDeploymentResponse, EntityKind.DEPLOYMENT
)
_CONFIGURATION_UPLOAD: _Op[IssueUploadConfigurationResponse] = _Op(
    IssueUploadConfigurationResponse, EntityKind.CONFIGURATION
)


C = TypeVar("C")


def _one_credential(
    token: str | None, credentials: C | None, wrap: Callable[[str], C]
) -> C:
    """Resolve the two ways to name a credential to one.

    Args:
        token: A static token, if that is how the caller named it.
        credentials: A rotating credential, if that is how they named it.
        wrap: Turns a static token into the same shape.

    Returns:
        Whichever was given.

    Raises:
        ValueError: Both were given, or neither.
    """
    if token is not None and credentials is not None:
        raise ValueError(
            "pass token or credentials, not both. The credentials already supply "
            "the token."
        )
    if credentials is not None:
        return credentials
    if token is None:
        raise ValueError("pass a token, or credentials that supply one")
    return wrap(token)


class _CredentialsAuth(httpx.Auth):
    """Attaches the credential of the caller, and renews it once after a rejection.

    The control-plane twin of the data-plane re-mint: after a 401, it renews the
    credential once. The SDK owns the client either way, and only the source of
    the token differs.
    """

    def __init__(self, credentials: Credentials) -> None:
        self._credentials = credentials

    def auth_flow(
        self, request: httpx.Request
    ) -> Generator[httpx.Request, httpx.Response, None]:
        _bearer(request, self._credentials.token())
        response = yield request
        if response.status_code != HTTPStatus.UNAUTHORIZED:
            return
        fresh = self._credentials.refreshed()
        if fresh is None:
            # _unwrap turns the 401 the caller still holds into NotAuthenticated.
            return
        _bearer(request, fresh)
        yield request


class _AsyncCredentialsAuth(httpx.Auth):
    """The awaited twin of :class:`_CredentialsAuth`.

    ``async_auth_flow`` is implemented, not inherited: httpx runs an inherited sync
    flow in a worker thread and awaits nothing.
    """

    def __init__(self, credentials: AsyncCredentials) -> None:
        self._credentials = credentials

    async def async_auth_flow(
        self, request: httpx.Request
    ) -> AsyncGenerator[httpx.Request, httpx.Response]:
        _bearer(request, await self._credentials.token())
        response = yield request
        if response.status_code != HTTPStatus.UNAUTHORIZED:
            return
        fresh = await self._credentials.refreshed()
        if fresh is None:
            return
        _bearer(request, fresh)
        yield request


class Transport(Protocol):
    """What ``domain`` can ask of the network. Tests replace it with a fake."""

    def get_organization(self, *, organization_id: str) -> OrganizationResponse: ...

    def get_me(self) -> MeResponse: ...

    def get_organization_me(
        self, *, organization_id: str
    ) -> OrganizationMeResponse: ...

    def get_workspace_me(self, *, workspace_id: str) -> WorkspaceMeResponse: ...

    def list_organizations(
        self, *, limit: int, offset: int
    ) -> ListPageOrganizationResponse: ...

    def set_region_organization(
        self, *, organization_id: str, dataplane_id: str
    ) -> OrganizationResponse: ...

    def create_workspace(
        self, *, organization_id: str, name: str, description: str | None
    ) -> WorkspaceResponse: ...

    def publish_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    def unpublish_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    def trigger_jobs(
        self,
        *,
        workspace_id: str,
        job_refs: Sequence[str] | None,
        selectors: Sequence[str] | None,
        profile: str | None | Keep,
        refresh: bool,
        dry_run: bool,
    ) -> TriggerJobsResponse: ...

    def create_run(
        self,
        *,
        workspace_id: str,
        job_id: str,
        trigger: str,
        profile: str | None | Keep,
        refresh: bool,
        skip_freshness: bool,
    ) -> DetailedJobRunResponse: ...

    def create_external_job_run(
        self,
        *,
        workspace_id: str,
        job_ref: str,
        external_id: str,
        scheduled_at: datetime | None,
        trigger: str,
        dlt_version: str,
        refresh: bool,
        previous_job_run_id: str | None,
        external_details: Mapping[str, Any] | None,
        runner_bootstrap_version: int | None,
    ) -> ExternalJobRunResponse: ...

    def get_external_job_run(
        self, *, workspace_id: str, run_id: str
    ) -> ExternalJobRunResponse: ...

    def finish_external_job_run(
        self,
        *,
        workspace_id: str,
        run_id: str,
        status: str,
        started_at: datetime | None,
        finished_at: datetime,
        external_details: Mapping[str, Any] | None,
        exit_code: int | None,
        exit_reason: str | None,
    ) -> ExternalJobRunResponse: ...

    def change_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | None,
        plain: Mapping[str, str],
        secret: Mapping[str, str],
        deletes: Sequence[str],
    ) -> UpdatedVariablesResponse: ...

    def list_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | Keep,
        workspace: bool,
    ) -> WorkspaceVariablesResponse: ...

    def get_workspace(self, *, workspace_id: str) -> WorkspaceResponse: ...

    def list_workspaces(
        self, *, organization_id: str, limit: int, offset: int
    ) -> ListPageOrganizationWorkspaceResponse: ...

    def list_workspace_members(
        self, *, workspace_id: str, limit: int, offset: int
    ) -> ListPageWorkspaceMemberResponse: ...

    def update_workspace(
        self, *, workspace_id: str, name: str | Keep, description: str | None | Keep
    ) -> WorkspaceResponse: ...

    def archive_workspace(self, *, workspace_id: str) -> WorkspaceResponse: ...

    def unarchive_workspace(self, *, workspace_id: str) -> WorkspaceResponse: ...

    def list_dataplanes(self) -> list[DataplaneResponse]: ...

    def get_run(self, *, workspace_id: str, run_id: str) -> DetailedJobRunResponse: ...

    def get_latest_run(
        self, *, workspace_id: str, job_id: str | None
    ) -> DetailedJobRunResponse: ...

    def list_runs(
        self,
        *,
        workspace_id: str,
        job_id: str | None,
        limit: int,
        offset: int,
        number: int | None,
    ) -> ListPageDetailedJobRunResponse: ...

    def cancel_run(
        self, *, workspace_id: str, run_id: str
    ) -> DetailedJobRunResponse: ...

    def cancel_runs(
        self, *, workspace_id: str, job_refs: Sequence[str], dry_run: bool
    ) -> CancelJobRunsResponse: ...

    def get_workspace_watermark(
        self, *, workspace_id: str, dataplane_url: str
    ) -> TelemetryWatermarkResponse: ...

    def get_pipeline_run(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> DetailedPipelineRunResponse: ...

    def get_job_run_result(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultResponse: ...

    def get_job_run_result_trace(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultTraceResponse: ...

    def get_pipeline_run_trace(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> PipelineRunTraceResponse: ...

    def list_pipeline_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        pipeline_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineStatsResponse: ...

    def list_dataset_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        dataset_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPageDatasetStatsResponse: ...

    def list_pipeline_runs(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        job_run_id: str | None,
        pipeline_name: str | None,
        status: str | None,
        dataset_name: str | None,
        destination_name: str | None,
        is_empty_run: bool | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineRunResponse: ...

    def get_configuration_files(
        self, *, workspace_id: str, dataplane_url: str, configuration_id: str
    ) -> ManifestFilesResponse: ...

    def get_deployment_files(
        self, *, workspace_id: str, dataplane_url: str, deployment_id: str
    ) -> ManifestFilesResponse: ...

    def get_configuration(
        self, *, workspace_id: str, configuration_id: str
    ) -> ConfigurationResponse: ...

    def get_configuration_latest(
        self, *, workspace_id: str
    ) -> ConfigurationResponse: ...

    def list_configurations(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageConfigurationResponse: ...

    def get_deployment(
        self, *, workspace_id: str, deployment_id: str
    ) -> DeploymentResponse: ...

    def get_deployment_latest(self, *, workspace_id: str) -> DeploymentResponse: ...

    def list_deployments(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageDeploymentResponse: ...

    def get_job(self, *, workspace_id: str, job_id: str) -> DetailedJobResponse: ...

    def list_jobs(
        self,
        *,
        workspace_id: str,
        limit: int,
        offset: int,
        archived: bool | Keep,
        ref: str | None,
    ) -> ListPageDetailedJobResponse: ...

    def pause_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    def resume_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    def archive_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    def unarchive_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    def upload_deployment(
        self,
        *,
        workspace_id: str,
        code: bytes | BinaryIO,
        requirements: bytes | BinaryIO,
    ) -> DataplaneDeploymentResponse: ...

    def upload_configuration(
        self, *, workspace_id: str, data: bytes | BinaryIO
    ) -> DataplaneConfigurationResponse: ...

    def deploy_manifest(
        self,
        *,
        workspace_id: str,
        jobs: Sequence[Mapping[str, Any]],
        manifest_hash: str,
        engine_version: int,
        deployment_module: str | None,
        description: str | None | Keep,
        dry_run: bool,
    ) -> DeployWorkspaceResponse: ...

    def read_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> Iterator[LogLine]: ...

    def stream_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str, follow: bool
    ) -> Iterator[LogLine]: ...

    def close(self) -> None: ...


class HttpTransport:
    """`Transport` over the generated sync clients."""

    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        credentials: Credentials | None = None,
        verify_ssl: bool = True,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> None:
        """Hold the clients that this transport calls through.

        Exactly one of ``token`` and ``credentials`` says how to authenticate
        the control plane.

        Args:
            token: A credential that does not change. Wrapped so there is one
                credential path.
            base_url: Control-plane base URL.
            credentials: Where the transport reads a rotating credential before
                each request. The transport renews it once if the runtime
                rejects it.
            verify_ssl: Applied to every client that this transport builds, the
                per-workspace and per-upload data-plane clients included, so the
                TLS choice of a caller applies on both planes.
            headers: Applied the same way.
            timeout: Seconds that a request may take, applied the same way.
                ``None`` waits without a limit. Uploads and log streams keep
                their own limits.

        Raises:
            ValueError: Both ``token`` and ``credentials``, or neither.
        """
        self._credentials = _one_credential(token, credentials, _Static)
        self._headers = _with_user_agent(headers)
        self._timeout = None if timeout is None else httpx.Timeout(timeout)
        self._api = Client(
            base_url=base_url,
            timeout=self._timeout,
            verify_ssl=verify_ssl,
            headers=dict(self._headers),
            httpx_args={
                "auth": _CredentialsAuth(self._credentials),
                "event_hooks": _event_hooks(asynchronous=False),
            },
        )
        self._base_url = base_url
        self._verify_ssl = verify_ssl
        self._dataplane_clients: dict[str, _Minted] = {}

    def __repr__(self) -> str:
        # Never repr a client: they hold raw tokens, the minted ones included.
        return f"<HttpTransport base_url={self._base_url!r} token='***'>"

    def close(self) -> None:
        """Close every connection that this transport opened, on either plane."""
        _shut(self._api)
        for held in self._dataplane_clients.values():
            _shut(held.client)
        self._dataplane_clients.clear()

    def _dataplane_client(
        self, workspace_id: str, dataplane_url: str, *, remint: bool = False
    ) -> DataplaneApiClient:
        """Return a data-plane client for one workspace, and mint a token when needed.

        One token covers every capability that the role of the caller allows, so
        the cache key is the workspace. Two concurrent callers can both mint a
        token. The latest write wins.

        Args:
            workspace_id: Whose data plane to reach.
            dataplane_url: The base URL of that data plane.
            remint: Whether to ignore a cached token, however fresh.

        Returns:
            A client carrying an unexpired token.
        """
        held = self._dataplane_clients.get(workspace_id)
        cached = _cached_dataplane(held, remint=remint)
        if cached is not None:
            return cached
        minted = _unwrap(
            issue_dataplane_token_workspace.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _DATAPLANE_TOKEN,
            workspace_id,
        )
        fresh = _hold_dataplane(
            minted,
            dataplane_url,
            self._verify_ssl,
            self._headers,
            self._timeout,
            asynchronous=False,
        )
        if held is not None:
            _shut(held.client)
        self._dataplane_clients[workspace_id] = fresh
        return fresh.client

    def _dataplane_call(
        self,
        fetch: Callable[[DataplaneApiClient], _Reply[T | E]],
        op: _Op[T],
        ref: str | None,
        *,
        workspace_id: str,
        dataplane_url: str,
    ) -> T:
        """Perform one data-plane call, and mint again once after a rejected token.

        Args:
            fetch: Performs the generated call against the data-plane client.
            op: The operation's success model and entity kind.
            ref: The ID or name that the call addresses.
            workspace_id: Whose data plane to reach.
            dataplane_url: The base URL of that data plane.

        Returns:
            The parsed success model.
        """
        with _transport_errors(op.kind, ref):
            resp = fetch(self._dataplane_client(workspace_id, dataplane_url))
            if resp.status_code == HTTPStatus.UNAUTHORIZED:
                # The SDK minted this token, so a rejection can mean that it
                # expired in flight. The caller's own credential is unaffected.
                resp = fetch(
                    self._dataplane_client(workspace_id, dataplane_url, remint=True)
                )
        return _unwrap(resp, op, ref)

    def _dataplane_logs(
        self,
        path: str,
        *,
        workspace_id: str,
        dataplane_url: str,
        run_id: str,
        sse: bool,
        follow: bool = True,
    ) -> Iterator[LogLine]:
        """Read one log body from the data plane, and mint again once if rejected.

        Hand-built, not generated: the spec declares the success body as
        ``application/x-ndjson``, which openapi-python-client does not parse, so
        both log operations generate with no usable model.

        Args:
            path: The logs route, already formatted.
            workspace_id: Whose data plane to reach.
            dataplane_url: The base URL of that data plane.
            run_id: The job run whose log is read.
            sse: Whether the body is SSE rather than NDJSON.
            follow: Whether the stream stays open. False replays the stored lines
                and stops. The runtime does not mark the end, so a read timeout
                after the body starts is the end, not a failure.

        Yields:
            One generated model per log line.
        """
        with _transport_errors(EntityKind.JOB_RUN, run_id):
            remint = False
            while True:
                client = self._dataplane_client(
                    workspace_id, dataplane_url, remint=remint
                )
                with client.get_httpx_client().stream(
                    "GET",
                    path,
                    headers={"Accept": _SSE if sse else _NDJSON},
                    timeout=_stream_timeout(sse, follow),
                ) as resp:
                    if resp.status_code == HTTPStatus.UNAUTHORIZED and not remint:
                        remint = True
                        continue
                    if resp.status_code != HTTPStatus.OK:
                        resp.read()
                        _unwrap(
                            _StreamReply(
                                HTTPStatus(resp.status_code),
                                resp.content,
                                resp.headers,
                            ),
                            _LOG,
                            run_id,
                        )
                    try:
                        yield from _log_rows(resp.iter_lines(), run_id, sse)
                    except httpx.ReadTimeout:
                        if follow:
                            raise
                    return

    def read_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> Iterator[LogLine]:
        return self._dataplane_logs(
            _logs_path(_LOGS_READ, workspace_id, run_id),
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
            run_id=run_id,
            sse=False,
        )

    def stream_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str, follow: bool
    ) -> Iterator[LogLine]:
        return self._dataplane_logs(
            _logs_path(_LOGS_STREAM, workspace_id, run_id),
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
            run_id=run_id,
            sse=True,
            follow=follow,
        )

    def list_dataplanes(self) -> list[DataplaneResponse]:
        return _call(
            lambda: list_dataplanes.sync_detailed(client=self._api),
            _DATAPLANE_LIST,
            None,
        ).items

    def get_run(self, *, workspace_id: str, run_id: str) -> DetailedJobRunResponse:
        return _call(
            lambda: get_job_run.sync_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api
            ),
            _RUN,
            run_id,
        )

    def get_latest_run(
        self, *, workspace_id: str, job_id: str | None
    ) -> DetailedJobRunResponse:
        page = self.list_runs(
            workspace_id=workspace_id, limit=1, offset=0, job_id=job_id, number=None
        )
        return _latest(page)

    def list_runs(
        self,
        *,
        workspace_id: str,
        job_id: str | None,
        limit: int,
        offset: int,
        number: int | None,
    ) -> ListPageDetailedJobRunResponse:
        return _call(
            lambda: list_job_runs.sync_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                job_id=UUID(job_id) if job_id else API_UNSET,
                number=API_UNSET if number is None else number,
            ),
            _RUN_LIST,
            workspace_id,
        )

    def cancel_run(self, *, workspace_id: str, run_id: str) -> DetailedJobRunResponse:
        return _call(
            lambda: cancel_job_run.sync_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api
            ),
            _RUN,
            run_id,
        )

    def cancel_runs(
        self, *, workspace_id: str, job_refs: Sequence[str], dry_run: bool
    ) -> CancelJobRunsResponse:
        run_ids = self._active_run_ids(workspace_id, job_refs)
        if not run_ids:
            return CancelJobRunsResponse(succeeded=[], failed=[], skipped=[])
        body = CancelJobRunsRequest(job_run_ids=run_ids, dry_run=dry_run)
        return _call(
            lambda: cancel_job_runs.sync_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _BULK_CANCEL,
            workspace_id,
        )

    def _job_ids_by_ref(
        self, workspace_id: str, refs: Sequence[str]
    ) -> dict[str, UUID]:
        """Return the non-archived jobs among ``refs``, paged in bulk."""
        wanted = set(refs)
        found: dict[str, UUID] = {}
        offset = 0
        while True:
            page = self.list_jobs(
                workspace_id=workspace_id,
                limit=_LOOKUP_PAGE,
                offset=offset,
                archived=False,
                ref=None,
            )
            found.update(
                (job.job_ref, job.id) for job in page.items if job.job_ref in wanted
            )
            offset += len(page.items)
            if not page.items or offset >= page.total or wanted <= found.keys():
                return found

    def _active_run_ids(self, workspace_id: str, refs: Sequence[str]) -> list[UUID]:
        """Return the active job runs of the jobs that ``refs`` names, paged in bulk."""
        wanted = set(refs)
        run_ids: list[UUID] = []
        offset = 0
        while True:
            page = _call(
                lambda: list_job_runs.sync_detailed(
                    UUID(workspace_id),
                    client=self._api,
                    status=_ACTIVE_RUN_STATUSES,
                    include_system_job_runs=True,
                    limit=_LOOKUP_PAGE,
                    offset=offset,  # noqa: B023 -- _call runs the fetch before the loop moves offset
                ),
                _RUN_LIST,
                workspace_id,
            )
            run_ids.extend(run.id for run in page.items if run.job.job_ref in wanted)
            offset += len(page.items)
            if not page.items or offset >= page.total:
                return run_ids

    def list_pipeline_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        pipeline_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineStatsResponse:
        return self._dataplane_call(
            lambda dp: list_pipeline_stats.sync_detailed(
                UUID(workspace_id),
                client=_as_telemetry(dp),
                start=start,
                end=end,
                timezone="UTC",
                limit=limit,
                offset=offset,
                pipeline_name=[pipeline_name] if pipeline_name else TELEMETRY_UNSET,
                latest_status=(
                    [GenPipelineRunStatus(latest_status)]
                    if latest_status
                    else TELEMETRY_UNSET
                ),
                latest_destination_name=(
                    [latest_destination_name]
                    if latest_destination_name
                    else TELEMETRY_UNSET
                ),
            ),
            _PIPELINE_OVERVIEW,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def list_dataset_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        dataset_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPageDatasetStatsResponse:
        return self._dataplane_call(
            lambda dp: list_dataset_stats.sync_detailed(
                UUID(workspace_id),
                client=_as_telemetry(dp),
                start=start,
                end=end,
                timezone="UTC",
                limit=limit,
                offset=offset,
                dataset_name=[dataset_name] if dataset_name else TELEMETRY_UNSET,
                latest_status=(
                    [GenPipelineRunStatus(latest_status)]
                    if latest_status
                    else TELEMETRY_UNSET
                ),
                latest_destination_name=(
                    [latest_destination_name]
                    if latest_destination_name
                    else TELEMETRY_UNSET
                ),
            ),
            _DATASET_OVERVIEW,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_pipeline_run_trace(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> PipelineRunTraceResponse:
        return self._dataplane_call(
            lambda dp: get_pipeline_run_trace.sync_detailed(
                UUID(workspace_id),
                UUID(pipeline_run_id),
                client=_as_telemetry(dp),
            ),
            _PIPELINE_RUN_TRACE,
            pipeline_run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_pipeline_run(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> DetailedPipelineRunResponse:
        return self._dataplane_call(
            lambda dp: get_pipeline_run.sync_detailed(
                UUID(workspace_id),
                UUID(pipeline_run_id),
                client=_as_telemetry(dp),
            ),
            _PIPELINE_RUN,
            pipeline_run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_job_run_result(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultResponse:
        return self._dataplane_call(
            lambda dp: get_job_run_result.sync_detailed(
                UUID(workspace_id),
                UUID(run_id),
                client=_as_telemetry(dp),
            ),
            _JOB_RESULT,
            run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_job_run_result_trace(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultTraceResponse:
        return self._dataplane_call(
            lambda dp: get_job_run_result_trace.sync_detailed(
                UUID(workspace_id),
                UUID(run_id),
                client=_as_telemetry(dp),
            ),
            _JOB_RESULT_TRACE,
            run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def list_pipeline_runs(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        job_run_id: str | None,
        pipeline_name: str | None,
        status: str | None,
        dataset_name: str | None,
        destination_name: str | None,
        is_empty_run: bool | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineRunResponse:
        return self._dataplane_call(
            lambda dp: list_pipeline_runs.sync_detailed(
                UUID(workspace_id),
                client=_as_telemetry(dp),
                start=start,
                end=end,
                timezone="UTC",
                limit=limit,
                offset=offset,
                job_run_id=[UUID(job_run_id)] if job_run_id else TELEMETRY_UNSET,
                pipeline_name=[pipeline_name] if pipeline_name else TELEMETRY_UNSET,
                status=([GenPipelineRunStatus(status)] if status else TELEMETRY_UNSET),
                dataset_name=[dataset_name] if dataset_name else TELEMETRY_UNSET,
                destination_name=(
                    [destination_name] if destination_name else TELEMETRY_UNSET
                ),
                is_empty_run=is_empty_run
                if is_empty_run is not None
                else TELEMETRY_UNSET,
            ),
            _PIPELINE_RUN_LIST,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_workspace_watermark(
        self, *, workspace_id: str, dataplane_url: str
    ) -> TelemetryWatermarkResponse:
        return self._dataplane_call(
            lambda dp: get_workspace_watermark.sync_detailed(
                UUID(workspace_id), client=_as_telemetry(dp)
            ),
            _TELEMETRY_WATERMARK,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_configuration_files(
        self, *, workspace_id: str, dataplane_url: str, configuration_id: str
    ) -> ManifestFilesResponse:
        return self._dataplane_call(
            lambda dp: get_configuration_files.sync_detailed(
                UUID(workspace_id), UUID(configuration_id), client=dp
            ),
            _CONFIGURATION_FILES,
            configuration_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_deployment_files(
        self, *, workspace_id: str, dataplane_url: str, deployment_id: str
    ) -> ManifestFilesResponse:
        return self._dataplane_call(
            lambda dp: get_deployment_files.sync_detailed(
                UUID(workspace_id), UUID(deployment_id), client=dp
            ),
            _DEPLOYMENT_FILES,
            deployment_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def change_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | None,
        plain: Mapping[str, str],
        secret: Mapping[str, str],
        deletes: Sequence[str],
    ) -> UpdatedVariablesResponse:
        body = _variables_change(profile, plain, secret, deletes)
        return self._dataplane_call(
            lambda dp: update_workspace_variables.sync_detailed(
                UUID(workspace_id), client=dp, body=body
            ),
            _VARIABLE_CHANGE,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def list_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | Keep,
        workspace: bool,
    ) -> WorkspaceVariablesResponse:
        # Mutually exclusive on the wire. `domain` keeps them so.
        return self._dataplane_call(
            lambda dp: list_workspace_variables.sync_detailed(
                UUID(workspace_id),
                client=dp,
                scope_profile=_wire(profile, DATAPLANE_UNSET),
                is_workspace_scope=True if workspace else DATAPLANE_UNSET,
            ),
            _VARIABLES,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    def get_organization(self, *, organization_id: str) -> OrganizationResponse:
        return _call(
            lambda: get_organization.sync_detailed(
                UUID(organization_id), client=self._api
            ),
            _ORGANIZATION,
            organization_id,
        )

    def get_me(self) -> MeResponse:
        return _call(
            lambda: get_me.sync_detailed(client=self._api),
            _CURRENT_USER,
            None,
        )

    def get_organization_me(self, *, organization_id: str) -> OrganizationMeResponse:
        return _call(
            lambda: get_organization_me.sync_detailed(
                UUID(organization_id), client=self._api
            ),
            _ORGANIZATION_ME,
            organization_id,
        )

    def get_workspace_me(self, *, workspace_id: str) -> WorkspaceMeResponse:
        return _call(
            lambda: get_workspace_me.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE_ME,
            workspace_id,
        )

    def list_organizations(
        self, *, limit: int, offset: int
    ) -> ListPageOrganizationResponse:
        return _call(
            lambda: list_organizations.sync_detailed(
                client=self._api, limit=limit, offset=offset
            ),
            _ORGANIZATION_LIST,
            # Addresses no particular organization: it lists what the caller can see.
            None,
        )

    def set_region_organization(
        self, *, organization_id: str, dataplane_id: str
    ) -> OrganizationResponse:
        body = SetRegionOrganizationRequest(dataplane_id=dataplane_id)
        return _call(
            lambda: set_region_organization.sync_detailed(
                UUID(organization_id), client=self._api, body=body
            ),
            _ORGANIZATION,
            organization_id,
        )

    def create_workspace(
        self, *, organization_id: str, name: str, description: str | None
    ) -> WorkspaceResponse:
        body = CreateWorkspaceRequest(name=name, description=description)
        return _call(
            lambda: create_workspace.sync_detailed(
                UUID(organization_id), client=self._api, body=body
            ),
            _WORKSPACE,
            name,
        )

    def publish_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return _call(
            lambda: publish_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    def unpublish_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return _call(
            lambda: unpublish_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    def trigger_jobs(
        self,
        *,
        workspace_id: str,
        job_refs: Sequence[str] | None,
        selectors: Sequence[str] | None,
        profile: str | None | Keep,
        refresh: bool,
        dry_run: bool,
    ) -> TriggerJobsResponse:
        job_ids = (
            None
            if job_refs is None
            else _required_job_ids(
                job_refs, self._job_ids_by_ref(workspace_id, job_refs)
            )
        )
        body = TriggerJobsRequest(
            job_ids=job_ids if job_ids is not None else API_UNSET,
            selectors=list(selectors) if selectors is not None else API_UNSET,
            profile=_wire(profile, API_UNSET),
            refresh=refresh,
            dry_run=dry_run,
        )
        return _call(
            lambda: trigger_jobs.sync_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _TRIGGERED_JOBS,
            workspace_id,
        )

    def create_run(
        self,
        *,
        workspace_id: str,
        job_id: str,
        trigger: str,
        profile: str | None | Keep,
        refresh: bool,
        skip_freshness: bool,
    ) -> DetailedJobRunResponse:
        body = CreateJobRunRequest(
            job_id=UUID(job_id),
            trigger=trigger,
            profile=_wire(profile, API_UNSET),
            refresh=refresh,
            skip_freshness=skip_freshness,
        )
        return _call(
            lambda: create_job_run.sync_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _STARTED_RUN,
            job_id,
        )

    def create_external_job_run(
        self,
        *,
        workspace_id: str,
        job_ref: str,
        external_id: str,
        scheduled_at: datetime | None,
        trigger: str,
        dlt_version: str,
        refresh: bool,
        previous_job_run_id: str | None,
        external_details: Mapping[str, Any] | None,
        runner_bootstrap_version: int | None,
    ) -> ExternalJobRunResponse:
        body = CreateExternalJobRunRequest(
            job_ref=job_ref,
            external_id=external_id,
            scheduled_at=scheduled_at,
            trigger=trigger,
            dlt_version=dlt_version,
            refresh=refresh,
            previous_job_run_id=(
                UUID(previous_job_run_id) if previous_job_run_id else None
            ),
            external_details=_external_details(external_details),
            runner_bootstrap_version=runner_bootstrap_version,
        )
        return _call(
            lambda: create_external_job_run.sync_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _STARTED_EXTERNAL_RUN,
            job_ref,
        )

    def get_external_job_run(
        self, *, workspace_id: str, run_id: str
    ) -> ExternalJobRunResponse:
        return _call(
            lambda: get_external_job_run.sync_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api
            ),
            _EXTERNAL_RUN,
            run_id,
        )

    def finish_external_job_run(
        self,
        *,
        workspace_id: str,
        run_id: str,
        status: str,
        started_at: datetime | None,
        finished_at: datetime,
        external_details: Mapping[str, Any] | None,
        exit_code: int | None,
        exit_reason: str | None,
    ) -> ExternalJobRunResponse:
        body = FinishExternalJobRunRequest(
            status=FinishExternalJobRunRequestStatus(status),
            started_at=started_at,
            finished_at=finished_at,
            external_details=_external_details(external_details),
            exit_code=exit_code,
            exit_reason=None
            if exit_reason is None
            else ExternalRunExitReason(exit_reason),
        )
        return _call(
            lambda: finish_external_job_run.sync_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api, body=body
            ),
            _EXTERNAL_RUN,
            run_id,
        )

    def get_workspace(self, *, workspace_id: str) -> WorkspaceResponse:
        return _call(
            lambda: get_workspace.sync_detailed(UUID(workspace_id), client=self._api),
            _WORKSPACE,
            workspace_id,
        )

    def list_workspaces(
        self, *, organization_id: str, limit: int, offset: int
    ) -> ListPageOrganizationWorkspaceResponse:
        return _call(
            lambda: list_workspaces.sync_detailed(
                UUID(organization_id), client=self._api, limit=limit, offset=offset
            ),
            _WORKSPACE_LIST,
            organization_id,
        )

    def list_workspace_members(
        self, *, workspace_id: str, limit: int, offset: int
    ) -> ListPageWorkspaceMemberResponse:
        return _call(
            lambda: list_workspace_members.sync_detailed(
                UUID(workspace_id), client=self._api, limit=limit, offset=offset
            ),
            _WORKSPACE_MEMBER_LIST,
            workspace_id,
        )

    def update_workspace(
        self, *, workspace_id: str, name: str | Keep, description: str | None | Keep
    ) -> WorkspaceResponse:
        body = UpdateWorkspaceRequest(
            name=_wire(name, API_UNSET),
            description=_wire(description, API_UNSET),
        )
        return _call(
            lambda: update_workspace.sync_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _WORKSPACE,
            workspace_id,
        )

    def archive_workspace(self, *, workspace_id: str) -> WorkspaceResponse:
        return _call(
            lambda: archive_workspace.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE,
            workspace_id,
        )

    def unarchive_workspace(self, *, workspace_id: str) -> WorkspaceResponse:
        return _call(
            lambda: unarchive_workspace.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE,
            workspace_id,
        )

    def upload_deployment(
        self,
        *,
        workspace_id: str,
        code: bytes | BinaryIO,
        requirements: bytes | BinaryIO,
    ) -> DataplaneDeploymentResponse:
        """Upload a deployment with two generated operations.

        The first operation addresses the second: the create call mints an ID, a
        URL and a token scoped to this one upload. Nothing else can supply them,
        so the pair is one method.

        Args:
            workspace_id: Workspace to deploy into.
            code: The package archive.
            requirements: The requirements that go with the code.

        Returns:
            The stored deployment, as the data plane wrote it back.
        """
        initiated = _call(
            lambda: issue_upload_deployment.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _DEPLOYMENT_UPLOAD,
            workspace_id,
        )
        client, deployment_id = _upload_target(
            initiated,
            workspace_id,
            initiated.deployment_id,
            "deployments",
            EntityKind.DEPLOYMENT,
            self._verify_ssl,
            self._headers,
        )
        body = UploadDeploymentRequest(
            file=_as_file(code, "workspace.tar.gz", _TAR_MIME),
            requirements_file=_as_file(requirements, "requirements.json", _JSON_MIME),
        )
        try:
            return _call(
                lambda: upload_deployment.sync_detailed(
                    UUID(workspace_id), deployment_id, client=client, body=body
                ),
                _DP_DEPLOYMENT,
                str(deployment_id),
            )
        finally:
            _shut(client)

    def upload_configuration(
        self, *, workspace_id: str, data: bytes | BinaryIO
    ) -> DataplaneConfigurationResponse:
        """Upload a configuration, like ``upload_deployment`` uploads a deployment.

        Args:
            workspace_id: Workspace to store the configuration in.
            data: The configuration archive.

        Returns:
            The stored configuration, as the data plane wrote it back.
        """
        initiated = _call(
            lambda: issue_upload_configuration.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _CONFIGURATION_UPLOAD,
            workspace_id,
        )
        client, configuration_id = _upload_target(
            initiated,
            workspace_id,
            initiated.configuration_id,
            "configurations",
            EntityKind.CONFIGURATION,
            self._verify_ssl,
            self._headers,
        )
        body = UploadConfigurationBody(
            file=_as_file(data, "configurations.tar.gz", _TAR_MIME)
        )
        try:
            return _call(
                lambda: upload_configuration.sync_detailed(
                    UUID(workspace_id), configuration_id, client=client, body=body
                ),
                _DP_CONFIGURATION,
                str(configuration_id),
            )
        finally:
            _shut(client)

    def deploy_manifest(
        self,
        *,
        workspace_id: str,
        jobs: Sequence[Mapping[str, Any]],
        manifest_hash: str,
        engine_version: int,
        deployment_module: str | None,
        description: str | None | Keep,
        dry_run: bool,
    ) -> DeployWorkspaceResponse:
        body = _manifest_body(
            jobs, manifest_hash, engine_version, deployment_module, description, dry_run
        )
        return _call(
            lambda: deploy_workspace.sync_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _DEPLOY_REPORT,
            workspace_id,
        )

    def get_configuration(
        self, *, workspace_id: str, configuration_id: str
    ) -> ConfigurationResponse:
        return _call(
            lambda: get_configuration.sync_detailed(
                UUID(workspace_id), UUID(configuration_id), client=self._api
            ),
            _CONFIGURATION,
            configuration_id,
        )

    def get_configuration_latest(self, *, workspace_id: str) -> ConfigurationResponse:
        return _call(
            lambda: get_configuration_latest.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _CONFIGURATION,
            "latest",
        )

    def list_configurations(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageConfigurationResponse:
        return _call(
            lambda: list_configurations.sync_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                version=API_UNSET if version is None else version,
            ),
            _CONFIGURATION_LIST,
            workspace_id,
        )

    def get_deployment(
        self, *, workspace_id: str, deployment_id: str
    ) -> DeploymentResponse:
        return _call(
            lambda: get_deployment.sync_detailed(
                UUID(workspace_id), UUID(deployment_id), client=self._api
            ),
            _DEPLOYMENT,
            deployment_id,
        )

    def get_deployment_latest(self, *, workspace_id: str) -> DeploymentResponse:
        return _call(
            lambda: get_deployment_latest.sync_detailed(
                UUID(workspace_id), client=self._api
            ),
            _DEPLOYMENT,
            "latest",
        )

    def list_deployments(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageDeploymentResponse:
        return _call(
            lambda: list_deployments.sync_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                version=API_UNSET if version is None else version,
            ),
            _DEPLOYMENT_LIST,
            workspace_id,
        )

    def get_job(self, *, workspace_id: str, job_id: str) -> DetailedJobResponse:
        return _call(
            lambda: get_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB_DETAIL,
            job_id,
        )

    def list_jobs(
        self,
        *,
        workspace_id: str,
        limit: int,
        offset: int,
        archived: bool | Keep,
        ref: str | None,
    ) -> ListPageDetailedJobResponse:
        return _call(
            lambda: list_jobs.sync_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                is_archived=_wire(archived, API_UNSET),
                ref=API_UNSET if ref is None else ref,
            ),
            _JOB_LIST,
            workspace_id,
        )

    def pause_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return _call(
            lambda: pause_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    def resume_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return _call(
            lambda: resume_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    def archive_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return _call(
            lambda: archive_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    def unarchive_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return _call(
            lambda: unarchive_job.sync_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )


class AsyncTransport(Protocol):
    """The async twin of `Transport`. Same operations, awaited."""

    async def get_organization(
        self, *, organization_id: str
    ) -> OrganizationResponse: ...

    async def get_me(self) -> MeResponse: ...

    async def get_organization_me(
        self, *, organization_id: str
    ) -> OrganizationMeResponse: ...

    async def get_workspace_me(self, *, workspace_id: str) -> WorkspaceMeResponse: ...

    async def list_organizations(
        self, *, limit: int, offset: int
    ) -> ListPageOrganizationResponse: ...

    async def set_region_organization(
        self, *, organization_id: str, dataplane_id: str
    ) -> OrganizationResponse: ...

    async def create_workspace(
        self, *, organization_id: str, name: str, description: str | None
    ) -> WorkspaceResponse: ...

    async def publish_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    async def unpublish_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    async def trigger_jobs(
        self,
        *,
        workspace_id: str,
        job_refs: Sequence[str] | None,
        selectors: Sequence[str] | None,
        profile: str | None | Keep,
        refresh: bool,
        dry_run: bool,
    ) -> TriggerJobsResponse: ...

    async def create_run(
        self,
        *,
        workspace_id: str,
        job_id: str,
        trigger: str,
        profile: str | None | Keep,
        refresh: bool,
        skip_freshness: bool,
    ) -> DetailedJobRunResponse: ...

    async def create_external_job_run(
        self,
        *,
        workspace_id: str,
        job_ref: str,
        external_id: str,
        scheduled_at: datetime | None,
        trigger: str,
        dlt_version: str,
        refresh: bool,
        previous_job_run_id: str | None,
        external_details: Mapping[str, Any] | None,
        runner_bootstrap_version: int | None,
    ) -> ExternalJobRunResponse: ...

    async def get_external_job_run(
        self, *, workspace_id: str, run_id: str
    ) -> ExternalJobRunResponse: ...

    async def finish_external_job_run(
        self,
        *,
        workspace_id: str,
        run_id: str,
        status: str,
        started_at: datetime | None,
        finished_at: datetime,
        external_details: Mapping[str, Any] | None,
        exit_code: int | None,
        exit_reason: str | None,
    ) -> ExternalJobRunResponse: ...

    async def change_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | None,
        plain: Mapping[str, str],
        secret: Mapping[str, str],
        deletes: Sequence[str],
    ) -> UpdatedVariablesResponse: ...

    async def list_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | Keep,
        workspace: bool,
    ) -> WorkspaceVariablesResponse: ...

    async def get_workspace(self, *, workspace_id: str) -> WorkspaceResponse: ...

    async def list_workspaces(
        self, *, organization_id: str, limit: int, offset: int
    ) -> ListPageOrganizationWorkspaceResponse: ...

    async def list_workspace_members(
        self, *, workspace_id: str, limit: int, offset: int
    ) -> ListPageWorkspaceMemberResponse: ...

    async def update_workspace(
        self, *, workspace_id: str, name: str | Keep, description: str | None | Keep
    ) -> WorkspaceResponse: ...

    async def archive_workspace(self, *, workspace_id: str) -> WorkspaceResponse: ...

    async def unarchive_workspace(self, *, workspace_id: str) -> WorkspaceResponse: ...

    async def list_dataplanes(self) -> list[DataplaneResponse]: ...

    async def get_run(
        self, *, workspace_id: str, run_id: str
    ) -> DetailedJobRunResponse: ...

    async def get_latest_run(
        self, *, workspace_id: str, job_id: str | None
    ) -> DetailedJobRunResponse: ...

    async def list_runs(
        self,
        *,
        workspace_id: str,
        job_id: str | None,
        limit: int,
        offset: int,
        number: int | None,
    ) -> ListPageDetailedJobRunResponse: ...

    async def cancel_run(
        self, *, workspace_id: str, run_id: str
    ) -> DetailedJobRunResponse: ...

    async def cancel_runs(
        self, *, workspace_id: str, job_refs: Sequence[str], dry_run: bool
    ) -> CancelJobRunsResponse: ...

    async def get_workspace_watermark(
        self, *, workspace_id: str, dataplane_url: str
    ) -> TelemetryWatermarkResponse: ...

    async def get_pipeline_run(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> DetailedPipelineRunResponse: ...

    async def get_job_run_result(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultResponse: ...

    async def get_job_run_result_trace(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultTraceResponse: ...

    async def get_pipeline_run_trace(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> PipelineRunTraceResponse: ...

    async def list_pipeline_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        pipeline_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineStatsResponse: ...

    async def list_dataset_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        dataset_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPageDatasetStatsResponse: ...

    async def list_pipeline_runs(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        job_run_id: str | None,
        pipeline_name: str | None,
        status: str | None,
        dataset_name: str | None,
        destination_name: str | None,
        is_empty_run: bool | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineRunResponse: ...

    async def get_configuration_files(
        self, *, workspace_id: str, dataplane_url: str, configuration_id: str
    ) -> ManifestFilesResponse: ...

    async def get_deployment_files(
        self, *, workspace_id: str, dataplane_url: str, deployment_id: str
    ) -> ManifestFilesResponse: ...

    async def get_configuration(
        self, *, workspace_id: str, configuration_id: str
    ) -> ConfigurationResponse: ...

    async def get_configuration_latest(
        self, *, workspace_id: str
    ) -> ConfigurationResponse: ...

    async def list_configurations(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageConfigurationResponse: ...

    async def get_deployment(
        self, *, workspace_id: str, deployment_id: str
    ) -> DeploymentResponse: ...

    async def get_deployment_latest(
        self, *, workspace_id: str
    ) -> DeploymentResponse: ...

    async def list_deployments(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageDeploymentResponse: ...

    async def get_job(
        self, *, workspace_id: str, job_id: str
    ) -> DetailedJobResponse: ...

    async def list_jobs(
        self,
        *,
        workspace_id: str,
        limit: int,
        offset: int,
        archived: bool | Keep,
        ref: str | None,
    ) -> ListPageDetailedJobResponse: ...

    async def pause_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    async def resume_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    async def archive_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    async def unarchive_job(self, *, workspace_id: str, job_id: str) -> JobResponse: ...

    async def upload_deployment(
        self,
        *,
        workspace_id: str,
        code: bytes | BinaryIO,
        requirements: bytes | BinaryIO,
    ) -> DataplaneDeploymentResponse: ...

    async def upload_configuration(
        self, *, workspace_id: str, data: bytes | BinaryIO
    ) -> DataplaneConfigurationResponse: ...

    async def deploy_manifest(
        self,
        *,
        workspace_id: str,
        jobs: Sequence[Mapping[str, Any]],
        manifest_hash: str,
        engine_version: int,
        deployment_module: str | None,
        description: str | None | Keep,
        dry_run: bool,
    ) -> DeployWorkspaceResponse: ...

    def read_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> AsyncIterator[LogLine]: ...

    def stream_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str, follow: bool
    ) -> AsyncIterator[LogLine]: ...

    async def aclose(self) -> None: ...


class AsyncHttpTransport:
    """`AsyncTransport` over the generated asyncio clients."""

    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        credentials: AsyncCredentials | None = None,
        verify_ssl: bool = True,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> None:
        """Hold the clients that this transport calls through.

        Exactly one of ``token`` and ``credentials`` says how to authenticate
        the control plane.

        Args:
            token: A credential that does not change. Wrapped so there is one
                credential path.
            base_url: Control-plane base URL.
            credentials: Where the transport reads a rotating credential before
                each request. The transport renews it once if the runtime
                rejects it.
            verify_ssl: Applied to every client that this transport builds, the
                per-workspace and per-upload data-plane clients included, so the
                TLS choice of a caller applies on both planes.
            headers: Applied the same way.
            timeout: Seconds that a request may take, applied the same way.
                ``None`` waits without a limit. Uploads and log streams keep
                their own limits.

        Raises:
            ValueError: Both ``token`` and ``credentials``, or neither.
        """
        self._credentials = _one_credential(token, credentials, _AsyncStatic)
        self._headers = _with_user_agent(headers)
        self._timeout = None if timeout is None else httpx.Timeout(timeout)
        self._api = Client(
            base_url=base_url,
            timeout=self._timeout,
            verify_ssl=verify_ssl,
            headers=dict(self._headers),
            httpx_args={
                "auth": _AsyncCredentialsAuth(self._credentials),
                "event_hooks": _event_hooks(asynchronous=True),
            },
        )
        self._base_url = base_url
        self._verify_ssl = verify_ssl
        self._dataplane_clients: dict[str, _Minted] = {}

    def __repr__(self) -> str:
        # Never repr a client: they hold raw tokens, the minted ones included.
        return f"<AsyncHttpTransport base_url={self._base_url!r} token='***'>"

    async def aclose(self) -> None:
        """Close every connection that this transport opened, on either plane."""
        await _ashut(self._api)
        for held in self._dataplane_clients.values():
            await _ashut(held.client)
        self._dataplane_clients.clear()

    async def _dataplane_client(
        self, workspace_id: str, dataplane_url: str, *, remint: bool = False
    ) -> DataplaneApiClient:
        """Return a data-plane client, like ``HttpTransport._dataplane_client``.

        Args:
            workspace_id: Whose data plane to reach.
            dataplane_url: The base URL of that data plane.
            remint: Whether to ignore a cached token, however fresh.

        Returns:
            A client carrying an unexpired token.
        """
        held = self._dataplane_clients.get(workspace_id)
        cached = _cached_dataplane(held, remint=remint)
        if cached is not None:
            return cached
        minted = _unwrap(
            await issue_dataplane_token_workspace.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _DATAPLANE_TOKEN,
            workspace_id,
        )
        fresh = _hold_dataplane(
            minted,
            dataplane_url,
            self._verify_ssl,
            self._headers,
            self._timeout,
            asynchronous=True,
        )
        if held is not None:
            await _ashut(held.client)
        self._dataplane_clients[workspace_id] = fresh
        return fresh.client

    async def _dataplane_call(
        self,
        fetch: Callable[[DataplaneApiClient], Awaitable[_Reply[T | E]]],
        op: _Op[T],
        ref: str | None,
        *,
        workspace_id: str,
        dataplane_url: str,
    ) -> T:
        """Perform one data-plane call, like ``HttpTransport._dataplane_call``.

        Args:
            fetch: Performs the generated call against the data-plane client.
            op: The operation's success model and entity kind.
            ref: The ID or name that the call addresses.
            workspace_id: Whose data plane to reach.
            dataplane_url: The base URL of that data plane.

        Returns:
            The parsed success model.
        """
        with _transport_errors(op.kind, ref):
            resp = await fetch(
                await self._dataplane_client(workspace_id, dataplane_url)
            )
            if resp.status_code == HTTPStatus.UNAUTHORIZED:
                resp = await fetch(
                    await self._dataplane_client(
                        workspace_id, dataplane_url, remint=True
                    )
                )
        return _unwrap(resp, op, ref)

    async def _dataplane_logs(
        self,
        path: str,
        *,
        workspace_id: str,
        dataplane_url: str,
        run_id: str,
        sse: bool,
        follow: bool = True,
    ) -> AsyncIterator[LogLine]:
        """Read one log body, like ``HttpTransport._dataplane_logs``.

        Args:
            path: The logs route, already formatted.
            workspace_id: Whose data plane to reach.
            dataplane_url: The base URL of that data plane.
            run_id: The job run whose log is read.
            sse: Whether the body is SSE rather than NDJSON.
            follow: Whether the stream stays open. False replays the stored lines
                and stops. The runtime does not mark the end.

        Yields:
            One generated model per log line.
        """
        with _transport_errors(EntityKind.JOB_RUN, run_id):
            remint = False
            while True:
                client = await self._dataplane_client(
                    workspace_id, dataplane_url, remint=remint
                )
                async with client.get_async_httpx_client().stream(
                    "GET",
                    path,
                    headers={"Accept": _SSE if sse else _NDJSON},
                    timeout=_stream_timeout(sse, follow),
                ) as resp:
                    if resp.status_code == HTTPStatus.UNAUTHORIZED and not remint:
                        remint = True
                        continue
                    if resp.status_code != HTTPStatus.OK:
                        await resp.aread()
                        _unwrap(
                            _StreamReply(
                                HTTPStatus(resp.status_code),
                                resp.content,
                                resp.headers,
                            ),
                            _LOG,
                            run_id,
                        )
                    reader = _Sse()
                    try:
                        async for line in resp.aiter_lines():
                            row = _log_row(reader, line, run_id, sse)
                            if row is not None:
                                yield row
                    except httpx.ReadTimeout:
                        if follow:
                            raise
                    return

    def read_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> AsyncIterator[LogLine]:
        return self._dataplane_logs(
            _logs_path(_LOGS_READ, workspace_id, run_id),
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
            run_id=run_id,
            sse=False,
        )

    def stream_logs(
        self, *, workspace_id: str, dataplane_url: str, run_id: str, follow: bool
    ) -> AsyncIterator[LogLine]:
        return self._dataplane_logs(
            _logs_path(_LOGS_STREAM, workspace_id, run_id),
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
            run_id=run_id,
            sse=True,
            follow=follow,
        )

    async def list_dataplanes(self) -> list[DataplaneResponse]:
        catalog = await _acall(
            lambda: list_dataplanes.asyncio_detailed(client=self._api),
            _DATAPLANE_LIST,
            None,
        )
        return catalog.items

    async def get_run(
        self, *, workspace_id: str, run_id: str
    ) -> DetailedJobRunResponse:
        return await _acall(
            lambda: get_job_run.asyncio_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api
            ),
            _RUN,
            run_id,
        )

    async def get_latest_run(
        self, *, workspace_id: str, job_id: str | None
    ) -> DetailedJobRunResponse:
        page = await self.list_runs(
            workspace_id=workspace_id, limit=1, offset=0, job_id=job_id, number=None
        )
        return _latest(page)

    async def list_runs(
        self,
        *,
        workspace_id: str,
        job_id: str | None,
        limit: int,
        offset: int,
        number: int | None,
    ) -> ListPageDetailedJobRunResponse:
        return await _acall(
            lambda: list_job_runs.asyncio_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                job_id=UUID(job_id) if job_id else API_UNSET,
                number=API_UNSET if number is None else number,
            ),
            _RUN_LIST,
            workspace_id,
        )

    async def cancel_run(
        self, *, workspace_id: str, run_id: str
    ) -> DetailedJobRunResponse:
        return await _acall(
            lambda: cancel_job_run.asyncio_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api
            ),
            _RUN,
            run_id,
        )

    async def cancel_runs(
        self, *, workspace_id: str, job_refs: Sequence[str], dry_run: bool
    ) -> CancelJobRunsResponse:
        run_ids = await self._active_run_ids(workspace_id, job_refs)
        if not run_ids:
            return CancelJobRunsResponse(succeeded=[], failed=[], skipped=[])
        body = CancelJobRunsRequest(job_run_ids=run_ids, dry_run=dry_run)
        return await _acall(
            lambda: cancel_job_runs.asyncio_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _BULK_CANCEL,
            workspace_id,
        )

    async def _job_ids_by_ref(
        self, workspace_id: str, refs: Sequence[str]
    ) -> dict[str, UUID]:
        """Return the non-archived jobs among ``refs``, paged in bulk."""
        wanted = set(refs)
        found: dict[str, UUID] = {}
        offset = 0
        while True:
            page = await self.list_jobs(
                workspace_id=workspace_id,
                limit=_LOOKUP_PAGE,
                offset=offset,
                archived=False,
                ref=None,
            )
            found.update(
                (job.job_ref, job.id) for job in page.items if job.job_ref in wanted
            )
            offset += len(page.items)
            if not page.items or offset >= page.total or wanted <= found.keys():
                return found

    async def _active_run_ids(
        self, workspace_id: str, refs: Sequence[str]
    ) -> list[UUID]:
        """Return the active job runs of the jobs that ``refs`` names, paged in bulk."""
        wanted = set(refs)
        run_ids: list[UUID] = []
        offset = 0
        while True:
            page = await _acall(
                lambda: list_job_runs.asyncio_detailed(
                    UUID(workspace_id),
                    client=self._api,
                    status=_ACTIVE_RUN_STATUSES,
                    include_system_job_runs=True,
                    limit=_LOOKUP_PAGE,
                    offset=offset,  # noqa: B023 -- _acall awaits the fetch before the loop moves offset
                ),
                _RUN_LIST,
                workspace_id,
            )
            run_ids.extend(run.id for run in page.items if run.job.job_ref in wanted)
            offset += len(page.items)
            if not page.items or offset >= page.total:
                return run_ids

    async def list_pipeline_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        pipeline_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineStatsResponse:
        return await self._dataplane_call(
            lambda dp: list_pipeline_stats.asyncio_detailed(
                UUID(workspace_id),
                client=_as_telemetry(dp),
                start=start,
                end=end,
                timezone="UTC",
                limit=limit,
                offset=offset,
                pipeline_name=[pipeline_name] if pipeline_name else TELEMETRY_UNSET,
                latest_status=(
                    [GenPipelineRunStatus(latest_status)]
                    if latest_status
                    else TELEMETRY_UNSET
                ),
                latest_destination_name=(
                    [latest_destination_name]
                    if latest_destination_name
                    else TELEMETRY_UNSET
                ),
            ),
            _PIPELINE_OVERVIEW,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def list_dataset_stats(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        dataset_name: str | None,
        latest_status: str | None,
        latest_destination_name: str | None,
        limit: int,
        offset: int,
    ) -> ListPageDatasetStatsResponse:
        return await self._dataplane_call(
            lambda dp: list_dataset_stats.asyncio_detailed(
                UUID(workspace_id),
                client=_as_telemetry(dp),
                start=start,
                end=end,
                timezone="UTC",
                limit=limit,
                offset=offset,
                dataset_name=[dataset_name] if dataset_name else TELEMETRY_UNSET,
                latest_status=(
                    [GenPipelineRunStatus(latest_status)]
                    if latest_status
                    else TELEMETRY_UNSET
                ),
                latest_destination_name=(
                    [latest_destination_name]
                    if latest_destination_name
                    else TELEMETRY_UNSET
                ),
            ),
            _DATASET_OVERVIEW,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_pipeline_run_trace(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> PipelineRunTraceResponse:
        return await self._dataplane_call(
            lambda dp: get_pipeline_run_trace.asyncio_detailed(
                UUID(workspace_id),
                UUID(pipeline_run_id),
                client=_as_telemetry(dp),
            ),
            _PIPELINE_RUN_TRACE,
            pipeline_run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_pipeline_run(
        self, *, workspace_id: str, dataplane_url: str, pipeline_run_id: str
    ) -> DetailedPipelineRunResponse:
        return await self._dataplane_call(
            lambda dp: get_pipeline_run.asyncio_detailed(
                UUID(workspace_id),
                UUID(pipeline_run_id),
                client=_as_telemetry(dp),
            ),
            _PIPELINE_RUN,
            pipeline_run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_job_run_result(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultResponse:
        return await self._dataplane_call(
            lambda dp: get_job_run_result.asyncio_detailed(
                UUID(workspace_id),
                UUID(run_id),
                client=_as_telemetry(dp),
            ),
            _JOB_RESULT,
            run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_job_run_result_trace(
        self, *, workspace_id: str, dataplane_url: str, run_id: str
    ) -> JobResultTraceResponse:
        return await self._dataplane_call(
            lambda dp: get_job_run_result_trace.asyncio_detailed(
                UUID(workspace_id),
                UUID(run_id),
                client=_as_telemetry(dp),
            ),
            _JOB_RESULT_TRACE,
            run_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def list_pipeline_runs(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        start: datetime,
        end: datetime,
        job_run_id: str | None,
        pipeline_name: str | None,
        status: str | None,
        dataset_name: str | None,
        destination_name: str | None,
        is_empty_run: bool | None,
        limit: int,
        offset: int,
    ) -> ListPagePipelineRunResponse:
        return await self._dataplane_call(
            lambda dp: list_pipeline_runs.asyncio_detailed(
                UUID(workspace_id),
                client=_as_telemetry(dp),
                start=start,
                end=end,
                timezone="UTC",
                limit=limit,
                offset=offset,
                job_run_id=[UUID(job_run_id)] if job_run_id else TELEMETRY_UNSET,
                pipeline_name=[pipeline_name] if pipeline_name else TELEMETRY_UNSET,
                status=([GenPipelineRunStatus(status)] if status else TELEMETRY_UNSET),
                dataset_name=[dataset_name] if dataset_name else TELEMETRY_UNSET,
                destination_name=(
                    [destination_name] if destination_name else TELEMETRY_UNSET
                ),
                is_empty_run=is_empty_run
                if is_empty_run is not None
                else TELEMETRY_UNSET,
            ),
            _PIPELINE_RUN_LIST,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_workspace_watermark(
        self, *, workspace_id: str, dataplane_url: str
    ) -> TelemetryWatermarkResponse:
        return await self._dataplane_call(
            lambda dp: get_workspace_watermark.asyncio_detailed(
                UUID(workspace_id), client=_as_telemetry(dp)
            ),
            _TELEMETRY_WATERMARK,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_configuration_files(
        self, *, workspace_id: str, dataplane_url: str, configuration_id: str
    ) -> ManifestFilesResponse:
        return await self._dataplane_call(
            lambda dp: get_configuration_files.asyncio_detailed(
                UUID(workspace_id), UUID(configuration_id), client=dp
            ),
            _CONFIGURATION_FILES,
            configuration_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_deployment_files(
        self, *, workspace_id: str, dataplane_url: str, deployment_id: str
    ) -> ManifestFilesResponse:
        return await self._dataplane_call(
            lambda dp: get_deployment_files.asyncio_detailed(
                UUID(workspace_id), UUID(deployment_id), client=dp
            ),
            _DEPLOYMENT_FILES,
            deployment_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def change_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | None,
        plain: Mapping[str, str],
        secret: Mapping[str, str],
        deletes: Sequence[str],
    ) -> UpdatedVariablesResponse:
        body = _variables_change(profile, plain, secret, deletes)
        return await self._dataplane_call(
            lambda dp: update_workspace_variables.asyncio_detailed(
                UUID(workspace_id), client=dp, body=body
            ),
            _VARIABLE_CHANGE,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def list_variables(
        self,
        *,
        workspace_id: str,
        dataplane_url: str,
        profile: str | Keep,
        workspace: bool,
    ) -> WorkspaceVariablesResponse:
        # Mutually exclusive on the wire. `domain` keeps them so.
        return await self._dataplane_call(
            lambda dp: list_workspace_variables.asyncio_detailed(
                UUID(workspace_id),
                client=dp,
                scope_profile=_wire(profile, DATAPLANE_UNSET),
                is_workspace_scope=True if workspace else DATAPLANE_UNSET,
            ),
            _VARIABLES,
            workspace_id,
            workspace_id=workspace_id,
            dataplane_url=dataplane_url,
        )

    async def get_organization(self, *, organization_id: str) -> OrganizationResponse:
        return await _acall(
            lambda: get_organization.asyncio_detailed(
                UUID(organization_id), client=self._api
            ),
            _ORGANIZATION,
            organization_id,
        )

    async def get_me(self) -> MeResponse:
        return await _acall(
            lambda: get_me.asyncio_detailed(client=self._api),
            _CURRENT_USER,
            None,
        )

    async def get_organization_me(
        self, *, organization_id: str
    ) -> OrganizationMeResponse:
        return await _acall(
            lambda: get_organization_me.asyncio_detailed(
                UUID(organization_id), client=self._api
            ),
            _ORGANIZATION_ME,
            organization_id,
        )

    async def get_workspace_me(self, *, workspace_id: str) -> WorkspaceMeResponse:
        return await _acall(
            lambda: get_workspace_me.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE_ME,
            workspace_id,
        )

    async def list_organizations(
        self, *, limit: int, offset: int
    ) -> ListPageOrganizationResponse:
        return await _acall(
            lambda: list_organizations.asyncio_detailed(
                client=self._api, limit=limit, offset=offset
            ),
            _ORGANIZATION_LIST,
            None,
        )

    async def set_region_organization(
        self, *, organization_id: str, dataplane_id: str
    ) -> OrganizationResponse:
        body = SetRegionOrganizationRequest(dataplane_id=dataplane_id)
        return await _acall(
            lambda: set_region_organization.asyncio_detailed(
                UUID(organization_id), client=self._api, body=body
            ),
            _ORGANIZATION,
            organization_id,
        )

    async def create_workspace(
        self, *, organization_id: str, name: str, description: str | None
    ) -> WorkspaceResponse:
        body = CreateWorkspaceRequest(name=name, description=description)
        return await _acall(
            lambda: create_workspace.asyncio_detailed(
                UUID(organization_id), client=self._api, body=body
            ),
            _WORKSPACE,
            name,
        )

    async def publish_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return await _acall(
            lambda: publish_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    async def unpublish_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return await _acall(
            lambda: unpublish_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    async def trigger_jobs(
        self,
        *,
        workspace_id: str,
        job_refs: Sequence[str] | None,
        selectors: Sequence[str] | None,
        profile: str | None | Keep,
        refresh: bool,
        dry_run: bool,
    ) -> TriggerJobsResponse:
        job_ids = (
            None
            if job_refs is None
            else _required_job_ids(
                job_refs, await self._job_ids_by_ref(workspace_id, job_refs)
            )
        )
        body = TriggerJobsRequest(
            job_ids=job_ids if job_ids is not None else API_UNSET,
            selectors=list(selectors) if selectors is not None else API_UNSET,
            profile=_wire(profile, API_UNSET),
            refresh=refresh,
            dry_run=dry_run,
        )
        return await _acall(
            lambda: trigger_jobs.asyncio_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _TRIGGERED_JOBS,
            workspace_id,
        )

    async def create_run(
        self,
        *,
        workspace_id: str,
        job_id: str,
        trigger: str,
        profile: str | None | Keep,
        refresh: bool,
        skip_freshness: bool,
    ) -> DetailedJobRunResponse:
        body = CreateJobRunRequest(
            job_id=UUID(job_id),
            trigger=trigger,
            profile=_wire(profile, API_UNSET),
            refresh=refresh,
            skip_freshness=skip_freshness,
        )
        return await _acall(
            lambda: create_job_run.asyncio_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _STARTED_RUN,
            job_id,
        )

    async def create_external_job_run(
        self,
        *,
        workspace_id: str,
        job_ref: str,
        external_id: str,
        scheduled_at: datetime | None,
        trigger: str,
        dlt_version: str,
        refresh: bool,
        previous_job_run_id: str | None,
        external_details: Mapping[str, Any] | None,
        runner_bootstrap_version: int | None,
    ) -> ExternalJobRunResponse:
        body = CreateExternalJobRunRequest(
            job_ref=job_ref,
            external_id=external_id,
            scheduled_at=scheduled_at,
            trigger=trigger,
            dlt_version=dlt_version,
            refresh=refresh,
            previous_job_run_id=(
                UUID(previous_job_run_id) if previous_job_run_id else None
            ),
            external_details=_external_details(external_details),
            runner_bootstrap_version=runner_bootstrap_version,
        )
        return await _acall(
            lambda: create_external_job_run.asyncio_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _STARTED_EXTERNAL_RUN,
            job_ref,
        )

    async def get_external_job_run(
        self, *, workspace_id: str, run_id: str
    ) -> ExternalJobRunResponse:
        return await _acall(
            lambda: get_external_job_run.asyncio_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api
            ),
            _EXTERNAL_RUN,
            run_id,
        )

    async def finish_external_job_run(
        self,
        *,
        workspace_id: str,
        run_id: str,
        status: str,
        started_at: datetime | None,
        finished_at: datetime,
        external_details: Mapping[str, Any] | None,
        exit_code: int | None,
        exit_reason: str | None,
    ) -> ExternalJobRunResponse:
        body = FinishExternalJobRunRequest(
            status=FinishExternalJobRunRequestStatus(status),
            started_at=started_at,
            finished_at=finished_at,
            external_details=_external_details(external_details),
            exit_code=exit_code,
            exit_reason=None
            if exit_reason is None
            else ExternalRunExitReason(exit_reason),
        )
        return await _acall(
            lambda: finish_external_job_run.asyncio_detailed(
                UUID(workspace_id), UUID(run_id), client=self._api, body=body
            ),
            _EXTERNAL_RUN,
            run_id,
        )

    async def get_workspace(self, *, workspace_id: str) -> WorkspaceResponse:
        return await _acall(
            lambda: get_workspace.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE,
            workspace_id,
        )

    async def list_workspaces(
        self, *, organization_id: str, limit: int, offset: int
    ) -> ListPageOrganizationWorkspaceResponse:
        return await _acall(
            lambda: list_workspaces.asyncio_detailed(
                UUID(organization_id), client=self._api, limit=limit, offset=offset
            ),
            _WORKSPACE_LIST,
            organization_id,
        )

    async def list_workspace_members(
        self, *, workspace_id: str, limit: int, offset: int
    ) -> ListPageWorkspaceMemberResponse:
        return await _acall(
            lambda: list_workspace_members.asyncio_detailed(
                UUID(workspace_id), client=self._api, limit=limit, offset=offset
            ),
            _WORKSPACE_MEMBER_LIST,
            workspace_id,
        )

    async def update_workspace(
        self, *, workspace_id: str, name: str | Keep, description: str | None | Keep
    ) -> WorkspaceResponse:
        body = UpdateWorkspaceRequest(
            name=_wire(name, API_UNSET),
            description=_wire(description, API_UNSET),
        )
        return await _acall(
            lambda: update_workspace.asyncio_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _WORKSPACE,
            workspace_id,
        )

    async def archive_workspace(self, *, workspace_id: str) -> WorkspaceResponse:
        return await _acall(
            lambda: archive_workspace.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE,
            workspace_id,
        )

    async def unarchive_workspace(self, *, workspace_id: str) -> WorkspaceResponse:
        return await _acall(
            lambda: unarchive_workspace.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _WORKSPACE,
            workspace_id,
        )

    async def upload_deployment(
        self,
        *,
        workspace_id: str,
        code: bytes | BinaryIO,
        requirements: bytes | BinaryIO,
    ) -> DataplaneDeploymentResponse:
        """Upload a deployment, like ``HttpTransport.upload_deployment``.

        Args:
            workspace_id: Workspace to deploy into.
            code: The package archive.
            requirements: The requirements that go with the code.

        Returns:
            The stored deployment, as the data plane wrote it back.
        """
        initiated = await _acall(
            lambda: issue_upload_deployment.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _DEPLOYMENT_UPLOAD,
            workspace_id,
        )
        client, deployment_id = _upload_target(
            initiated,
            workspace_id,
            initiated.deployment_id,
            "deployments",
            EntityKind.DEPLOYMENT,
            self._verify_ssl,
            self._headers,
            asynchronous=True,
        )
        body = UploadDeploymentRequest(
            file=_as_file(code, "workspace.tar.gz", _TAR_MIME),
            requirements_file=_as_file(requirements, "requirements.json", _JSON_MIME),
        )
        try:
            return await _acall(
                lambda: upload_deployment.asyncio_detailed(
                    UUID(workspace_id), deployment_id, client=client, body=body
                ),
                _DP_DEPLOYMENT,
                str(deployment_id),
            )
        finally:
            await _ashut(client)

    async def upload_configuration(
        self, *, workspace_id: str, data: bytes | BinaryIO
    ) -> DataplaneConfigurationResponse:
        """Upload a configuration, like ``HttpTransport.upload_configuration``.

        Args:
            workspace_id: Workspace to store the configuration in.
            data: The configuration archive.

        Returns:
            The stored configuration, as the data plane wrote it back.
        """
        initiated = await _acall(
            lambda: issue_upload_configuration.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _CONFIGURATION_UPLOAD,
            workspace_id,
        )
        client, configuration_id = _upload_target(
            initiated,
            workspace_id,
            initiated.configuration_id,
            "configurations",
            EntityKind.CONFIGURATION,
            self._verify_ssl,
            self._headers,
            asynchronous=True,
        )
        body = UploadConfigurationBody(
            file=_as_file(data, "configurations.tar.gz", _TAR_MIME)
        )
        try:
            return await _acall(
                lambda: upload_configuration.asyncio_detailed(
                    UUID(workspace_id), configuration_id, client=client, body=body
                ),
                _DP_CONFIGURATION,
                str(configuration_id),
            )
        finally:
            await _ashut(client)

    async def deploy_manifest(
        self,
        *,
        workspace_id: str,
        jobs: Sequence[Mapping[str, Any]],
        manifest_hash: str,
        engine_version: int,
        deployment_module: str | None,
        description: str | None | Keep,
        dry_run: bool,
    ) -> DeployWorkspaceResponse:
        body = _manifest_body(
            jobs, manifest_hash, engine_version, deployment_module, description, dry_run
        )
        return await _acall(
            lambda: deploy_workspace.asyncio_detailed(
                UUID(workspace_id), client=self._api, body=body
            ),
            _DEPLOY_REPORT,
            workspace_id,
        )

    async def get_configuration(
        self, *, workspace_id: str, configuration_id: str
    ) -> ConfigurationResponse:
        return await _acall(
            lambda: get_configuration.asyncio_detailed(
                UUID(workspace_id), UUID(configuration_id), client=self._api
            ),
            _CONFIGURATION,
            configuration_id,
        )

    async def get_configuration_latest(
        self, *, workspace_id: str
    ) -> ConfigurationResponse:
        return await _acall(
            lambda: get_configuration_latest.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _CONFIGURATION,
            "latest",
        )

    async def list_configurations(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageConfigurationResponse:
        return await _acall(
            lambda: list_configurations.asyncio_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                version=API_UNSET if version is None else version,
            ),
            _CONFIGURATION_LIST,
            workspace_id,
        )

    async def get_deployment(
        self, *, workspace_id: str, deployment_id: str
    ) -> DeploymentResponse:
        return await _acall(
            lambda: get_deployment.asyncio_detailed(
                UUID(workspace_id), UUID(deployment_id), client=self._api
            ),
            _DEPLOYMENT,
            deployment_id,
        )

    async def get_deployment_latest(self, *, workspace_id: str) -> DeploymentResponse:
        return await _acall(
            lambda: get_deployment_latest.asyncio_detailed(
                UUID(workspace_id), client=self._api
            ),
            _DEPLOYMENT,
            "latest",
        )

    async def list_deployments(
        self, *, workspace_id: str, limit: int, offset: int, version: int | None
    ) -> ListPageDeploymentResponse:
        return await _acall(
            lambda: list_deployments.asyncio_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                version=API_UNSET if version is None else version,
            ),
            _DEPLOYMENT_LIST,
            workspace_id,
        )

    async def get_job(self, *, workspace_id: str, job_id: str) -> DetailedJobResponse:
        return await _acall(
            lambda: get_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB_DETAIL,
            job_id,
        )

    async def list_jobs(
        self,
        *,
        workspace_id: str,
        limit: int,
        offset: int,
        archived: bool | Keep,
        ref: str | None,
    ) -> ListPageDetailedJobResponse:
        return await _acall(
            lambda: list_jobs.asyncio_detailed(
                UUID(workspace_id),
                client=self._api,
                limit=limit,
                offset=offset,
                is_archived=_wire(archived, API_UNSET),
                ref=API_UNSET if ref is None else ref,
            ),
            _JOB_LIST,
            workspace_id,
        )

    async def pause_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return await _acall(
            lambda: pause_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    async def resume_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return await _acall(
            lambda: resume_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    async def archive_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return await _acall(
            lambda: archive_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )

    async def unarchive_job(self, *, workspace_id: str, job_id: str) -> JobResponse:
        return await _acall(
            lambda: unarchive_job.asyncio_detailed(
                UUID(workspace_id), UUID(job_id), client=self._api
            ),
            _JOB,
            job_id,
        )


#: Either transport flavor.
AnyTransport = Transport | AsyncTransport


@dataclass
class _StreamReply:
    """A streamed response, shaped so :func:`_unwrap` can classify its status."""

    status_code: HTTPStatus
    content: bytes
    headers: Mapping[str, str]
    parsed: Any = None


def _log_line(raw: str, run_id: str) -> LogLine:
    """Parse one serialized log line.

    Args:
        raw: The JSON object, from an NDJSON line or an SSE ``data:`` field.
        run_id: The job run whose log is read, for the error message.

    Returns:
        The generated model.

    Raises:
        InvalidResponse: The line was not a readable log line.
    """
    try:
        return LogLine.from_dict(json.loads(raw))
    except (ValueError, KeyError, TypeError) as e:
        raise InvalidResponse(
            f"the runtime sent an unreadable log line for job run {run_id!r}: {e}"
        ) from e


class _Sse:
    """Reassembles an SSE stream, which sends one ``data:`` line per event."""

    def __init__(self) -> None:
        self._event = "message"

    def feed(self, line: str, run_id: str) -> LogLine | None:
        """Take one line of the stream.

        Args:
            line: The raw line, without its newline.
            run_id: The job run that the stream follows, for the error message.

        Returns:
            The log line that the event carried, or ``None`` for a comment, a
            keep-alive, or an event kind that this SDK version does not know.

        Raises:
            ApiError: The runtime sent an ``error`` event. The runtime reports
                these in band, inside a successful response.
        """
        if line.startswith("event:"):
            self._event = line[len("event:") :].strip()
            return None
        if not line.startswith("data:"):
            return None
        payload = line[len("data:") :].strip()
        # The caller drops blank lines before this point, so the event name clears
        # on its data line and not at the dispatch boundary.
        event, self._event = self._event, "message"
        if event == "error":
            raise ApiError(_sse_error(payload, run_id), status=200)
        return _log_line(payload, run_id) if event == "log" else None


def _sse_error(payload: str, run_id: str) -> str:
    """Read the message from an SSE error event, however malformed.

    Args:
        payload: The ``data:`` field of the event.
        run_id: The job run that the stream follows, for the fallback message.

    Returns:
        What the runtime said, or a generic message when it said nothing usable.
    """
    try:
        body = json.loads(payload)
    except ValueError:
        body = None
    reported = body.get("error") if isinstance(body, dict) else None
    if isinstance(reported, str) and reported:
        return reported
    return f"the log stream for job run {run_id!r} failed"


def _stream_timeout(
    sse: bool, follow: bool
) -> httpx.Timeout | httpx._client.UseClientDefault:
    if not sse:
        return httpx.USE_CLIENT_DEFAULT
    return _STREAM_TIMEOUT if follow else _REPLAY_TIMEOUT


def _log_row(reader: _Sse, line: str, run_id: str, sse: bool) -> LogLine | None:
    """Parse one line of a log body, or return ``None`` when it carries no log.

    Both transports read the body the same way. Only the way that they get the
    lines differs, so the parsing is here.

    Args:
        reader: Carries SSE state across lines. Unused for NDJSON.
        line: One line of the body, possibly blank.
        run_id: The job run whose log is read.
        sse: Whether the body is SSE rather than NDJSON.

    Returns:
        The parsed line, or ``None`` for a blank line or a non-log event.
    """
    if not line:
        return None
    return reader.feed(line, run_id) if sse else _log_line(line, run_id)


def _log_rows(lines: Iterable[str], run_id: str, sse: bool) -> Iterator[LogLine]:
    """Turn a decoded response body into log lines.

    Args:
        lines: The lines of the body, blank ones included.
        run_id: The job run whose log is read.
        sse: Whether the body is SSE rather than NDJSON.

    Yields:
        One generated model per line the body carried.
    """
    reader = _Sse()
    for line in lines:
        row = _log_row(reader, line, run_id, sse)
        if row is not None:
            yield row


# Read from the attribute, not the getter, which builds a client only to close it.
def _shut(client: Client | AuthenticatedClient | DataplaneApiClient) -> None:
    held = client._client
    if held is not None:
        held.close()


async def _ashut(client: Client | AuthenticatedClient | DataplaneApiClient) -> None:
    held = client._async_client
    if held is not None:
        await held.aclose()


def _as_file(content: bytes | BinaryIO, name: str, mime: str) -> File:
    """Wrap what the caller gave as a multipart part.

    Args:
        content: The bytes, or a binary file object to stream from.
        name: Part filename. The server reads the archive, not this.
        mime: Part content type.

    Returns:
        The generated file wrapper.
    """
    return File(
        payload=BytesIO(content) if isinstance(content, bytes) else content,
        file_name=name,
        mime_type=mime,
    )


def _with_user_agent(headers: Mapping[str, str] | None) -> dict[str, str]:
    merged = dict(headers or {})
    if not any(k.lower() == "user-agent" for k in merged):
        merged["User-Agent"] = USER_AGENT
    return merged


def _required_job_ids(refs: Sequence[str], found: Mapping[str, UUID]) -> list[UUID]:
    """Return the job IDs of ``refs``, and raise for a ref that the workspace lacks."""
    for ref in refs:
        if ref not in found:
            raise NotFound(EntityKind.JOB, ref)
    return [found[ref] for ref in refs]


def _upload_target(
    initiated: IssueUploadDeploymentResponse | IssueUploadConfigurationResponse,
    workspace_id: str,
    entity_id: object,
    collection: str,
    kind: EntityKind,
    verify_ssl: bool = True,
    headers: Mapping[str, str] | None = None,
    *,
    asynchronous: bool = False,
) -> tuple[DataplaneApiClient, UUID]:
    """Build the client for the upload that the runtime just authorized.

    The token is scoped to this one upload, so the client is built per call and
    never cached beside the workspace's own.

    Args:
        initiated: What the issue-upload call answered.
        workspace_id: The workspace the upload lands in.
        entity_id: The ID that it minted, which the generated route takes.
        collection: The route's collection segment.
        kind: What the call uploads.
        verify_ssl: The transport's TLS setting, which this client shares.
        headers: The transport's headers, which this client shares.
        asynchronous: Whether the client serves the async transport.

    Returns:
        A client for that data plane, and the ID to address.

    Raises:
        InvalidResponse: The runtime authorized no ID, or pointed at a URL that
            this SDK version does not post to.
    """
    if not isinstance(entity_id, UUID):
        raise InvalidResponse(f"the runtime authorized an upload with no {kind} id")
    parsed = urlparse(initiated.upload_url)
    expected = f"/api/v1/workspaces/{workspace_id}/{collection}/{entity_id}/-upload"
    if parsed.path != expected:
        raise InvalidResponse(
            f"the runtime wants the {kind} posted to {parsed.path!r}, not to the "
            f"{expected!r} that this SDK version builds"
        )
    # A plane can be plain http, because DATAPLANE_API_URL_SCHEME is config.
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise InvalidResponse(
            f"the runtime pointed the {kind} upload at {initiated.upload_url!r}, "
            "which is not an http(s) URL"
        )
    client = DataplaneApiClient(
        base_url=f"{parsed.scheme}://{parsed.netloc}",
        token=initiated.upload_token,
        timeout=_UPLOAD_TIMEOUT,
        verify_ssl=verify_ssl,
        headers=dict(headers or {}),
        httpx_args={"event_hooks": _event_hooks(asynchronous)},
    )
    return client, entity_id


def _manifest_body(
    jobs: Sequence[Mapping[str, Any]],
    manifest_hash: str,
    engine_version: int,
    deployment_module: str | None,
    description: str | None | Keep,
    dry_run: bool,
) -> DeployWorkspaceRequest:
    """Build a deploy request, leaving the job definitions opaque.

    Args:
        jobs: Job definitions, as the deployment manifest carries them.
        manifest_hash: Content hash of the deployment manifest that they come
            from.
        engine_version: Engine version of the deployment manifest that the
            definitions come from.
        deployment_module: Deployment module, or ``None`` for an ad-hoc deploy.
        description: Workspace description. :data:`KEEP` leaves it as it is.
        dry_run: Whether to only report the plan, without saving it.

    Returns:
        The generated request body.

    Raises:
        BadRequest: A job that the deployment manifest schema cannot carry at
            all. The runtime takes each definition free-form and validates it
            against the dlt version that it runs, so only a non-mapping fails here.
    """
    try:
        definitions = [DeployWorkspaceRequestJobsItem.from_dict(job) for job in jobs]
    except (KeyError, TypeError, ValueError) as e:
        raise BadRequest(f"the runtime does not accept a job definition: {e}") from e
    return DeployWorkspaceRequest(
        job_definition_engine_version=engine_version,
        job_definition_hash=manifest_hash,
        jobs=definitions,
        deployment_module=deployment_module,
        description=_wire(description, API_UNSET),
        dry_run=dry_run,
    )


def _subject(kind: EntityKind, ref: str | None) -> str:
    return f"{kind} {ref!r}" if ref is not None else f"{kind}s"


def _variables_change(
    profile: str | None,
    plain: Mapping[str, str],
    secret: Mapping[str, str],
    deletes: Sequence[str],
) -> UpdateWorkspaceVariablesRequest:
    """Build a change body, omitting the halves the caller left empty.

    Args:
        profile: The scope to write to. ``None`` is the workspace-level one.
        plain: Names and values to store as plain text.
        secret: Names and values to store as secrets.
        deletes: Names to remove.

    Returns:
        The generated request body.
    """
    upserts: list[PlainVariableUpsert | SecretVariableUpsert] = [
        PlainVariableUpsert(name=name, type_="plain", value=value)
        for name, value in plain.items()
    ]
    upserts += [
        SecretVariableUpsert(name=name, type_="secret", value=value)
        for name, value in secret.items()
    ]
    return UpdateWorkspaceVariablesRequest(
        profile=profile,
        upserts=upserts or DATAPLANE_UNSET,
        deletes=list(deletes) or DATAPLANE_UNSET,
    )


def _external_details(details: Mapping[str, Any] | None) -> ExternalRunDetails | None:
    return ExternalRunDetails.from_dict(details) if details is not None else None


def _wire(value: V | Keep, unset: U) -> V | U:
    """Map an argument onto the three states that a service reads from a body.

    The sentinel is a parameter because each generated package has its own, and
    checks ``isinstance`` against that one.

    Args:
        value: What the caller passed, or :data:`KEEP` if they passed nothing.
        unset: The receiving package's own ``UNSET``.

    Returns:
        ``unset`` for :data:`KEEP`, and the value otherwise. So ``None`` stays
        ``None`` and reaches the runtime as a null.
    """
    return unset if value is KEEP else value


def _latest(page: ListPageDetailedJobRunResponse) -> DetailedJobRunResponse:
    """Return the newest job run on a page listed newest first.

    Raises:
        NotFound: The workspace, or the job, has no job run yet.
    """
    if not page.items:
        raise NotFound(EntityKind.JOB_RUN, "latest")
    return page.items[0]


def _call(fetch: Callable[[], _Reply[T | E]], op: _Op[T], ref: str | None) -> T:
    """Run one generated sync operation and return its success model.

    Args:
        fetch: Performs the generated call.
        op: The operation's success model and entity kind.
        ref: The ID or name that the call addresses.

    Returns:
        The parsed success model.
    """
    with _transport_errors(op.kind, ref):
        resp = fetch()
    return _unwrap(resp, op, ref)


async def _acall(
    fetch: Callable[[], Awaitable[_Reply[T | E]]], op: _Op[T], ref: str | None
) -> T:
    """Await one generated async operation and return its success model.

    Args:
        fetch: Starts the generated call.
        op: The operation's success model and entity kind.
        ref: The ID or name that the call addresses.

    Returns:
        The parsed success model.
    """
    with _transport_errors(op.kind, ref):
        resp = await fetch()
    return _unwrap(resp, op, ref)


class _UnreadableServerError(Exception):
    """A 5xx whose body is not JSON, such as a proxy's error page."""

    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


def _check_readable(response: httpx.Response) -> None:
    try:
        json.loads(response.content)
    except ValueError:
        raise _UnreadableServerError(response.status_code) from None


def _refuse_unreadable_5xx(response: httpx.Response) -> None:
    if response.status_code >= 500:
        response.read()
        _check_readable(response)


async def _arefuse_unreadable_5xx(response: httpx.Response) -> None:
    if response.status_code >= 500:
        await response.aread()
        _check_readable(response)


def _event_hooks(asynchronous: bool) -> dict[str, list[Callable[..., Any]]]:
    """Hooks that turn an unreadable 5xx into ``ServerError``, not ``InvalidResponse``.

    A generated call parses every declared status as JSON, so without them a bodyless
    502 from a proxy would surface as a parse failure.
    """
    hook = _arefuse_unreadable_5xx if asynchronous else _refuse_unreadable_5xx
    return {"response": [hook]}


@contextmanager
def _transport_errors(kind: EntityKind, ref: str | None) -> Iterator[None]:
    """Map a failure that produced no usable response onto the public tree.

    Args:
        kind: What the call addresses.
        ref: The ID or name that the call addresses.

    Yields:
        Nothing. The generated call runs inside.

    Raises:
        TransportTimeout: The request timed out.
        ConnectionFailed: The SDK did not reach the runtime.
        TransportError: Any other httpx failure, a malformed base URL included.
        InvalidResponse: The body was not JSON.
        BadRequest: An argument that the generated call cannot build a request
            from, such as an ID that is not a UUID.
    """
    try:
        yield
    except DlthubError:
        raise
    except _UnreadableServerError as e:
        raise ServerError(
            f"the platform failed to handle the request for {_subject(kind, ref)}",
            status=e.status,
        ) from e
    except httpx.TimeoutException as e:
        raise TransportTimeout(f"request for {_subject(kind, ref)} timed out") from e
    except httpx.TransportError as e:
        raise ConnectionFailed(
            f"the SDK did not reach the runtime for {_subject(kind, ref)}: {e}"
        ) from e
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        raise TransportError(f"request for {_subject(kind, ref)} failed: {e}") from e
    except json.JSONDecodeError as e:
        raise InvalidResponse(
            f"the runtime's response for {_subject(kind, ref)} was not JSON"
        ) from e
    except ValueError as e:
        # Must stay below JSONDecodeError, which is a ValueError too. An unusable
        # argument fails before the generated call touches the network.
        raise BadRequest(f"invalid argument for {_subject(kind, ref)}: {e}") from e


def _field_errors(resp: _Reply[Any]) -> tuple[FieldError, ...]:
    """Read the per-field reasons that the runtime put in ``extra``.

    A rejected request names only the request itself in ``detail``. ``extra``
    holds which field was at fault and why. The SDK reads the raw body, because
    the spec types ``extra`` as an object, and the generated model mangles the
    list that a validation failure sends.

    Args:
        resp: The generated response, parsed or not.

    Returns:
        One entry per reason that the runtime named, empty when it named none.
    """
    try:
        body = json.loads(resp.content)
    except (ValueError, UnicodeDecodeError):
        return ()
    extra = body.get("extra") if isinstance(body, dict) else None
    # A job run that the runtime did not start lists why under ``extra.reasons``.
    if isinstance(extra, dict) and isinstance(extra.get("reasons"), list):
        extra = extra["reasons"]
    reasons: list[FieldError] = []
    for item in extra if isinstance(extra, list) else [extra]:
        if isinstance(item, str):
            reasons.append(FieldError(None, item))
            continue
        if not isinstance(item, dict):
            continue
        message = item.get("message") or item.get("detail")
        if isinstance(message, str):
            key = item.get("key")
            reasons.append(FieldError(key if isinstance(key, str) else None, message))
    return tuple(reasons)


def _trigger_status(resp: _Reply[Any]) -> TriggerStatus | None:
    """Read what became of a request to run a job, from ``extra.status``.

    A job run that the runtime did not start carries the status of the request
    next to its reasons, so this reads the raw body as :func:`_field_errors` does.

    Args:
        resp: The generated response, parsed or not.

    Returns:
        The status, or ``None`` when the response is not a declined job run.
    """
    try:
        body = json.loads(resp.content)
    except (ValueError, UnicodeDecodeError):
        return None
    extra = body.get("extra") if isinstance(body, dict) else None
    if not isinstance(extra, dict) or not isinstance(extra.get("reasons"), list):
        return None
    status = extra.get("status")
    return TriggerStatus(status) if isinstance(status, str) else None


def _unwrap(resp: _Reply[T | E], op: _Op[T], ref: str | None) -> T:
    """Return the success model from a generated response, or raise.

    Args:
        resp: The generated ``Response``, carrying both the status and the parsed
            union of success and error models.
        op: The operation's success model and entity kind.
        ref: The ID or name that the call addressed.

    Returns:
        The parsed success model.

    Raises:
        NotFound: The server returned 404.
        NotAuthenticated: The server returned 401.
        DataplaneTokenRejected: The data plane returned 401, for a data-plane op.
        NotAuthorized: The server returned 403.
        Conflict: The server returned 409.
        BadRequest: The server returned 400.
        ServerError: The server returned 5xx.
        InvalidResponse: A success status whose body did not parse.
        ApiError: Any other status.
    """
    status = int(resp.status_code)
    update = ClientUpdate.from_headers(resp.headers)
    parsed = resp.parsed
    if isinstance(parsed, op.model):
        return parsed

    # Every generated error model carries the same code/detail shape, so the
    # status alone picks the class.
    kind = op.kind
    code = _text(parsed, "code")
    detail = _text(parsed, "detail") or _raw_detail(resp)
    fields = _field_errors(resp)

    if status == 404:
        raise NotFound(
            kind,
            ref,
            code=code,
            status=status,
            fields=fields,
            client_update=update,
        )
    if status == 401:
        rejected = DataplaneTokenRejected if op.dataplane else NotAuthenticated
        raise rejected(
            detail or "not authenticated",
            code=code,
            status=status,
            fields=fields,
            client_update=update,
        )
    if status == 403:
        raise NotAuthorized(
            detail or f"not authorized for {_subject(kind, ref)}",
            code=code,
            status=status,
            fields=fields,
            client_update=update,
            trigger_status=_trigger_status(resp),
        )
    if status == 409:
        raise Conflict(
            detail or f"{_subject(kind, ref)} is not in a state that allows this",
            code=code,
            status=status,
            fields=fields,
            client_update=update,
            trigger_status=_trigger_status(resp),
        )
    if status == 400:
        raise BadRequest(
            detail or f"the request for {_subject(kind, ref)} was rejected",
            code=code,
            status=status,
            fields=fields,
            client_update=update,
        )
    if status >= 500:
        raise ServerError(
            detail
            or f"the server failed to handle the request for {_subject(kind, ref)}",
            code=code,
            status=status,
            fields=fields,
            client_update=update,
        )
    if status < 300:
        raise InvalidResponse(
            f"unusable response for {_subject(kind, ref)}",
            code=code,
            status=status,
            fields=fields,
            client_update=update,
        )
    raise ApiError(
        detail or f"unexpected response for {_subject(kind, ref)}",
        code=code,
        status=status,
        fields=fields,
        client_update=update,
    )


def _text(parsed: Any, name: str) -> str | None:
    value = getattr(parsed, name, None)
    return value if isinstance(value, str) else None


def _raw_detail(resp: _Reply[Any]) -> str | None:
    """Read ``detail`` from the raw body, for a status that the operation lacks."""
    try:
        body = json.loads(resp.content)
    except (ValueError, UnicodeDecodeError):
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    return detail if isinstance(detail, str) and detail else None


if TYPE_CHECKING:

    def _protocols_match_the_concrete_transports(
        sync: HttpTransport, asynchronous: AsyncHttpTransport
    ) -> None:
        """Bind each concrete transport to its protocol, so drift fails mypy.

        Args:
            sync: The blocking transport.
            asynchronous: The awaiting transport.
        """
        _sync: Transport = sync
        _async: AsyncTransport = asynchronous
        del _sync, _async


__all__ = [
    "DEFAULT_BASE_URL",
    "AnyTransport",
    "AsyncHttpTransport",
    "AsyncTransport",
    "HttpTransport",
    "Transport",
]
