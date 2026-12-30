"""Helper functions for runtime CLI commands.

Pure helpers (no service deps) and service-dependent loaders (no display).
"""

# Python internals
import json
from collections.abc import Callable, Collection, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from functools import wraps
from inspect import signature
from io import BytesIO
from pathlib import Path
from typing import Any, Literal, NoReturn, cast
from uuid import UUID

# Current package
from dlt_runtime import runtime as _runtime_module, urls

# Re-export view constants needed by loaders
from dlt_runtime._runtime_command_views import (  # noqa: F401
    CONFIGURATION_HEADERS,
    DEPLOYMENT_HEADERS,
    _extract_keys,
    _preprocess_run_output,
    format_job_selector,
)
from dlt_runtime.exceptions import (
    NoJobResult,
    NoRunsFound,
    RuntimeClientException,
    RuntimeNotAuthenticated,
    RuntimeOperationNotAuthorized,
    WorkspaceNotFound,
    handle_client_exceptions,
)
from dlt_runtime.runtime import AuthenticationMethod, CliSession, PrincipalKind
from dlt_runtime.strings import (
    CONNECTED_ORG_NOT_ACCESSIBLE,
    JOB_SELECTOR_NOT_FOUND,
    NO_JOBS_TO_DEPLOY,
    NOT_CONNECTED_TO_WORKSPACE,
    NOT_CONNECTED_TO_WORKSPACE_IN_ENVIRONMENT,
    ORG_ID_CONFLICTS_WITH_CONNECTED_ORG,
    ORG_ID_FLAG_REMEDIATION,
    ORG_ID_NOT_ACTIVE,
    SWITCH_ORG_REMEDIATION,
    WORKSPACE_API_KEY_NO_WORKSPACE,
    WORKSPACE_BELONGS_TO_OTHER_ORG,
)
from dlt_runtime.typing import (
    CallerInfo,
    ConnectChoices,
    JobAccessInfo,
    JobResultInfo,
    OrganizationGroup,
    OrganizationInfo,
    ProfileAccessInfo,
    RuntimeInfo,
    SyncResult,
    WorkspaceChoice,
    WorkspaceInfo,
)
from dlthub_dlt_shim import (
    HAS_ENVIRONMENTS,
    get_current_environment,
    get_data_access_level,
    get_environment_profiles,
    get_other_environment_workspaces,
    get_profile_environment,
)
from dlthub_dlt_shim.deployment import (
    MANIFEST_ENGINE_VERSION,
    AmbiguousJobRef,
    InvalidJobRef,
    JobRefNotFound,
    PackageBuilder,
    TJobRef,
    TJobsDeploymentManifest,
    TTrigger,
    TWorkspaceRequirementsManifest,
    WorkspaceFileSelector,
    WorkspaceRequirementsError,
    create_configuration_file_selector,
    default_dashboard_manifest,
    export_workspace_requirements_with_warnings,
    generate_manifest_hash,
    is_selector,
    load_manifest,
    match_triggers_with_selectors,
    resolve_job_ref,
    save_requirements,
)
from dlthub_dlt_shim.workspace import (
    CliCommandInnerException,
    WorkspaceRunContextNotAvailable,
    active,
    fmt,
    json as json_dlt,
)
from dlthub_sdk import (
    KEEP,
    WORKSPACE_PROFILE,
    Configuration,
    Dataplane,
    Deployment,
    DeployReport,
    Job,
    JobRun,
    Keep,
    LogLine,
    LogSource,
    Runtime,
    Sync,
    VariableChange,
    VariableScope,
    Workspace,
)
from dlthub_sdk.errors import NotFound as SdkNotFound


def _run_id_from_ref(ref: str, run_number: int | None = None) -> UUID | None:
    """Return the job run ID in `ref`, or None. Raises when `run_number` is also
    given."""
    try:
        run_id = UUID(ref)
    except (AttributeError, TypeError, ValueError):
        return None
    if run_number is not None:
        raise CliCommandInnerException(
            cmd="job",
            msg=(
                f"Run number {run_number} cannot be combined with run ID {ref}."
                " Pass a run ID on its own, or a job ref with a run number."
            ),
        )
    return run_id


def _resolve_workspace_by_id(
    caller_info: CallerInfo, workspace: str
) -> WorkspaceInfo | None:
    """Return the workspace of the caller, with any role, whose ID is `workspace`.

    Returns `None` when `workspace` is a name. Raises for a UUID that matches none of
    the workspaces of the caller.
    """
    workspace = workspace.strip()
    # an ID is unambiguous and names a workspace on purpose, so any membership counts
    for ws in caller_info["workspaces"]:
        if workspace == ws["id"]:
            return ws
    try:
        UUID(workspace)
    except ValueError:
        return None
    raise WorkspaceNotFound(workspace)


def _active_orgs(caller_info: CallerInfo) -> list[OrganizationInfo]:
    """All organizations the caller is an active member of."""
    return [org for org in caller_info["organizations"] if org.get("active", True)]


# the organization roles that can create a workspace; a collaborator cannot
_ORG_ROLES_THAT_CREATE_WORKSPACES = ("owner", "member")


def _org_label(caller_info: CallerInfo, organization_id: str) -> str:
    """Render an organization as `name (id)` when the name is known, else as the ID."""
    for org in caller_info["organizations"]:
        if org["id"] == organization_id:
            return f"{org['name']} ({organization_id})"
    return organization_id


def _validate_org_id(caller_info: CallerInfo, org_id: str) -> None:
    """Raise if `org_id` (from `--org-id`) is not in the caller's active organizations."""
    actives = _active_orgs(caller_info)
    if any(org["id"] == org_id for org in actives):
        return
    valid = ", ".join(f"{org['name']} ({org['id']})" for org in actives) or "<none>"
    raise CliCommandInnerException(
        cmd="workspace",
        msg=ORG_ID_NOT_ACTIVE.format(org_id=org_id, valid=valid),
    )


def _validate_connected_org_id(caller_info: CallerInfo, connected_org_id: str) -> None:
    """Raise if the connected organization in `.dlt/config.toml` is not an active
    organization of the caller."""
    # not `_validate_org_id`: the remedy removes the line, which the CLI never changes
    if any(org["id"] == connected_org_id for org in _active_orgs(caller_info)):
        return
    raise CliCommandInnerException(
        cmd="workspace",
        msg=CONNECTED_ORG_NOT_ACCESSIBLE.format(
            connected_org_id=connected_org_id, remediation=SWITCH_ORG_REMEDIATION
        ),
    )


def _check_org_arg_matches_connected(
    caller_info: CallerInfo, connected_org_id: str | None, org_id: str
) -> None:
    """Raise if `--org-id` differs from the connected organization in `config.toml`."""
    if not connected_org_id or connected_org_id == org_id:
        return
    raise CliCommandInnerException(
        cmd="workspace",
        msg=ORG_ID_CONFLICTS_WITH_CONNECTED_ORG.format(
            org_id=org_id,
            connected_label=_org_label(caller_info, connected_org_id),
            remediation=SWITCH_ORG_REMEDIATION,
        ),
    )


def _resolve_effective_org_id(
    caller_info: CallerInfo,
    connected_org_id: str | None,
    org_id: str | None,
) -> str | None:
    """Settle the organization of a `connect`: validate it and apply the precedence.

    The connected organization in `config.toml` comes first, then `--org-id`, then
    None. Raises if `--org-id` is unknown or differs from the connected organization,
    or if the caller can no longer access the connected organization.
    """
    if org_id is not None:
        _validate_org_id(caller_info, org_id)
        _check_org_arg_matches_connected(caller_info, connected_org_id, org_id)
    elif connected_org_id:
        # a deleted organization or a lost membership fails here, not as an empty picker
        _validate_connected_org_id(caller_info, connected_org_id)
    return connected_org_id or org_id


def _raise_cross_org(
    caller_info: CallerInfo,
    ws: WorkspaceInfo,
    effective_org_id: str,
    *,
    from_connected_org: bool,
) -> NoReturn:
    """Raise the error for a workspace in another organization.

    The remedy depends on whether the connected organization or `--org-id` selected the
    effective organization.
    """
    remediation = (
        SWITCH_ORG_REMEDIATION
        if from_connected_org
        else ORG_ID_FLAG_REMEDIATION.format(ws_org_id=ws.get("organization_id"))
    )
    raise CliCommandInnerException(
        cmd="workspace",
        msg=WORKSPACE_BELONGS_TO_OTHER_ORG.format(
            ws_name=ws["name"],
            ws_org=ws.get("organization_name") or ws.get("organization_id"),
            effective_label=_org_label(caller_info, effective_org_id),
            remediation=remediation,
        ),
    )


def _org_id_to_persist(
    caller_info: CallerInfo,
    resolved_ws: WorkspaceInfo | None,
    effective_org_id: str | None,
) -> str:
    """Pick the organization ID that `write_connection` stores, write-once."""
    # the organization of the workspace, else the effective one, else the first active
    if resolved_ws is not None and resolved_ws.get("organization_id"):
        return resolved_ws["organization_id"]
    if effective_org_id:
        return effective_org_id
    return _active_orgs(caller_info)[0]["id"]


def _get_other_environment_workspace_ids(caller_info: CallerInfo) -> dict[str, str]:
    """Map the workspace IDs of the other environments to their environment.

    Without a connection in an environment, the workspaces with the name that dlt gives
    its remote workspace belong to it.
    """
    owners: dict[str, str] = {}
    for environment, (workspace_id, name) in get_other_environment_workspaces().items():
        if workspace_id:
            owners[workspace_id] = environment
        elif name:
            for ws in caller_info["workspaces"]:
                if ws["name"] == name:
                    owners.setdefault(ws["id"], environment)
    return owners


def _get_other_environment_of_name(name: str) -> str | None:
    """Return the other environment whose remote workspace dlt names `name`."""
    return next(
        (
            environment
            for environment, (_, env_name) in get_other_environment_workspaces().items()
            if env_name == name
        ),
        None,
    )


def _get_workspace_named(
    caller_info: CallerInfo, name: str, organization_id: str | None
) -> WorkspaceInfo | None:
    """Return the workspace of the caller named `name`, in `organization_id` when given.
    A workspace that the caller owns comes first."""
    named = [
        ws
        for ws in caller_info["workspaces"]
        if ws["name"] == name and organization_id in (None, ws.get("organization_id"))
    ]
    return next(
        (ws for ws in named if ws.get("role") == "owner"), next(iter(named), None)
    )


def _get_connect_choices(
    caller_info: CallerInfo,
    organization_id: str | None,
    other_environment_ids: Collection[str],
    name: str | None = None,
) -> ConnectChoices:
    """Return the choices of a connect, in `organization_id` when given.

    The choices are the owned workspaces that no other environment uses, named `name`
    when given, and the organizations where the caller can create a workspace.
    """
    return {
        "workspaces": [
            ws
            for ws in caller_info["workspaces"]
            if ws.get("role") == "owner"
            and organization_id in (None, ws.get("organization_id"))
            and ws["id"] not in other_environment_ids
            and name in (None, ws["name"])
        ],
        "create_in": [
            org
            for org in _active_orgs(caller_info)
            if org["role"] in _ORG_ROLES_THAT_CREATE_WORKSPACES
            and organization_id in (None, org["id"])
        ],
    }


def _group_workspaces_by_org(
    caller_info: CallerInfo,
    choices: ConnectChoices,
    workspace_name: str | None = None,
) -> list[OrganizationGroup]:
    """Build the picker groups, one for each active organization with a workspace or a
    create row in `choices`.

    Workspaces named `workspace_name` come before the create row, and the others come
    after it.
    """
    # Ids stamped here drive both the view (`[N]` labels) and the picker
    # resolver — single source of truth for the numbering.
    groups: list[OrganizationGroup] = []
    next_id = 0
    create_in = {org["id"] for org in choices["create_in"]}
    # Server order keeps the picker layout stable across invocations.
    for org in _active_orgs(caller_info):
        org_id = org["id"]
        owned = [
            ws for ws in choices["workspaces"] if ws.get("organization_id") == org_id
        ]
        if not owned and org_id not in create_in:
            continue
        named = [ws for ws in owned if ws["name"] == workspace_name]
        ws_choices: list[WorkspaceChoice] = []
        for ws in named:
            ws_choices.append(WorkspaceChoice(id=next_id, workspace=ws))
            next_id += 1
        create_id: int | None = None
        if org_id in create_in:
            create_id = next_id
            next_id += 1
        for ws in owned:
            if ws not in named:
                ws_choices.append(WorkspaceChoice(id=next_id, workspace=ws))
                next_id += 1
        groups.append(
            OrganizationGroup(
                organization_id=org_id,
                organization_name=org["name"],
                create_id=create_id,
                workspaces=ws_choices,
            )
        )
    return groups


def _get_workspace_name(
    workspaces: list[WorkspaceInfo], workspace_id: str
) -> str | None:
    """Look up the workspace name for the currently connected workspace."""
    for ws in workspaces:
        if ws["id"] == workspace_id:
            return ws["name"]
    return None


def _get_workspace_org_name(
    workspaces: list[WorkspaceInfo], workspace_id: str
) -> str | None:
    """Look up the organization name for the given workspace."""
    for ws in workspaces:
        if ws["id"] == workspace_id:
            return ws.get("organization_name")
    return None


def _ensure_profile_warning(required_profile: str) -> bool:
    """Warn if the recommended profile is missing, on dlt before 1.33 only.

    dlt 1.33 and later checks the profiles when it generates the deployment manifest.
    """
    if HAS_ENVIRONMENTS:
        return True
    try:
        ctx = active()
        available = set(ctx.available_profiles())
        if required_profile not in available:
            if required_profile == "access":
                fmt.warning(
                    "No `access` profile found. dlt uses only the default config and"
                    " secrets. Sharing of dashboards and data apps can be limited."
                )
            elif required_profile == "prod":
                fmt.warning(
                    "No `prod` profile found. dlt uses only the default config and"
                    " secrets."
                )
            return False
        return True
    except Exception:  # noqa: BLE001 -- any lookup failure counts as no profile
        # a missing profile is not an error
        return False


def _job_to_api_item(job: Any) -> Mapping[str, Any]:
    # manifests keep datetime interval bounds; the SDK wraps each definition
    # free-form, so render JSON-native (isoformat) before handing it over.
    return cast(Mapping[str, Any], json.loads(json_dlt.dumps(job)))


def _generate_local_manifest(
    name_or_path: str | None = None, use_all: bool = True
) -> tuple[TJobsDeploymentManifest, str, list[Mapping[str, Any]], list[str]]:
    """Generate the deployment manifest of the active environment from a module or a
    file. The default is the deployment module of the environment."""
    # without a name, dlt resolves the deployment module of the environment and names it if missing
    manifest, manifest_hash, warnings = load_manifest(name_or_path, use_all=use_all)
    api_jobs = [_job_to_api_item(job) for job in manifest["jobs"]]
    return manifest, manifest_hash, api_jobs, warnings


def _get_warnings_naming_job(warnings: Sequence[str], job_ref: str) -> list[str]:
    """Return the deployment manifest warnings that name `job_ref` in backticks or in
    single quotes."""
    return [w for w in warnings if f"`{job_ref}`" in w or f"'{job_ref}'" in w]


def _default_dashboard_manifest_bundle() -> tuple[
    TJobsDeploymentManifest, str, list[Mapping[str, Any]], list[str]
]:
    """Build the deployment manifest with only the workspace dashboard, for the active
    environment."""

    manifest = default_dashboard_manifest()
    manifest_hash = generate_manifest_hash(manifest)
    api_jobs = [_job_to_api_item(job) for job in manifest["jobs"]]
    return manifest, manifest_hash, api_jobs, []


# Loaders that call the runtime, without display


def _resolve_job_ref_from_server(
    name_or_ref: str,
    *,
    workspace: Workspace[Sync],
    include_archived: bool = True,
) -> str:
    """Resolve a name, a partial job ref or an ID to a canonical job ref. Raises if no
    job matches."""
    # UUID — pass through; `_fetch_job_info` reads it by id.
    try:
        UUID(name_or_ref)
        return name_or_ref
    except ValueError:
        pass

    # Qualified `section.name` / `jobs.section.name` — resolve locally (no server scope needed).
    if "." in name_or_ref:
        try:
            return str(resolve_job_ref(name_or_ref))
        except (InvalidJobRef, JobRefNotFound, AmbiguousJobRef):
            raise CliCommandInnerException(
                cmd="job",
                msg=JOB_SELECTOR_NOT_FOUND.format(selector=name_or_ref),
            )

    # Bare name — try local manifest first to avoid a server round-trip.
    try:
        manifest, _, _, _ = _generate_local_manifest()
        local_refs = [TJobRef(j["job_ref"]) for j in manifest.get("jobs", [])]
        try:
            return str(resolve_job_ref(name_or_ref, local_refs))
        except (InvalidJobRef, JobRefNotFound, AmbiguousJobRef):
            pass
    except Exception:  # noqa: BLE001, S110 -- any local manifest failure falls back to the server
        # No local manifest — fall back to the server.
        pass

    # Bare name — fetch the workspace job list as the resolution scope.
    jobs = _fetch_jobs(workspace, include_archived=include_archived)
    if jobs:
        try:
            return str(resolve_job_ref(name_or_ref, [TJobRef(j.job_ref) for j in jobs]))
        except (InvalidJobRef, JobRefNotFound, AmbiguousJobRef):
            pass

    raise CliCommandInnerException(
        cmd="job",
        msg=JOB_SELECTOR_NOT_FOUND.format(selector=name_or_ref),
    )


def _resolve_trigger_selectors(
    selectors: list[str],
    *,
    workspace: Workspace[Sync],
) -> tuple[list[str], list[str]]:
    """Split CLI args into (selectors, job_refs); bare names resolve to canonical job_refs."""
    out_selectors: list[str] = []
    out_job_refs: list[str] = []
    jobs: list[Job[Sync]] | None = None

    for s in selectors:
        if is_selector(s):
            out_selectors.append(s)
            continue

        if jobs is None:
            try:
                jobs = _fetch_jobs(workspace)
            except Exception:  # noqa: BLE001 -- a failed listing resolves against no jobs
                jobs = []

        job_refs = [TJobRef(job.job_ref) for job in jobs]
        try:
            ref = str(resolve_job_ref(s, job_refs))
            out_job_refs.append(ref)
        except (InvalidJobRef, JobRefNotFound, AmbiguousJobRef):
            # no match: pass it on as a selector, and the API reports the miss
            out_selectors.append(s)

    return out_selectors, out_job_refs


def requires_auth(
    _func: Callable[..., Any] | None = None, *, auto_login: bool = True
) -> Callable[..., Any]:
    """Inject an authenticated `session`, and log in when there is no token, unless an
    API key is configured."""

    # `auto_login=True` (default): device flow starts when login required,
    # `--resume` is printed in non-interactive mode, controller body skipped via
    # `return None`. `auto_login=False` raises a clean error instead.
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            session: CliSession | None = kwargs.pop("session", None)
            if session is None:
                session = CliSession(run_context=active())
            # an API key has no JWT, and `principal_kind()` refuses an unknown prefix
            if session.authentication_method() is AuthenticationMethod.API_KEY:
                session.principal_kind()
                kwargs["session"] = session
                return func(*args, **kwargs)
            try:
                session.authenticate()
            except RuntimeNotAuthenticated as e:
                if not auto_login:
                    raise CliCommandInnerException(
                        cmd="dlthub",
                        msg="Not logged in. Run `dlthub login` first.",
                        inner_exc=e,
                    ) from e
                # Late import: helpers → _runtime_command would otherwise cycle.
                # Current package
                from dlt_runtime._runtime_command import (  # noqa: PLC0415
                    login as login_cmd,
                )

                result = login_cmd(minimal_logging=True, not_logged_in_hint=True)
                if result is None:
                    return None
                session = result
            kwargs["session"] = session
            return func(*args, **kwargs)

        return wrapper

    return decorator if _func is None else decorator(_func)


def _get_not_connected_message() -> str:
    """Return the message for a command that needs a remote workspace. On dlt 1.33 and
    later, it names the environment."""
    environment = get_current_environment()
    if environment is None:
        return NOT_CONNECTED_TO_WORKSPACE
    return NOT_CONNECTED_TO_WORKSPACE_IN_ENVIRONMENT.format(
        environment=environment["name"]
    )


def requires_workspace(
    _func: Callable[..., Any] | None = None,
    *,
    auto_connect: bool = True,
) -> Callable[..., Any]:
    """Require a remote workspace connected in the environment, and connect one through
    the picker when allowed.

    Injects `runtime` and `workspace` when the command declares them. Goes under
    `@requires_auth`.
    """

    # Reads `session` already placed by @requires_auth.
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        wanted = set(signature(func).parameters)

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            session: CliSession | None = kwargs.get("session")
            assert session is not None, (
                "@requires_workspace must be stacked under @requires_auth"
            )
            if not session.has_workspace():
                if session.principal_kind() is PrincipalKind.SERVICE_ACCOUNT:
                    raise CliCommandInnerException(
                        cmd="dlthub", msg=WORKSPACE_API_KEY_NO_WORKSPACE
                    )
                if (
                    not auto_connect
                    or session.authentication_method() is AuthenticationMethod.API_KEY
                ):
                    raise CliCommandInnerException(
                        cmd="dlthub", msg=_get_not_connected_message()
                    )
                # Current package
                from dlt_runtime._runtime_command import (  # noqa: PLC0415
                    _connect_workspace_with_picker,
                )

                _connect_workspace_with_picker(session)
            # Each command declares what it needs; the workspace is read once
            # here rather than re-derived by every loader it calls.
            # Module-attribute lookup keeps `patch.object(runtime, ...)` effective.
            client = kwargs.get("runtime")
            if client is None and {"runtime", "workspace"} & wanted:
                client = _runtime_module.get_sdk_runtime(session)
            if "runtime" in wanted:
                kwargs["runtime"] = client
            if "workspace" in wanted and kwargs.get("workspace") is None:
                assert client is not None
                with handle_client_exceptions():
                    kwargs["workspace"] = client.workspaces.get(id=session.workspace_id)
            if "session" not in wanted:
                kwargs.pop("session", None)
            return func(*args, **kwargs)

        return wrapper

    return decorator if _func is None else decorator(_func)


def _get_latest_run(
    workspace: Workspace[Sync],
    job_ref: str | None = None,
) -> JobRun[Sync]:
    """Get the latest run for a job, or for the workspace if no job is given."""
    with handle_client_exceptions():
        runs = (
            _job_by_ref_or_id(workspace, job_ref).runs
            if job_ref
            else workspace.job_runs
        )
    # Translated outside the shim: it wraps everything raised inside it, so a
    # NoRunsFound raised in there would reach `workspace info` as a RuntimeError.
    try:
        with handle_client_exceptions():
            return runs.latest()
    except RuntimeClientException as e:
        # The server reports "nothing has run yet" the same way it reports a
        # missing job; the job above already proved it exists.
        if not isinstance(e.__cause__, SdkNotFound):
            raise
        raise NoRunsFound(
            "This job has no job runs yet."
            if job_ref
            else "This workspace has no job runs yet."
        ) from e


def _fetch_run_detail(
    run_id: UUID,
    *,
    workspace: Workspace[Sync],
) -> JobRun[Sync]:
    """Fetch a single run's current detail (status, timings, duration) by ID."""
    with handle_client_exceptions():
        return workspace.job_runs.get(id=str(run_id))


def _fetch_job_result(run: JobRun[Sync]) -> JobResultInfo:
    """Fetch the job result a run declared, keeping only the `TJobResult` fields."""
    with handle_client_exceptions():
        try:
            envelope = run.trace().result
        except SdkNotFound:
            raise NoJobResult(f"Run #{run.number} declared no job result") from None
    return cast(
        JobResultInfo,
        {k: envelope[k] for k in JobResultInfo.__annotations__ if k in envelope},
    )


def _fetch_available_regions(*, runtime: Runtime[Sync]) -> Sequence[Dataplane[Sync]]:
    """Fetch available regions."""
    with handle_client_exceptions("Failed to fetch available regions"):
        return runtime.dataplanes.list()


def _resolve_run_id_by_number(
    *,
    workspace: Workspace[Sync],
    job_path_or_name: str,
    run_number: int,
) -> UUID:
    with handle_client_exceptions():
        job = _job_by_ref_or_id(workspace, job_path_or_name)
        for run in job.runs.list(number=run_number, limit=1):
            return UUID(run.id)
    raise CliCommandInnerException(
        cmd="job",
        msg=f"Run number {run_number} not found for job {job_path_or_name}",
    )


def export_requirements_manifest() -> tuple[TWorkspaceRequirementsManifest, list[str]]:
    """Export the requirements that a deployment uploads with the code tarball, with the
    warnings of the export."""
    try:
        return export_workspace_requirements_with_warnings(Path(active().run_dir))
    except WorkspaceRequirementsError as ex:
        raise CliCommandInnerException(
            "sync", f"Failed to export workspace requirements: {ex}"
        ) from ex


def _do_sync_deployment(
    *,
    workspace: Workspace[Sync],
    dry_run: bool = False,
) -> SyncResult:
    """Three-step sync: empty-body POST mints upload token; multipart upload
    to the DP API stores bytes in vault and writes the row back to the CP;
    the upload response carries the full ``DeploymentResponse``.
    """
    deployments = workspace.deployments

    # Build the tarball locally (gives us the ``content_hash``) so we can
    # short-circuit when the latest deployment already matches.
    content_stream = BytesIO()
    package_builder = PackageBuilder(context=active())
    package_hash = package_builder.write_package_to_stream(
        file_selector=WorkspaceFileSelector(active()), output_stream=content_stream
    )
    # A workspace with nothing deployed yet has no latest, which is not an error.
    with handle_client_exceptions():
        try:
            if deployments.latest().content_hash == package_hash:
                content_stream.close()
                return SyncResult(status="no_changes")
        except SdkNotFound:
            pass

    # a dry run fails on the same requirements as the upload
    try:
        manifest, warnings = export_requirements_manifest()
    except CliCommandInnerException:
        content_stream.close()
        raise

    if dry_run:
        content_stream.close()
        return SyncResult(
            status="would_create",
            data={"package_hash": package_hash},
            warnings=warnings,
        )

    requirements_stream = BytesIO()
    save_requirements(manifest, requirements_stream)
    requirements_bytes = requirements_stream.getvalue()

    # The SDK owns both phases: the create call mints an id, a URL and a token
    # scoped to this one upload, so nothing else can supply them.
    with handle_client_exceptions():
        stored = deployments.upload(
            code=content_stream.getvalue(), requirements=requirements_bytes
        )
    return SyncResult(
        status="created",
        data=_extract_keys(stored.to_dict(), DEPLOYMENT_HEADERS),
        warnings=warnings,
    )


def _do_sync_configuration(
    *,
    workspace: Workspace[Sync],
    dry_run: bool = False,
) -> SyncResult:
    """Three-step sync (configuration variant). See ``_do_sync_deployment``."""
    configurations = workspace.configurations
    content_stream = BytesIO()
    package_builder = PackageBuilder(context=active())
    package_hash = package_builder.write_package_to_stream(
        file_selector=create_configuration_file_selector(active()),
        output_stream=content_stream,
    )

    # A workspace with nothing configured yet has no latest, which is not an error.
    with handle_client_exceptions():
        try:
            if configurations.latest().content_hash == package_hash:
                content_stream.close()
                return SyncResult(status="no_changes")
        except SdkNotFound:
            pass

    if dry_run:
        content_stream.close()
        return SyncResult(status="would_create", data={"package_hash": package_hash})

    with handle_client_exceptions():
        stored = configurations.upload(data=content_stream.getvalue())
    return SyncResult(
        status="created",
        data=_extract_keys(stored.to_dict(), CONFIGURATION_HEADERS),
    )


def _fetch_runtime_info(
    *, session: CliSession, workspace: Workspace[Sync]
) -> RuntimeInfo:
    """Fetch workspace overview data — returns RuntimeInfo model.

    Email is shown for humans only; a workspace key's service-account email stays hidden.
    """
    caller_info = session.fetch_caller_info()
    workspaces = caller_info["workspaces"]
    identity = caller_info.get("identity")
    email = (
        identity["email"]
        if identity and session.principal_kind() is PrincipalKind.HUMAN
        else None
    )
    ws_id = workspace.id

    info = RuntimeInfo(
        workspace_id=ws_id,
        workspace_name=_get_workspace_name(workspaces, ws_id),
        organization_name=_get_workspace_org_name(workspaces, ws_id),
        workspace_url=urls.workspace_url(ws_id),
        local_dir=str(active().run_dir),
        job_count=0,
    )
    if email:
        info["email"] = email

    with handle_client_exceptions():
        job_count = workspace.jobs.count()
    if job_count:
        info["job_count"] = job_count

    try:
        latest_run = _get_latest_run(workspace)
    except NoRunsFound:
        latest_run = None
    if latest_run is not None:
        # No manifest in this code path — `section.name` is the safe shortest form.
        info["latest_run_name"] = format_job_selector(latest_run.job_ref)
        info["latest_run_status"] = str(latest_run.status)
        if latest_run.started_at is not None:
            info["latest_run_started"] = latest_run.started_at
        if latest_run.finished_at is not None:
            info["latest_run_ended"] = latest_run.finished_at

    # a workspace can have no deployment and no configuration yet
    with handle_client_exceptions():
        try:
            latest_deployment = workspace.deployments.latest()
        except SdkNotFound:
            latest_deployment = None
        try:
            latest_configuration = workspace.configurations.latest()
        except SdkNotFound:
            latest_configuration = None
    if latest_deployment is not None:
        info["deployment_version"] = latest_deployment.version
        info["deployment_date"] = latest_deployment.created_at
    if latest_configuration is not None:
        info["configuration_version"] = latest_configuration.version
        info["configuration_date"] = latest_configuration.created_at

    environment = get_current_environment()
    if environment is not None:
        info["environment"] = environment["name"]
        info["profiles"] = [
            ProfileAccessInfo(name=name, data_access=data_access)
            for name, data_access in get_environment_profiles(environment)
        ]

    return info


def _legacy_data_access(profile: str) -> str:
    """Return the data access that the runtime grants to `profile` when the job
    definition declares no `access`: read for `access`, write for any other profile."""
    # HACK: drop with dlt < 1.33 support; from dlt 1.33, every job declares `access`
    return "read" if profile == "access" else "write"


def _resolve_job_access(
    job_definition: Mapping[str, Any], profile: str
) -> JobAccessInfo:
    """Return the profile of the job, its declared data access (or the one that the
    runtime grants for a job definition without `access`) and the local environment that
    declares the profile."""
    access = job_definition.get("access")
    info = JobAccessInfo(
        profile=profile,
        data_access=(
            _legacy_data_access(profile)
            if access is None
            else get_data_access_level(access)
        ),
    )
    environment = get_profile_environment(profile)
    if environment:
        info["environment"] = environment
    return info


LogStreamEvent = tuple[Literal["log", "warning", "error"], str]

# Time after a run ends in which its logs can still be on the way to blob storage.
RECENTLY_FINISHED_LOG_WINDOW = timedelta(minutes=3)


def _is_recently_finished_terminal(finished_at: datetime | None) -> bool:
    """Return True when a terminal run ended within RECENTLY_FINISHED_LOG_WINDOW."""
    if finished_at is None:
        return False
    return datetime.now(UTC) - finished_at < RECENTLY_FINISHED_LOG_WINDOW


def _fetch_workspace_variables(
    workspace: Workspace[Sync],
    *,
    profile: str | None = None,
    workspace_only: bool = False,
) -> tuple[VariableScope, ...]:
    """Every scope unless a selector narrows it to one."""
    # The SDK takes one selector: KEEP for every scope, None for the
    # workspace-level one, a name for that profile.
    wanted: str | None | Keep = KEEP
    if workspace_only:
        wanted = WORKSPACE_PROFILE
    elif profile is not None:
        wanted = profile
    with handle_client_exceptions("Failed to list variables"):
        return workspace.variables.list(profile=wanted)


def _change_workspace_variables(
    workspace: Workspace[Sync],
    *,
    profile: str | None,
    plain: dict[str, str] | None = None,
    secrets: dict[str, str] | None = None,
    deletes: list[str] | None = None,
) -> tuple[VariableChange, ...]:
    """One atomic batch against a single scope; ``profile=None`` is workspace-wide."""
    with handle_client_exceptions("Failed to change variables"):
        return workspace.variables.apply(
            profile=profile,
            upserts=plain,
            secrets=secrets,
            deletes=deletes,
        )


def _should_hide_log_line(log: LogLine) -> bool:
    """Drop runner-internal diagnostics from user output."""
    return log.source is LogSource.RUNNER


def _fetch_workspaces(
    session: CliSession,
) -> tuple[list[Any], str | None]:
    """Return (workspaces, current_workspace_id) for display."""
    try:
        current_ws_id: str | None = session.workspace_id
    except (RuntimeOperationNotAuthorized, WorkspaceRunContextNotAvailable):
        current_ws_id = None
    return session.fetch_caller_info()["workspaces"], current_ws_id


def _fetch_job_run_info(
    workspace: Workspace[Sync],
    *,
    job_path_or_name: str,
    run_number: int | None = None,
) -> JobRun[Sync]:
    """Resolve and fetch a single run."""
    run_id = _run_id_from_ref(job_path_or_name, run_number)
    if run_id is not None:
        return _fetch_run_detail(run_id, workspace=workspace)
    if run_number is None:
        # `latest` already returns the full run, so there is nothing to re-read.
        return _get_latest_run(workspace, job_path_or_name)
    run_id = _resolve_run_id_by_number(
        workspace=workspace,
        job_path_or_name=job_path_or_name,
        run_number=run_number,
    )
    return _fetch_run_detail(run_id, workspace=workspace)


def _fetch_runs(
    workspace: Workspace[Sync],
    job_path_or_name: str | None = None,
    *,
    running_only: bool = False,
) -> list[JobRun[Sync]]:
    """Fetch runs, optionally filtered by job. Returns runs sorted desc by number."""
    # `running_only` filters out terminal-state runs client-side; the server
    # endpoint has no equivalent flag yet (issue: TODO follow-up).
    with handle_client_exceptions():
        runs = (
            _job_by_ref_or_id(workspace, job_path_or_name).runs
            if job_path_or_name
            else workspace.job_runs
        )
        items = list(runs.list(limit=100))
    if running_only:
        items = [r for r in items if not r.finished]
    # Server orders by created_at DESC; trust that — no client-side resort.
    return items


def _fetch_deployments(
    workspace: Workspace[Sync],
) -> list[Deployment[Sync]]:
    """Fetch the newest 100 deployments."""
    with handle_client_exceptions():
        return list(workspace.deployments.list(limit=100))


def _fetch_deployment_info(
    workspace: Workspace[Sync],
    deployment_version_no: int | None = None,
) -> Deployment[Sync]:
    """Fetch a single deployment (latest or by version). Returns deployment model."""
    with handle_client_exceptions():
        held = workspace.deployments
        if deployment_version_no is None:
            return held.latest()
        return held.get(version=deployment_version_no)


def _fetch_configurations(
    workspace: Workspace[Sync],
) -> list[Configuration[Sync]]:
    """Fetch the newest 100 configurations."""
    with handle_client_exceptions():
        return list(workspace.configurations.list(limit=100))


def _fetch_configuration_info(
    workspace: Workspace[Sync],
    configuration_version_no: int | None = None,
) -> Configuration[Sync]:
    """Fetch a single configuration (latest or by version). Returns configuration model."""
    with handle_client_exceptions():
        held = workspace.configurations
        if configuration_version_no is None:
            return held.latest()
        return held.get(version=configuration_version_no)


def _fetch_jobs(
    workspace: Workspace[Sync],
    *,
    include_archived: bool = False,
) -> list[Job[Sync]]:
    """Fetch all jobs. Returns list of job models."""
    # Including archived jobs means dropping the filter, not naming both values.
    with handle_client_exceptions():
        jobs = workspace.jobs
        return list(jobs.list(archived=KEEP if include_archived else False))


def _filter_jobs_by_selectors(
    jobs: list[Job[Sync]],
    selectors: list[str],
) -> list[Job[Sync]]:
    """Filter jobs by trigger selectors (client-side).

    Empty selectors → empty match (nothing was asked for).
    """
    if not selectors:
        return []

    return [
        job
        for job in jobs
        if match_triggers_with_selectors(
            str(job.job_type), [TTrigger(t) for t in job.triggers], selectors
        )
    ]


def _resolve_selectors_to_jobs(
    args: list[str],
    *,
    workspace: Workspace[Sync],
    include_archived: bool = False,
) -> list[Job[Sync]]:
    """Resolve CLI selector/job-ref args to matched jobs.

    Splits *args* into selectors and bare job refs, fetches all jobs,
    applies selector matching and ref resolution, returns the union.
    Returns all jobs when *args* is empty.
    """
    jobs = _fetch_jobs(workspace, include_archived=include_archived)
    if not args:
        return jobs

    selectors: list[str] = []
    ref_set: set[str] = set()
    job_refs = [TJobRef(job.job_ref) for job in jobs]

    for s in args:
        if is_selector(s):
            selectors.append(s)
        else:
            try:
                ref_set.add(str(resolve_job_ref(s, job_refs)))
            except (InvalidJobRef, JobRefNotFound, AmbiguousJobRef):
                selectors.append(s)

    selector_matched = _filter_jobs_by_selectors(jobs, selectors)
    ref_matched = [job for job in jobs if job.job_ref in ref_set]

    seen: set[str] = set()
    result: list[Job[Sync]] = []
    for job in [*selector_matched, *ref_matched]:
        if job.job_ref not in seen:
            seen.add(job.job_ref)
            result.append(job)
    return result


def _fetch_job_info(
    workspace: Workspace[Sync],
    job_path_or_name: str,
) -> Job[Sync]:
    """Fetch a single job by ID or canonical job ref. Returns job model."""
    with handle_client_exceptions():
        return _job_by_ref_or_id(workspace, job_path_or_name)


def _job_by_ref_or_id(workspace: Workspace[Sync], job_ref_or_id: str) -> Job[Sync]:
    try:
        job_id = UUID(job_ref_or_id)
    except ValueError:
        return workspace.jobs.get_by_ref(job_ref_or_id)
    return workspace.jobs.get(id=str(job_id))


def _do_deploy_manifest(
    *,
    manifest_hash: str,
    api_jobs: Sequence[Mapping[str, Any]],
    deployment_module: str | None,
    description: str | None,
    dry_run: bool,
    workspace: Workspace[Sync],
) -> DeployReport[Sync]:
    """Reconcile the jobs of the workspace against the deployment manifest."""
    if not api_jobs:
        # the runtime would take it and archive every job of the module
        raise CliCommandInnerException(cmd="deploy", msg=NO_JOBS_TO_DEPLOY)
    with handle_client_exceptions("Failed to deploy manifest"):
        return workspace.jobs.deploy_manifest(
            {"engine_version": MANIFEST_ENGINE_VERSION, "jobs": api_jobs},
            manifest_hash=manifest_hash,
            deployment_module=deployment_module,
            description=description,
            dry_run=dry_run,
        )
