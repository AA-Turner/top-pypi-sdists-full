"""Models for CLI command data flow (model/loader/view pattern).

TypedDicts here are returned by loaders (helpers) and consumed by views.
They carry no display logic — views decide how to render them.
"""

# Python internals
from datetime import datetime
from typing import Any, Literal, Optional

# Current package
from dlthub_dlt_shim import NotRequired, TypedDict
from dlthub_dlt_shim.deployment import TRunBannerInfo as _OSSRunBannerInfo


class FileDelta(TypedDict):
    """Per-file diff between two FilesManifestResponses."""

    # added/updated/deleted are sorted lists of relative_path strings
    added: list[str]
    updated: list[str]
    deleted: list[str]
    unchanged_count: int


# MINIMAL → one line per sync stage
# FULL    → full tabulate row + no_changes notice
SyncLoggingLevel = Literal["silent", "minimal", "full"]


class SyncResult(TypedDict):
    """Result of a deployment or configuration sync operation."""

    # `would_create` is `created` on a dry run: the local package differs from the
    # latest upload.
    status: Literal["no_changes", "not_found", "created", "would_create"]
    data: NotRequired[dict[str, Any]]
    # the warnings of the requirements export, for a deployment sync that exported them
    warnings: NotRequired[list[str]]


class JobResultInfo(TypedDict):
    """The fields of dlt's `TJobResult`, which older dlt versions do not carry."""

    type: str
    engine_version: int
    result: NotRequired[Any]
    object: NotRequired[list[dict[str, str]]]
    job_ref: NotRequired[str]


class RuntimeInfo(TypedDict):
    """Workspace overview info for `dlthub workspace info`."""

    workspace_id: str
    workspace_name: Optional[str]
    organization_name: Optional[str]
    workspace_url: str
    local_dir: str
    job_count: int
    # Absent under a workspace API key, which has no human identity.
    email: NotRequired[str]
    latest_run_name: NotRequired[str]
    latest_run_status: NotRequired[str]
    latest_run_started: NotRequired[datetime]
    latest_run_ended: NotRequired[datetime]
    deployment_version: NotRequired[int]
    deployment_date: NotRequired[datetime]
    configuration_version: NotRequired[int]
    configuration_date: NotRequired[datetime]
    # Absent on dlt before 1.33.
    environment: NotRequired[str]
    # The profiles of the environment. Absent on dlt before 1.33.
    profiles: NotRequired[list["ProfileAccessInfo"]]


class ProfileAccessInfo(TypedDict):
    """A profile and its data access: `none`, `read` or `write`."""

    name: str
    data_access: str


class JobAccessInfo(TypedDict):
    """The profile that a job runs under and the data access of the job: `none`, `read`
    or `write`."""

    profile: str
    data_access: str
    # Absent on dlt before 1.33, and for a profile that no local environment declares.
    environment: NotRequired[str]


class WorkspaceInfo(TypedDict):
    """Server-side workspace as parsed from `/organizations/{id}/me`."""

    id: str
    name: str
    # the server returns `null` for a workspace without a description
    description: NotRequired[Optional[str]]
    role: NotRequired[str]
    predefined_profiles: NotRequired[dict[str, str]]
    organization_id: NotRequired[str]
    organization_name: NotRequired[str]


class OrganizationInfo(TypedDict):
    """Organization the user belongs to (from `/me`)."""

    id: str
    name: str
    role: str
    active: bool


class WorkspaceChoice(TypedDict):
    """A picker row for an existing workspace — `id` is the `[N]` shown."""

    id: int
    workspace: WorkspaceInfo


class OrganizationGroup(TypedDict):
    """One organization section of the workspace picker: a bold header and the owned
    workspaces. Workspaces numbered below `create_id` list before the create row.
    `create_id` is `None` when the caller cannot create workspaces in the
    organization."""

    organization_id: str
    organization_name: str
    create_id: Optional[int]
    workspaces: list[WorkspaceChoice]


class ConnectChoices(TypedDict):
    """What a connect offers: the workspaces to connect and the organizations to create
    one in."""

    workspaces: list[WorkspaceInfo]
    create_in: list[OrganizationInfo]


class CreateInOrgChoice(TypedDict):
    """Picker result when the user picks `[N] Create new workspace`."""

    organization_id: str
    organization_name: str


class CallerIdentity(TypedDict):
    """Who the credential acts as, from the organization membership."""

    email: str
    user_id: str
    organization_membership_id: str


class CallerInfo(TypedDict):
    """Identity and memberships of any principal (from the organization endpoints)."""

    workspaces: list[WorkspaceInfo]
    organizations: list[OrganizationInfo]
    identity: NotRequired[CallerIdentity]  # unknown for a caller with no memberships


class LoginResult(TypedDict):
    """Result of login logic, before display."""

    email: str
    web_ui_url: str
    is_new_login: bool


class DeviceFlowStartResult(TypedDict):
    """Phase 1 result: device flow started, awaiting user action."""

    verification_uri: str
    verification_uri_complete: str
    user_code: str
    device_code: str
    interval: int


class ConnectedWorkspaceInfo(TypedDict):
    """Result of a workspace connect — passed to the success view."""

    workspace_id: str
    workspace_name: NotRequired[str]
    organization_name: NotRequired[str]
    # true if the auto-connect created the workspace
    auto: NotRequired[bool]
    # true if this connect call also created the workspace just now
    created: NotRequired[bool]
    # the dlt environment the connection is stored for
    environment: NotRequired[str]


# Mirror of `dlt_runtime_common.schemas.TriggerStatus` — kept local so the CLI
# does not depend on the common package, only on its generated client.
TriggerStatus = Literal[
    "triggered",
    "skipped_fresh",
    "skipped_upstream_pending",
    "skipped_out_of_interval",
    "skipped_concurrency_limit",
    "skipped_already_covered",
    "skipped_trial_expired",
    "skipped_minutes_limit",
    "skipped_org_concurrency_limit",
    "skipped_workspace_archived",
]


class RuntimeRunBannerInfo(_OSSRunBannerInfo):
    """The dlt run banner, with the URL of the job run in the dltHub web app, its data
    access and its environment."""

    run_url: NotRequired[str]
    data_access: NotRequired[str]
    environment: NotRequired[str]


class TriggerSkipInfo(TypedDict):
    """Skipped TriggerJob — minimal data for `_print_trigger_skip`."""

    job_ref: str
    status: TriggerStatus
    trigger: str
    # `execute.concurrency` of the job in the deployment manifest. Known on the run and
    # serve path only, absent on the bulk `trigger` path.
    concurrency: NotRequired[int]
    # the URL of the active data app of an interactive job, for the concurrency hint
    web_url: NotRequired[str]
    # The reasons of the server for the skip, one per upstream job, for example the
    # failed freshness checks. Set for `skipped_fresh`.
    reasons: NotRequired[list[str]]
