# Python internals
import os
import time
from dataclasses import dataclass, field
from enum import StrEnum

# Current package
from dlt_runtime._telemetry import DEVICE_ID_HEADER, get_telemetry_device_id
from dlt_runtime.exceptions import (
    ApiKeyInvalid,
    ErrorCode,
    OrgRegionRequired,
    RuntimeClientException,
    RuntimeNotAuthenticated,
    RuntimeOperationNotAuthorized,
    WorkspaceLimitReached,
    handle_client_exceptions,
)
from dlt_runtime.strings import (
    API_KEY_UNRECOGNIZED,
    REMOTE_WORKSPACE_NOT_ACCESSIBLE,
    REMOTE_WORKSPACE_NOT_ACCESSIBLE_IN_ENVIRONMENT,
)
from dlt_runtime.typing import CallerInfo, WorkspaceInfo
from dlt_runtime.urls import normalize_api_base_url
from dlt_runtime.version import USER_AGENT
from dlthub_dlt_shim import (
    get_current_environment,
    get_remote_organization_id,
    get_remote_workspace_id,
)
from dlthub_dlt_shim.workspace import (
    RunContextBase,
    RuntimeConfiguration,
    SecretsTomlProvider,
    WorkspaceRunContext,
    WorkspaceRunContextNotAvailable,
    active,
    connect_remote_workspace,
    disconnect_remote_workspace,
    fmt,
    set_global_secret,
)
from dlthub_sdk import (
    Organization,
    OrganizationCaller,
    Runtime,
    Sync,
    Workspace,
    connect,
)
from dlthub_sdk._auth import AuthTransport, decode_token
from dlthub_sdk.errors import (
    Conflict as SdkConflict,
    NotAuthenticated as SdkNotAuthenticated,
)

PERSONAL_API_KEY_PREFIX = "dlt_u_"
WORKSPACE_API_KEY_PREFIX = "dlt_sa_"


class AuthenticationMethod(StrEnum):
    """How the CLI authenticates. API keys are static: no JWT, no refresh token."""

    JWT = "jwt"
    API_KEY = "api_key"


class PrincipalKind(StrEnum):
    """Who the stored credential acts as.

    Derived from the credential the CLI holds, never read off a response, so it
    is the vocabulary of the CLI, not of the runtime.
    """

    HUMAN = "human"
    SERVICE_ACCOUNT = "service_account"


def _tls_verify() -> bool:
    """TLS verification toggle for httpx clients targeting the data plane."""

    return os.environ.get("DLT_RUNTIME_INSECURE", "").strip().lower() not in {
        "1",
        "true",
        "yes",
    }


@dataclass
class AuthInfo:
    user_id: str
    email: str
    jwt_token: str
    token_expiry: float | None = None
    feature_flags: list[str] = field(default_factory=list)


class CliSession:
    """Who the caller is, what proves it, and which workspace they are on.

    One per command. Owns what the CLI stores on disk: the JWT and the refresh token
    in the global secrets, and the remote workspace and the connected organization of
    the environment in the local config. The SDK never touches the filesystem. Most
    reads need a `WorkspaceRunContext`. `has_workspace` probes for a connected remote
    workspace.
    """

    auth_info: AuthInfo | None = None

    _run_context: RunContextBase
    _remote_workspace_id: str | None = None
    """The remote workspace that this command connected the environment to."""

    def __init__(self, run_context: RunContextBase) -> None:
        self._run_context = run_context

    @property
    def workspace_run_context(self) -> WorkspaceRunContext:
        if isinstance(self._run_context, WorkspaceRunContext):
            return self._run_context
        else:
            raise WorkspaceRunContextNotAvailable(self._run_context.run_dir)

    @property
    def run_context(self) -> WorkspaceRunContext:
        if not isinstance(self._run_context, WorkspaceRunContext):
            raise RuntimeOperationNotAuthorized(
                "Run context is not a WorkspaceRunContext"
            )
        return self._run_context

    @property
    def workspace_id(self) -> str:
        ws_id = self._remote_workspace_id or get_remote_workspace_id(
            self.workspace_run_context
        )
        if not ws_id:
            raise RuntimeOperationNotAuthorized()
        return ws_id

    def has_workspace(self) -> bool:
        """True iff a workspace is currently connected (probes `workspace_id`)."""
        try:
            _ = self.workspace_id
            return True
        except RuntimeOperationNotAuthorized:
            return False

    def authentication_method(self) -> AuthenticationMethod:
        if self.workspace_run_context.runtime_config.api_key:
            return AuthenticationMethod.API_KEY
        return AuthenticationMethod.JWT

    def principal_kind(self) -> PrincipalKind:
        """Who the credential acts as. Raises on an API key with an unknown prefix."""
        api_key = self.workspace_run_context.runtime_config.api_key
        if api_key is None or api_key.startswith(PERSONAL_API_KEY_PREFIX):
            return PrincipalKind.HUMAN
        if api_key.startswith(WORKSPACE_API_KEY_PREFIX):
            return PrincipalKind.SERVICE_ACCOUNT
        raise ApiKeyInvalid(API_KEY_UNRECOGNIZED)

    @property
    def organization_id(self) -> str | None:
        """The connected organization of the environment, as dlt reads it, or None."""
        # write-once: the CLI never changes it, and the user removes it to switch
        return get_remote_organization_id(self.workspace_run_context)

    def authenticate(self) -> AuthInfo:
        try:
            return self._read_token()
        except RuntimeNotAuthenticated:
            # Token invalid/expired — try refresh before giving up.
            try:
                if self.refresh():
                    assert self.auth_info is not None
                    return self.auth_info
            except Exception:  # noqa: BLE001, S110 -- the original error is re-raised
                pass
            raise

    def login(self, token: str, refresh_token: str | None = None) -> AuthInfo:
        auth_info = self._save_token_and_refresh_token(token, refresh_token)
        self._bootstrap_caller()
        return auth_info

    def logout(self) -> None:
        self._delete_token()
        self._delete_refresh_token()
        self.auth_info = None

    def refresh(self) -> bool:
        """Refresh JWT using stored refresh token. Returns True on success."""
        # Bail out early if there's no refresh token stored
        stored_refresh_token = self._read_refresh_token()
        if not stored_refresh_token:
            return False

        # A rejected token is an answer, not a failure; anything else (5xx,
        # network) propagates to the caller.
        tokens = get_auth_transport().refresh(refresh_token=stored_refresh_token)
        if tokens is None:
            return False

        # both tokens in one write, see `_save_token_and_refresh_token`
        self._save_token_and_refresh_token(tokens.access_token, tokens.refresh_token)
        return True

    def mint_swap_code(self) -> str | None:
        """Mint a single-use code that logs the web app into this CLI session.

        Returns None when no refresh token is stored or the auth service
        rejects it — callers fall back to opening the plain URL.
        """
        stored_refresh_token = self._read_refresh_token()
        if not stored_refresh_token:
            return None
        try:
            return get_auth_transport().create_session_swap_code(
                refresh_token=stored_refresh_token
            )
        except Exception:  # noqa: BLE001 -- no swap code when the refresh fails
            return None

    def write_connection(self, workspace_id: str, organization_id: str) -> None:
        """Persist the remote workspace of the environment (always) and the organization
        (write-once) to `.dlt/config.toml`."""
        # the connected organization is write-once; to switch, the user removes it
        existing_org_id = self.organization_id
        if existing_org_id is not None:
            # invariant: the organization of the workspace is the connected organization
            assert organization_id == existing_org_id, (
                f"organization_id mismatch: caller passed {organization_id!r}, "
                f"connected is {existing_org_id!r}"
            )
        connect_remote_workspace(
            self.workspace_run_context,
            workspace_id=str(workspace_id),
            organization_id=str(organization_id) if existing_org_id is None else None,
        )
        self._remote_workspace_id = str(workspace_id)

    def write_workspace_name(self, name: str) -> None:
        """Persist the name of the connected remote workspace to `.dlt/config.toml`."""
        connect_remote_workspace(self.workspace_run_context, workspace_name=name)

    def _read_token(self) -> AuthInfo:
        config = self.workspace_run_context.runtime_config
        if not config.auth_token:
            raise RuntimeNotAuthenticated("No token found")
        self.auth_info = self._validate_and_decode_user_jwt(config.auth_token)
        return self.auth_info

    def _save_token_and_refresh_token(
        self, token: str, refresh_token: str | None = None
    ) -> AuthInfo:
        """Persist the JWT, and the refresh token when given, in one write of the global secrets.

        A new JWT next to the old, server-revoked refresh token would trip theft detection on the
        next refresh and revoke every token of the user.
        """
        self.auth_info = self._validate_and_decode_user_jwt(token)
        tokens = {"auth_token": token}
        if refresh_token is not None:
            tokens["refresh_token"] = refresh_token
        # a dict merges into the section, so both tokens land in one write. The session
        # sends `auth_info`, so the resolved config of the command needs no reload.
        set_global_secret(
            self.run_context,
            RuntimeConfiguration.__section__,
            tokens,
            reload_context=False,
        )
        return self.auth_info

    def _bootstrap_caller(self) -> None:
        """Call `/me` at login to bootstrap the organization of the caller, then
        validate the local state."""
        # no final period: `handle_client_exceptions` appends ". <error>"
        error_message = (
            "Failed to get your user info from the dltHub API. Run `dlthub login` again"
        )
        # Only a user token reaches `/me`; login always holds one by here.
        with handle_client_exceptions(error_message):
            get_sdk_runtime(self).me()

        self.fetch_caller_info()

    def fetch_caller_info(self) -> CallerInfo:
        """Return the workspaces and organizations of the caller, from the organization
        endpoints that every principal can call."""
        error_message = (
            "Failed to get workspace info from the dltHub API. Run `dlthub login`, or"
            " update your API key"
        )
        with handle_client_exceptions(error_message):
            runtime = get_sdk_runtime(self)
            # One `me` per organization; the SDK keeps the fan-out visible.
            callers = [(org, org.me()) for org in runtime.organizations.list()]

        caller_info: CallerInfo = {
            "workspaces": [
                ws
                for org, caller in callers
                for ws in self._caller_to_workspace_infos(org, caller)
            ],
            # list_organizations only returns active memberships.
            "organizations": [
                {
                    "id": org.id,
                    "name": org.name,
                    "role": caller.role,
                    "active": True,
                }
                for org, caller in callers
            ],
        }
        if callers:
            first = callers[0][1]
            caller_info["identity"] = {
                "email": first.email,
                "user_id": first.user_id,
                "organization_membership_id": first.organization_membership_id,
            }
        if self.principal_kind() is PrincipalKind.HUMAN:
            self._validate_remote_workspace(caller_info)
        return caller_info

    def _caller_to_workspace_infos(
        self, org: "Organization[Sync]", caller: "OrganizationCaller[Sync]"
    ) -> list[WorkspaceInfo]:
        """The caller's workspaces in one organization, each stamped with it."""
        workspaces = []
        for membership in caller.workspace_memberships:
            info = self._convert_workspace(membership.workspace)
            info["role"] = membership.role
            info["organization_id"] = org.id
            info["organization_name"] = org.name
            workspaces.append(info)
        return workspaces

    def _validate_remote_workspace(self, caller_info: CallerInfo) -> None:
        """Remove the connection of the environment to a remote workspace that the
        caller cannot access."""
        # `workspace connect` checks the connection of a workspace API key instead. The
        # connected organization stays: the CLI never changes it.
        workspace_id = get_remote_workspace_id(self.workspace_run_context)
        accessible_ws = {ws["id"] for ws in caller_info["workspaces"]}
        if not workspace_id or workspace_id in accessible_ws:
            return
        environment = get_current_environment()
        disconnect_remote_workspace(self.workspace_run_context)
        self._remote_workspace_id = None
        if environment is None:
            fmt.warning(
                REMOTE_WORKSPACE_NOT_ACCESSIBLE.format(workspace_id=workspace_id)
            )
        else:
            fmt.warning(
                REMOTE_WORKSPACE_NOT_ACCESSIBLE_IN_ENVIRONMENT.format(
                    workspace_id=workspace_id, environment=environment["name"]
                )
            )

    def _convert_workspace(self, workspace: "Workspace[Sync]") -> WorkspaceInfo:
        info: WorkspaceInfo = {
            "id": workspace.id,
            "name": workspace.name,
        }
        if workspace.description:
            info["description"] = workspace.description
        if workspace.predefined_profiles:
            info["predefined_profiles"] = dict(workspace.predefined_profiles)
        return info

    def create_new_workspace(
        self,
        name: str,
        description: str | None,
        *,
        organization_id: str,
    ) -> str:
        """Create a new workspace via the API."""
        try:
            with handle_client_exceptions("Failed to create workspace"):
                created = get_sdk_runtime(self).workspaces.create(
                    name=name,
                    description=description,
                    organization_id=organization_id,
                )
        except RuntimeClientException as e:
            cause = e.__cause__
            if isinstance(cause, SdkConflict):
                if cause.code == ErrorCode.REGION_REQUIRED:
                    raise OrgRegionRequired() from e
                if cause.code == ErrorCode.WORKSPACE_LIMIT_REACHED:
                    raise WorkspaceLimitReached() from e
            raise
        return created.id

    def set_organization_region(self, organization_id: str, dataplane_id: str) -> None:
        """Set the region of the organization, once. Raises on failure, for example when
        the region is already set."""
        with handle_client_exceptions("Failed to set organization region"):
            runtime = get_sdk_runtime(self)
            runtime.organizations.get(id=organization_id).set_dataplane(
                dataplane_id=dataplane_id
            )

    def _delete_token(self) -> None:
        set_global_secret(
            self.workspace_run_context,
            "auth_token",
            "",
            RuntimeConfiguration.__section__,
            reload_context=False,
        )

    def _read_refresh_token(self) -> str | None:
        """Read the refresh token from the global secrets.toml, or None if absent."""
        secrets = SecretsTomlProvider(
            settings_dir=self.workspace_run_context.global_dir
        )
        value, _ = secrets.get_value(
            "refresh_token", str, "", RuntimeConfiguration.__section__
        )
        return str(value) if value else None

    def _delete_refresh_token(self) -> None:
        """Remove the refresh token from the global secrets.toml."""
        set_global_secret(
            self.workspace_run_context,
            "refresh_token",
            "",
            RuntimeConfiguration.__section__,
            reload_context=False,
        )

    def _validate_and_decode_user_jwt(self, token: str | bytes) -> AuthInfo:
        # The SDK reads the claims; the CLI owns the type callers recover on and
        # the wording of the remedy, which names a CLI command.
        try:
            claims = decode_token(token)
        except SdkNotAuthenticated as e:
            raise RuntimeNotAuthenticated(f"Failed to decode JWT: {e}") from e
        if claims.expires_at is not None and claims.expires_at < time.time():
            raise RuntimeNotAuthenticated(
                "Your authentication token expired. Run `dlthub login` to log in again."
            )
        raw = token.decode("utf-8") if isinstance(token, bytes) else token
        return AuthInfo(
            jwt_token=raw,
            email=claims.email,
            user_id=claims.user_id,
            token_expiry=claims.expires_at,
            feature_flags=list(claims.feature_flags),
        )


def get_auth_transport(*, include_device_id: bool = False) -> AuthTransport:
    """Build a transport for the configured auth service.

    Args:
        include_device_id: Send the telemetry device ID, which the login flows
            do so a device can be recognized across attempts.

    Returns:
        A transport bound to the configured auth service.

    Raises:
        RuntimeError: No `api_base_url` in the `[runtime]` section of the dlt config.
    """
    api_base_url = active().runtime_config.api_base_url
    if not api_base_url:
        raise RuntimeError(
            "`api_base_url` is not set in the `[runtime]` section of your dlt config."
        )
    headers = {"User-Agent": USER_AGENT}
    if include_device_id:
        device_id = get_telemetry_device_id()
        if device_id:
            headers[DEVICE_ID_HEADER] = device_id
    return AuthTransport(
        normalize_api_base_url(api_base_url),
        headers=headers,
        verify_ssl=_tls_verify(),
    )


class _JwtCredentials:
    """The SDK's read of the stored user JWT, renewed against the stored grant.

    Args:
        session: Owner of the stored token and the refresh grant.
    """

    def __init__(self, session: "CliSession") -> None:
        self._session = session

    def token(self) -> str:
        """Return the JWT to send, renewing first if it is close to expiry.

        Returns:
            The bearer token, or an empty string when nothing is stored — a 401
            from the server is a better error than one invented here.
        """
        auth = self._session.auth_info
        if auth is not None and self._is_expiring():
            try:
                self._session.refresh()
            except Exception:  # noqa: BLE001, S110 -- the server's 401 explains a stale token
                pass
        auth = self._session.auth_info
        return auth.jwt_token if auth is not None else ""

    def refreshed(self) -> str | None:
        """Renew after the server rejected the token, or give up and log out.

        Returns:
            A token to retry with, or ``None`` once there is nothing left to try.
        """
        # Renewed even right after a renewal: a 401 need not mean expiry, and
        # the SDK asks at most once per request, so this cannot loop.
        if not self._session.refresh():
            self._session.logout()
            return None
        auth = self._session.auth_info
        return auth.jwt_token if auth is not None else None

    def _is_expiring(self, offset_seconds: int = 60) -> bool:
        auth = self._session.auth_info
        if auth is None or auth.token_expiry is None:
            return False
        return auth.token_expiry < time.time() + offset_seconds


class _ApiKeyCredentials:
    """An API key, which never rotates.

    Args:
        api_key: The configured key.
    """

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def token(self) -> str:
        """Return the key.

        Returns:
            The bearer token.
        """
        return self._api_key

    def refreshed(self) -> str | None:
        """Give up: there is no grant to renew an API key with.

        Returns:
            Always ``None``, which the SDK turns into ``NotAuthenticated``.
        """
        return None


def get_sdk_runtime(session: CliSession | None = None) -> Runtime[Sync]:
    """Build the SDK client, the only client that the CLI reads the runtime through.

    Args:
        session: Owner of the stored token. Built and authenticated here
            when the caller has none.

    Returns:
        A blocking SDK runtime, scoped to the connected organization when there is one.

    Raises:
        RuntimeError: No `api_base_url` in the `[runtime]` section of the dlt config.
    """
    config = active().runtime_config
    if not config.api_base_url:
        raise RuntimeError(
            "`api_base_url` is not set in the `[runtime]` section of your dlt config."
        )
    credentials: _JwtCredentials | _ApiKeyCredentials
    if config.api_key:
        credentials = _ApiKeyCredentials(config.api_key)
    else:
        if session is None:
            session = CliSession(run_context=active())
            session.authenticate()
        credentials = _JwtCredentials(session)
    return connect(
        credentials=credentials,
        base_url=normalize_api_base_url(config.api_base_url),
        # from the config, not the auth service: an API key reaches here without a login
        organization_id=config.organization_id,
        verify_ssl=_tls_verify(),
        headers={"User-Agent": USER_AGENT},
    )
