"""Koyeb-backed Unified Harness sandbox driver and activities."""

import asyncio
import gzip
import json
import math
import os
import shlex
import socket
import time
import warnings
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Annotated, Any, Literal, Protocol, Self, cast
from urllib.parse import urlsplit
from urllib.request import getproxies, proxy_bypass
from uuid import UUID

import httpx
import temporalio.activity
import temporalio.workflow
from pydantic import (
    BaseModel,
    Field,
    JsonValue,
    SecretStr,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
    model_validator,
)
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe.harness import sandbox_helpers
from mistralai.vibe.harness.runtime.agents.models import KoyebRootSandboxReference, RootSandboxReference
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import is_running_activity, sealable_activity
from mistralai.vibe.harness.runtime.hosts.workflows.heartbeat import ACTIVITY_HEARTBEAT_TIMEOUT, heartbeat_while_running
from mistralai.vibe.harness.runtime.hosts.workflows.sandbox_activities import (
    SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    require_sandbox_execute_timeout,
)
from mistralai.vibe.harness.runtime.hosts.workflows.sandbox_partial_results_publisher import (
    command_tool_result_target,
    open_partial_results,
)
from mistralai.vibe.harness.runtime.hosts.workflows.session_events import WorkflowToolResultTarget
from mistralai.vibe.harness.runtime.http import build_ssl_context
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.model import RuntimeModel
from mistralai.vibe.harness.runtime.sandbox import (
    DEFAULT_WORKSPACE,
    SANDBOX_FILES_ROOT,
    FileSource,
    JsonObject,
    ResolvedFile,
    SandboxContinuation,
    SandboxDriver,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxExecution,
    SandboxPartialResults,
    SandboxPartialResultsReader,
    SandboxProvisioningIdentity,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxResource,
    SandboxSetupScriptFailedError,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    WorkflowSandboxLostError,
    WorkflowSandboxUnavailableError,
    files_to_tar,
    resolve_file_source,
)
from mistralai.vibe.harness.runtime.session.configuration import DeclaredBashMaxTimeout
from mistralai.vibe_agents.sdk.app import preflight
from mistralai.vibe_agents.sdk.app.config import (
    DEFAULT_SESSION_LIFETIME_SECONDS,
    KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT,
    KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS,
    KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT,
    MISTRAL_CLOUD_SANDBOX_REGION,
    KoyebApiAccess,
    KoyebSandboxRuntimeSettings,
    MissingSandboxCredentialError,
    SandboxProxySettings,
)
from mistralai.vibe_agents.sdk.authoring import contracts, determinism
from mistralai.vibe_agents.sdk.authoring.errors import AgentsError
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context

from . import koyeb_secrets
from .bootstrap import (
    SandboxBootstrapError,
    SandboxBootstrapRefusedError,
    SandboxProxyBootstrapClient,
    refusal_for_temporal,
)
from .file_materialization import FileMaterialization, file_materialization_from_source
from .file_upload import extract_files_command, upload_parts, upload_prefix
from .koyeb_proxy import (
    build_github_proxy_sandbox_setup,
    build_github_proxy_token_renewal,
    build_github_proxy_token_renewal_command,
)
from .koyeb_service_pools import (
    ServicePoolClaim,
    claim_from_service_pool,
    koyeb_service_spec,
    read_claim,
)
from .managed import (
    KOYEB_DELETE_ACTIVITY_NAME,
    PROXY_SETUP_TIMEOUT_SECONDS,
    SANDBOX_BORROW_REFUSED_ERROR_TYPE,
    SANDBOX_DELETE_ATTEMPT_TIMEOUT,
    SANDBOX_DELETE_MAX_ATTEMPTS,
    ManagedSandboxBackend,
    SandboxProxyDefinition,
    SandboxProxyResource,
    SandboxProxyResult,
    is_named_for_root_session,
    managed_files_root,
    open_borrowed_managed_sandbox,
    read_file,
    refuse_other_provider_reference,
    sandbox_follows_session,
    sandbox_name,
    sandbox_ttl_seconds,
    seconds_since,
)
from .metrics import (
    NOOP_SANDBOX_METRICS,
    UNSPECIFIED_KOYEB_EXEC_OPERATION,
    KoyebApiErrorKind,
    KoyebApiOperation,
    KoyebCreatePhase,
    KoyebExecOutcome,
    KoyebExitCodeClass,
    KoyebProbeKind,
    SandboxCreateSource,
    SandboxKind,
    SandboxMetrics,
    is_cancellation,
    koyeb_sandbox_metrics,
    sandbox_create_failure_reason,
)
from .proxy_environment import bootstrap_command, mask_proxy_tokens
from .proxy_integrations import (
    GitHubProxyConfig,
    SandboxProxyIntegration,
    proxy_integrations,
)
from .proxy_lifecycle import (
    SandboxProxyIdentity,
)
from .refusal import (
    KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE,
    MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE,
    MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE,
    SANDBOX_CREATE_REFUSED_ERROR_TYPE,
    cause_chain,
)
from .socket import TIMEOUT_EXIT_CODE

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.assembly.sandbox import AgentsSdkSandbox

logger = get_logger(__name__)

_KOYEB_API_NAME_MAX_LENGTH = 64
# The Koyeb SDK derives the app name from the sandbox name as
# f"sandbox-app-{name}-{int(time.time())}", so the name we pass must leave room for
# that wrapper or the API rejects the app name as too long.
_KOYEB_SDK_APP_NAME_OVERHEAD = len("sandbox-app-") + 1 + 10
_SANDBOX_NAME_MAX_LENGTH = _KOYEB_API_NAME_MAX_LENGTH - _KOYEB_SDK_APP_NAME_OVERHEAD
# Commands run in the workspace, which an arbitrary image does not provide.
_KOYEB_ENSURE_WORKSPACE_COMMAND = f"mkdir -p {shlex.quote(DEFAULT_WORKSPACE)}"
_KOYEB_BASIC_READINESS_PROBE = ("echo ok", "ok")
_KOYEB_DOCKER_READINESS_PROBE = (
    "test -S /var/run/docker.sock && docker info >/dev/null && echo docker-ok",
    "docker-ok",
)
_KOYEB_DOCKER_DAEMON_START_COMMAND = "sudo -n start-dockerd"
# Koyeb deployment states after which the sandbox never becomes ready.
_KOYEB_FAILED_DEPLOYMENT_STATUSES = frozenset({"ERROR", "ERRORING"})
# Koyeb states of a service or app whose delete has begun: it never runs a command again.
_KOYEB_DELETED_STATUSES = frozenset({"DELETING", "DELETED"})
# Well inside the slack the execute activity keeps past a command's timeout (``SANDBOX_EXECUTE_ACTIVITY_TIMEOUT``).
_TIMED_OUT_ABSENCE_CHECK_SECONDS = 5


class _LegacyKoyebSandboxProxyDefinition(RuntimeModel):
    """Payload shape used by proxy activities scheduled before the bootstrap migration."""

    repo_whitelist: tuple[str, ...] = ()
    all_accessible_repos: bool = False
    ttl_seconds: Annotated[int, Field(gt=5 * 60)] = 3600
    github_host: str = "github.com"


# The Mistral Cloud regions known to block traffic. Elsewhere, and in every region of a self-hosted Cloud Runtime,
# the SDK refuses a network policy before any call: a region that ignored it would give the sandbox its network
# silently.
_EGRESS_POLICY_REGIONS = frozenset({MISTRAL_CLOUD_SANDBOX_REGION})


class KoyebSandboxDefinition(RuntimeModel):
    """Serializable Koyeb configuration derived from SDK-owned authoring."""

    type: Literal["koyeb"] = "koyeb"
    image: str
    instance_type: str
    region: str
    name_prefix: str
    ttl_seconds: Annotated[int, Field(ge=60)] = DEFAULT_SESSION_LIFETIME_SECONDS
    idle_timeout_seconds: Annotated[int, Field(ge=0)] = 0
    default_exec_timeout_seconds: Annotated[int, Field(ge=1)] = 30
    privileged: bool = False
    docker_daemon_enabled: bool = False
    docker_daemon_network_mode: str = "auto"
    enable_light_sleep: bool = True
    setup_script: str | None = None
    # The setup activity's deadline must outlast the script's own timeout.
    setup_script_timeout_seconds: Annotated[
        int, Field(ge=1, le=int(KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT.total_seconds()))
    ] = 300
    readiness_max_retries: Annotated[int, Field(ge=1)] = 10
    readiness_interval_seconds: Annotated[float, Field(gt=0)] = 2.0
    readiness_probe_timeout_seconds: Annotated[int, Field(ge=1)] = 5
    wait_ready_timeout_seconds: Annotated[int, Field(ge=1)] = 300
    enable_mesh: bool = False
    egress: contracts.EgressPolicy = contracts.EgressPolicy()
    pre_provisioned_sandbox_id: str | None = None
    proxy: SandboxProxyDefinition | None = None
    # Left out of a definition that sets neither, so a worker that does not know them still reads it.
    entrypoint: tuple[str, ...] | None = Field(default=None, exclude_if=lambda value: value is None)
    cmd: tuple[str, ...] | None = Field(default=None, exclude_if=lambda value: value is None)
    limit_runtime_memory: bool = Field(default=False, exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def _validate_egress_region(self) -> Self:
        if self.egress.mode == "allow_all":
            return self
        if KoyebSandboxRuntimeSettings().is_self_hosted():
            raise ValueError(
                f"This network policy is not supported in region {self.region!r} of a self-hosted Cloud Runtime. "
                "Pass network=Network.all()."
            )
        if self.region in _EGRESS_POLICY_REGIONS:
            return self
        supported = ", ".join(sorted(_EGRESS_POLICY_REGIONS))
        raise ValueError(
            f"This network policy is not supported in region {self.region!r}; it is supported "
            f"only in {supported}. Pass network=Network.all() or a supported region."
        )

    @classmethod
    def from_authored(cls, authored: contracts.MistralSandbox, *, proxy: bool = True) -> "KoyebSandboxDefinition":
        """The definition of ``authored``, with its Sandbox Proxy integrations unless ``proxy`` is ``False``."""
        proxy_definition = (
            SandboxProxyDefinition(
                integrations=proxy_integrations(
                    authored.header_bindings, authored._session_git_access, authored.secret_origins
                )
            )
            if proxy and authored._serves_sandbox_proxy
            else None
        )
        return cls(
            image=authored.image,
            instance_type=authored.instance_type,
            region=authored.region,
            name_prefix=authored.name_prefix,
            ttl_seconds=authored.ttl_seconds,
            idle_timeout_seconds=authored.idle_timeout_seconds,
            default_exec_timeout_seconds=authored.default_exec_timeout_seconds,
            privileged=authored.privileged,
            docker_daemon_enabled=authored.docker_daemon_enabled,
            docker_daemon_network_mode=authored.docker_daemon_network_mode,
            enable_light_sleep=authored.enable_light_sleep,
            setup_script=authored.setup_script,
            setup_script_timeout_seconds=authored.setup_script_timeout_seconds,
            readiness_max_retries=authored.readiness_max_retries,
            readiness_interval_seconds=authored.readiness_interval_seconds,
            readiness_probe_timeout_seconds=authored.readiness_probe_timeout_seconds,
            wait_ready_timeout_seconds=authored.wait_ready_timeout_seconds,
            enable_mesh=authored.enable_mesh,
            egress=authored.egress_policy,
            pre_provisioned_sandbox_id=authored.pre_provisioned_sandbox_id,
            proxy=proxy_definition,
            entrypoint=authored._entrypoint,
            cmd=authored._cmd,
            limit_runtime_memory=authored._limit_runtime_memory,
        )


class KoyebSandboxDriver(SandboxDriver, SandboxPartialResultsReader):
    reads_partial_results: Literal[True] = True

    def __init__(
        self,
        authored: contracts.MistralSandbox | KoyebSandboxDefinition,
        restored_state: JsonObject | None,
        *,
        proxy_identity: SandboxProxyIdentity | None = None,
        metrics: SandboxMetrics = NOOP_SANDBOX_METRICS,
        delete_at_unix_seconds: float | None = None,
    ) -> None:
        self._metrics = metrics
        self._definition = (
            authored if isinstance(authored, KoyebSandboxDefinition) else KoyebSandboxDefinition.from_authored(authored)
        )
        # When set, every sandbox this driver creates, a replacement included, ends at this time
        # instead of a fixed lifetime after its creation.
        self._delete_at_unix_seconds = delete_at_unix_seconds
        self._state = dict(restored_state or {})
        self._proxy_identity = proxy_identity
        self._proxy: SandboxProxyResource | None = None
        self._claimed = False

    @property
    def workspace(self) -> str:
        return DEFAULT_WORKSPACE

    @property
    def exists(self) -> bool:
        # A Hook's connection attaches to the session's sandbox only once it exists.
        return True

    @property
    def state(self) -> JsonObject:
        return dict(self._state)

    def root_reference(self) -> RootSandboxReference:
        """Name the created environment a child Session may borrow, never its credentials."""

        sandbox_id = self._state.get("sandbox_id")
        service_id = self._state.get("service_id")
        if not isinstance(sandbox_id, str) or not isinstance(service_id, str):
            raise RuntimeError("Created MistralSandbox has no sandbox or service identity")
        claim_id = self._state.get("claim_id")
        return KoyebRootSandboxReference(
            sandbox_id=sandbox_id,
            service_id=UUID(service_id),
            workdir=self.workspace,
            claim_id=claim_id if isinstance(claim_id, str) else None,
        )

    async def confirm_present(self) -> None:
        """Before lending: ask Koyeb's control plane whether the sandbox is gone; only a confirmed absence raises."""

        service_id = self._state.get("service_id")
        if not isinstance(service_id, str):
            return
        app_id = self._state.get("app_id")
        api_host = self._state.get("api_host")
        await _koyeb_confirm_present(
            KoyebPresenceRequest(
                service_id=service_id,
                app_id=app_id if isinstance(app_id, str) else None,
                api_host=api_host if isinstance(api_host, str) else None,
            )
        )

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        """Create the physical sandbox, or reattach to the one in restored state.

        Proxy configuration and ``setup_script`` are separate provisioning steps
        (``configure_new_proxy`` and ``run_setup_script``), so the resource orders and
        reports them.
        """

        if self._state.get("sandbox_id") is not None:
            await self.attach()
            return
        requested_at = determinism.now().timestamp()
        ttl_seconds = sandbox_ttl_seconds(self._definition.ttl_seconds, self._delete_at_unix_seconds, requested_at)
        try:
            result = await _koyeb_create_v2(
                KoyebCreateRequest(
                    # Sandbox creation does not use proxy configuration. Keeping it out of this
                    # durable payload lets old and new workers process the same create activity
                    # while proxy configuration models evolve independently.
                    definition=self._definition.model_copy(
                        update={"proxy": None, "setup_script": None, "ttl_seconds": ttl_seconds}
                    ),
                    name=_koyeb_sandbox_name(self._definition.name_prefix, identity),
                )
            )
        except Exception as error:
            if not is_cancellation(error):
                self._metrics.record_sandbox_create(
                    sandbox="mistral",
                    source="unknown",
                    outcome="failure",
                    reason=sandbox_create_failure_reason(error),
                    replacement=identity.generation > 1,
                    duration_seconds=seconds_since(requested_at),
                )
            raise
        self._metrics.record_sandbox_create(
            sandbox="mistral",
            source=result.source or ("pool" if result.claimed else "fresh"),
            outcome="success",
            reason="none",
            replacement=identity.generation > 1,
            duration_seconds=seconds_since(requested_at),
        )
        self._state = {**result.state, "lease_deadline": requested_at + ttl_seconds}
        self._claimed = result.claimed

    async def attach(self) -> None:
        """Reconnect to the sandbox named in restored state; never creates one."""

        if self._state.get("sandbox_id") is None:
            raise RuntimeError("MistralSandbox has no restored state to attach to")
        await self._open_proxy(configure=False)

    async def configure_new_proxy(self) -> None:
        """Recipe step: configure the Sandbox Proxy on a sandbox this driver just created."""

        await self._open_proxy(configure=True)

    async def run_setup_script(self) -> None:
        """Recipe step: run ``setup_script`` on a new sandbox; a claimed pool sandbox already ran it."""

        script = self._definition.setup_script
        if not script or self._claimed:
            return
        await _koyeb_run_setup_script(
            KoyebSetupScriptRequest(
                state=self._state,
                script=script,
                timeout_seconds=self._definition.setup_script_timeout_seconds,
            )
        )

    async def delete(self) -> None:
        sandbox_id = self._state.get("sandbox_id")
        if not isinstance(sandbox_id, str):
            return
        await _koyeb_delete(KoyebDeleteRequest(state=self._state))
        self._state = {}

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        started_at = determinism.now().timestamp()
        try:
            result = await self._execute(request)
        except Exception as error:
            if not is_cancellation(error):
                self._metrics.record_sandbox_exec(
                    sandbox="mistral", outcome="error", duration_seconds=seconds_since(started_at)
                )
            raise
        self._metrics.record_sandbox_exec(
            sandbox="mistral",
            outcome="success" if result.exit_code == 0 else "nonzero_exit",
            duration_seconds=seconds_since(started_at),
        )
        return result

    async def _execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        command = request.command
        if request.operation_name != "sandbox_proxy":
            await self.ensure_proxy_credentials()
            if self._proxy is not None:
                command = self._proxy.prepare_command(command)
        execute = _koyeb_execute_once if request.retry_mode == "at_most_once" else _koyeb_execute
        return await execute(
            KoyebExecuteRequest(
                state=self._state,
                command=command,
                cwd=request.cwd,
                timeout_seconds=require_sandbox_execute_timeout(
                    request.timeout_seconds or self._definition.default_exec_timeout_seconds
                ),
                env=request.env,
                operation=request.operation_name,
                partial_results=command_tool_result_target(),
            )
        )

    async def ensure_proxy_credentials(self) -> None:
        if self._proxy is not None:
            await self._proxy.renew_if_needed()

    async def configure_proxy(
        self,
        integration: SandboxProxyIntegration,
    ) -> int:
        if not _use_sandbox_proxy_bootstrap_activity():
            result = await _koyeb_configure_proxy(
                KoyebProxyRequest(
                    operation="configure",
                    state=self._state,
                    definition=_legacy_proxy_definition(integration),
                    identity=self._require_proxy_identity(),
                    now=_epoch_seconds(),
                )
            )
            return result.expires_at
        result = await _koyeb_configure_proxy_v2(
            KoyebBootstrapProxyRequest(
                operation="setup",
                state=self._state,
                integration=integration,
            )
        )
        return result.expires_at

    async def renew_proxy(
        self,
        integration: SandboxProxyIntegration,
    ) -> int:
        if not _use_sandbox_proxy_bootstrap_activity():
            result = await _koyeb_configure_proxy(
                KoyebProxyRequest(
                    operation="renew",
                    state=self._state,
                    definition=_legacy_proxy_definition(integration),
                    identity=self._require_proxy_identity(),
                    now=_epoch_seconds(),
                )
            )
            return result.expires_at
        result = await _koyeb_configure_proxy_v2(
            KoyebBootstrapProxyRequest(
                operation="renewal",
                state=self._state,
                integration=integration,
            )
        )
        return result.expires_at

    def _require_proxy_identity(self) -> SandboxProxyIdentity:
        if self._proxy_identity is None:
            raise RuntimeError(
                "MistralSandbox(header_bindings=...) requires a caller identity to scope the legacy proxy token"
            )
        return self._proxy_identity

    @property
    def files_root(self) -> str:
        return SANDBOX_FILES_ROOT

    def resolve_files_root(self, namespace: str) -> str:
        return managed_files_root(namespace)

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        if not isinstance(self._state.get("sandbox_id"), str):
            raise RuntimeError("MistralSandbox is not created")
        root = self.resolve_files_root(request.root)
        result = await _koyeb_write_files(
            KoyebWriteFilesRequest(state=self._state, root=root, source=request.source, replace=request.replace)
        )
        return SandboxWriteFilesResult(root=result.root, source_result=result.source_result)

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        return await read_file(
            self.execute,
            request,
            workspace=self.workspace,
            timeout_seconds=self._definition.default_exec_timeout_seconds,
            provider="Mistral",
        )

    async def _open_proxy(self, *, configure: bool) -> None:
        definition = self._definition.proxy
        if definition is None:
            return
        if not _use_sandbox_proxy_bootstrap_activity():
            for integration in definition.integrations:
                if not isinstance(integration, GitHubProxyConfig):
                    raise SandboxBootstrapError(
                        f"Sandbox Proxy {integration.type} requires authenticated bootstrap API access"
                    )
            if not sandbox_proxy_is_configured():
                warnings.warn(
                    "MistralSandbox(header_bindings=...) is set but no sandbox-proxy config is "
                    "present in the environment, so Sandbox Proxy traffic will not be configured.",
                    stacklevel=3,
                )
                return
            self._require_proxy_identity()
        self._proxy = SandboxProxyResource(definition, self, now=lambda: _epoch_seconds())
        if configure:
            await self._proxy.configure()
        else:
            self._proxy.attach_existing_sandbox()


async def open_borrowed_koyeb_sandbox(
    reference: RootSandboxReference,
    authored: contracts.Sandbox,
    host: "AgentsSdkSandbox",
    *,
    execution: SandboxExecution,
    root_session_id: UUID,
    restored: SandboxContinuation | None,
    bash_max_timeout: DeclaredBashMaxTimeout,
) -> SandboxResource:
    """Open a child Session on its root's Koyeb Sandbox through the root's open path.

    The child gets the same driver, Sandbox Proxy and command preparation as the
    root, from the same authored binding. Only ownership differs: the child never
    runs the Sandbox's lifecycle hooks and never deletes it. A first open looks the
    Sandbox up once by its service identity and refuses a Sandbox its root did not
    provision; a continued child reopens from its own carried state, like a continued
    root, since only an attach that passed that check produced it.
    """
    if not isinstance(reference, KoyebRootSandboxReference):
        refuse_other_provider_reference("Mistral")

    async def attach() -> JsonObject:
        attached = await _koyeb_attach(
            KoyebAttachRequest(
                service_id=str(reference.service_id),
                root_session_id=root_session_id,
                claim_id=reference.claim_id,
                # From the worker's own binding, never from the child's start input.
                pre_provisioned_service_id=authored.pre_provisioned_sandbox_id
                if isinstance(authored, contracts.MistralSandbox)
                else None,
            )
        )
        return attached.state

    return await open_borrowed_managed_sandbox(
        authored,
        host,
        execution=execution,
        restored=restored,
        bash_max_timeout=bash_max_timeout,
        attach=attach,
        provider="Mistral",
    )


class KoyebAttachRequest(RuntimeModel):
    """A child's request to borrow a root's Sandbox. Its start input names the Sandbox, so nothing here is trusted
    until the attach checks it against what Koyeb reports for the service."""

    service_id: str = Field(min_length=1)
    root_session_id: UUID
    pre_provisioned_service_id: str | None = None
    # Omitted when unset, so an older worker still reads the request of a root that did not claim.
    claim_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class KoyebCreateRequest(RuntimeModel):
    definition: KoyebSandboxDefinition
    name: str


class KoyebCreateResult(RuntimeModel):
    state: JsonObject


class KoyebCreateV2Result(RuntimeModel):
    state: JsonObject
    claimed: bool = False
    """Whether the sandbox came from the pre-provisioned pool rather than a new deployment."""
    # Set only for a service pool claim, so an older Workflow still reads every other result.
    source: SandboxCreateSource | None = Field(default=None, exclude_if=lambda value: value is None)


class KoyebSetupScriptRequest(RuntimeModel):
    state: JsonObject
    script: str
    timeout_seconds: Annotated[int, Field(ge=1)]


class KoyebExecuteRequest(RuntimeModel):
    state: JsonObject
    command: str
    cwd: str
    timeout_seconds: Annotated[int, Field(ge=1)]
    env: dict[str, str] = Field(default_factory=dict)
    operation: str = UNSPECIFIED_KOYEB_EXEC_OPERATION
    partial_results: WorkflowToolResultTarget | None = Field(default=None, exclude_if=lambda target: target is None)


class KoyebWriteFilesRequest(RuntimeModel):
    state: JsonObject
    root: str
    source: FileSource
    replace: bool = False


class KoyebWriteFilesResult(RuntimeModel):
    root: str
    source_result: JsonValue = None


class KoyebDeleteRequest(RuntimeModel):
    state: JsonObject


class KoyebPresenceRequest(RuntimeModel):
    """Only the identities the presence check reads: never the sandbox's URL or credentials."""

    service_id: str
    app_id: str | None = None
    api_host: str | None = None


class KoyebProxyRequest(RuntimeModel):
    """Persisted request contract for the original proxy activity."""

    operation: Literal["configure", "renew"]
    state: JsonObject
    definition: _LegacyKoyebSandboxProxyDefinition
    identity: SandboxProxyIdentity
    now: int


class KoyebBootstrapProxyRequest(RuntimeModel):
    operation: Literal["setup", "renewal"]
    state: JsonObject
    integration: SandboxProxyIntegration


class _KoyebExecution(Protocol):
    exit_code: int | None
    duration: object | None
    stdout: str | None
    stderr: str | None


@dataclass
class _CollectedExecution:
    """A command's result with the output its streaming callbacks collected."""

    exit_code: int | None
    duration: object | None
    stdout: str | None
    stderr: str | None
    # Stopped at its timeout: Koyeb measured no duration.
    timed_out: bool = False


def _execution_output(result: _KoyebExecution) -> str:
    if isinstance(result, _CollectedExecution) and result.timed_out:
        # Its note always fills stderr: what the command printed, often on stdout, comes first.
        printed = (part.strip() for part in (result.stdout or "", result.stderr or ""))
        return mask_proxy_tokens("\n".join(part for part in printed if part))
    return mask_proxy_tokens((result.stderr or "").strip() or (result.stdout or "").strip() or "<empty output>")


def _setup_script_error(result: _KoyebExecution) -> SandboxSetupScriptFailedError:
    return SandboxSetupScriptFailedError.from_output("MistralSandbox", result.exit_code, _execution_output(result))


class _KoyebFilesystem(Protocol):
    async def write_file(self, path: str, content: str | bytes, encoding: str = "utf-8") -> None: ...


class _KoyebSandbox(Protocol):
    sandbox_id: str
    app_id: str
    service_id: str
    name: str | None
    sandbox_secret: str | None
    _sandbox_url: tuple[str, str | None] | None

    async def exec(self, command: str, **kwargs: object) -> _KoyebExecution: ...

    async def delete(self) -> None: ...

    @property
    def filesystem(self) -> _KoyebFilesystem: ...

    async def update_lifecycle(self, *, delete_after_delay: int) -> None: ...


def _legacy_proxy_definition(integration: SandboxProxyIntegration) -> _LegacyKoyebSandboxProxyDefinition:
    if not isinstance(integration, GitHubProxyConfig):
        raise SandboxBootstrapError("The legacy Sandbox Proxy activity supports only GitHub")
    return _LegacyKoyebSandboxProxyDefinition(
        repo_whitelist=integration.repo_whitelist,
        all_accessible_repos=integration.all_accessible_repos,
        ttl_seconds=integration.ttl_seconds,
        github_host=integration.host,
    )


def _use_sandbox_proxy_bootstrap_activity() -> bool:
    if not temporalio.workflow.in_workflow():
        return True
    context = retrieve_context()
    return context is None or bool(context.on_behalf_of)


def sandbox_proxy_is_configured() -> bool:
    return SandboxProxySettings().url is not None


def _koyeb_docker_daemon_start_command(definition: KoyebSandboxDefinition) -> str:
    return f"{_KOYEB_DOCKER_DAEMON_START_COMMAND} {shlex.quote(definition.docker_daemon_network_mode)}"


async def _ensure_koyeb_workspace(sandbox: _KoyebSandbox, definition: KoyebSandboxDefinition) -> None:
    result = await sandbox.exec(
        _KOYEB_ENSURE_WORKSPACE_COMMAND,
        timeout=definition.readiness_probe_timeout_seconds,
    )
    if result.exit_code != 0:
        raise RuntimeError(f"MistralSandbox workspace setup failed: {_execution_output(result)}")


async def _wait_until_koyeb_sandbox_ready(
    sandbox: _KoyebSandbox,
    definition: KoyebSandboxDefinition,
    *,
    include_docker_probe: bool,
) -> None:
    probes: list[tuple[str, str]] = [_KOYEB_BASIC_READINESS_PROBE]
    if include_docker_probe:
        probes.append(_KOYEB_DOCKER_READINESS_PROBE)
    probe_kind: KoyebProbeKind = "docker" if include_docker_probe else "basic"
    started_at = time.monotonic()

    try:
        for attempt in range(1, definition.readiness_max_retries + 1):
            for command, expected_output in probes:
                result = await sandbox.exec(command, timeout=definition.readiness_probe_timeout_seconds)
                if result.exit_code == 0 and (result.stdout or "").strip() == expected_output:
                    continue
                break
            else:
                koyeb_sandbox_metrics().record_readiness(
                    outcome="ready", probe_kind=probe_kind, duration_seconds=time.monotonic() - started_at
                )
                return

            if attempt < definition.readiness_max_retries:
                await asyncio.sleep(definition.readiness_interval_seconds)
    except Exception:
        koyeb_sandbox_metrics().record_readiness(
            outcome="exhausted", probe_kind=probe_kind, duration_seconds=time.monotonic() - started_at
        )
        raise

    koyeb_sandbox_metrics().record_readiness(
        outcome="exhausted", probe_kind=probe_kind, duration_seconds=time.monotonic() - started_at
    )
    probe_name = "Docker readiness" if include_docker_probe else "MistralSandbox readiness"
    raise RuntimeError(f"{probe_name} probe failed")


def _koyeb_sandbox_state(sandbox: _KoyebSandbox, access: KoyebApiAccess) -> JsonObject:
    """Durable sandbox state. It enters Workflow history, so it never holds the sandbox secret.

    The secret plus the sandbox URL is enough to run commands in the sandbox, and any workspace
    member can read a Session's history. Workers look the secret up from Koyeb instead.

    The API host is kept so the sandbox stays on the backend that created it, whatever credential
    the worker holds later.
    """
    koyeb_secrets.put(sandbox)
    return {
        "sandbox_id": sandbox.sandbox_id,
        "app_id": sandbox.app_id,
        "service_id": sandbox.service_id,
        "sandbox_url": list(sandbox._sandbox_url) if sandbox._sandbox_url is not None else None,
        "api_host": access.host,
    }


async def _koyeb_sandbox_secret(service_id: str, access: KoyebApiAccess) -> SecretStr:
    cached = koyeb_secrets.get(service_id)
    if cached is not None:
        return cached
    AsyncSandbox = _require_koyeb_sdk()
    try:
        sandbox = cast(
            _KoyebSandbox,
            await AsyncSandbox.get_from_id(id=service_id, api_token=access.token, host=access.host),
        )
    except Exception as error:
        if _is_confirmed_koyeb_sandbox_absence(error):
            raise WorkflowSandboxLostError("MistralSandbox no longer exists") from error
        raise
    return koyeb_secrets.put(sandbox)


def _is_confirmed_koyeb_sandbox_absence(error: BaseException) -> bool:
    """Whether a Koyeb control-plane cause proves that the Sandbox is absent."""

    try:
        from koyeb.api_async.exceptions import NotFoundException  # type: ignore[import-untyped]  # noqa: PLC0415
    except ImportError:
        return False

    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if (
            isinstance(current, NotFoundException)
            and current.status == 404
            and _koyeb_provider_error_code(current) == "not_found"
        ):
            return True
        # Only explicit causes: the Koyeb SDK chains its typed 404 with `from`.
        current = current.__cause__
    return False


def _koyeb_provider_error_code(error: BaseException) -> str | None:
    data = getattr(error, "data", None)
    if isinstance(data, Mapping):
        code = data.get("code")
    else:
        code = getattr(data, "code", None)
    if isinstance(code, str):
        return code

    body = getattr(error, "body", None)
    if not isinstance(body, str):
        return None
    try:
        decoded = json.loads(body)
    except (TypeError, ValueError):
        return None
    if not isinstance(decoded, dict):
        return None
    code = decoded.get("code")
    return code if isinstance(code, str) else None


async def _confirm_koyeb_sandbox_absence(state: JsonObject) -> bool:
    """Confirm one failed data-plane operation through Koyeb's control plane.

    A sandbox whose delete has begun still exists for a while, and its executor answers 503
    until it is gone: a subagent that cleans up in its root's sandbox while the root deletes
    it would otherwise fail its cleanup with a retryable error, again and again. So a service
    or app that is deleting, deleted or not found counts as absent.
    """

    service_id = state.get("service_id")
    if not isinstance(service_id, str):
        return False
    api_host = state.get("api_host")
    try:
        access = KoyebSandboxRuntimeSettings().api_access(host=api_host if isinstance(api_host, str) else None)
    except Exception:
        return False
    # Deleting an SDK-created sandbox deletes its whole app, so the app may read deleting first.
    resources = [("service", f"/v1/services/{service_id}")]
    app_id = state.get("app_id")
    if isinstance(app_id, str):
        resources.append(("app", f"/v1/apps/{app_id}"))
    async with httpx.AsyncClient(timeout=10.0, verify=build_ssl_context()) as client:
        for kind, path in resources:
            try:
                response = await client.get(f"{access.host}{path}", headers={"Authorization": f"Bearer {access.token}"})
                body = response.json()
                # Koyeb answers a typed not_found once the delete has finished.
                if response.status_code == 404 and body.get("code") == "not_found":
                    return True
                if response.is_success and body.get(kind, {}).get("status") in _KOYEB_DELETED_STATUSES:
                    return True
            except (httpx.HTTPError, AttributeError, ValueError):
                # The next resource can still show the delete.
                continue
    return False


def _koyeb_delete_after_delay(
    ttl_seconds: int,
    created_at_epoch_seconds: float | None,
) -> int:
    if created_at_epoch_seconds is None:
        return ttl_seconds
    return max(0, math.ceil(time.time() - created_at_epoch_seconds)) + ttl_seconds


async def _koyeb_service_created_at_epoch_seconds(
    service_id: str,
    access: KoyebApiAccess,
) -> float | None:
    service = await _koyeb_service(service_id, access)
    return None if service is None or service.created_at is None else service.created_at.timestamp()


async def _koyeb_service(service_id: str, access: KoyebApiAccess) -> "_KoyebService | None":
    try:
        async with httpx.AsyncClient(timeout=10.0, verify=build_ssl_context()) as client:
            response = await client.get(
                f"{access.host}/v1/services/{service_id}",
                headers={"Authorization": f"Bearer {access.token}"},
            )
            response.raise_for_status()
    except httpx.HTTPError:
        return None

    try:
        return _KoyebServiceReply.model_validate(response.json()).service
    except ValueError:
        return None


class _KoyebService(BaseModel):
    """The creation time and status of a Koyeb `GET /v1/services/{id}` service."""

    created_at: datetime | None = None
    status: str | None = None


class _KoyebServiceReply(BaseModel):
    service: _KoyebService = Field(default_factory=_KoyebService)


class _KoyebServiceDeployment(BaseModel):
    """The latest deployment of a Koyeb `GET /v1/services/{id}` service."""

    latest_deployment_id: str | None = None


class _KoyebServiceDeploymentReply(BaseModel):
    service: _KoyebServiceDeployment = Field(default_factory=_KoyebServiceDeployment)


class _KoyebSandboxMetadata(BaseModel):
    public_url: str | None = None


class _KoyebDeploymentMetadata(BaseModel):
    sandbox: _KoyebSandboxMetadata | None = None


class _KoyebDeployment(BaseModel):
    """The fields of a Koyeb `GET /v1/deployments/{id}` deployment that tell why it failed and where its gateway is."""

    status: str | None = None
    messages: list[str] = Field(default_factory=list)
    metadata: _KoyebDeploymentMetadata | None = None


async def _koyeb_latest_deployment(service_id: str, access: KoyebApiAccess) -> _KoyebDeployment | None:
    """The service's latest deployment, or None when the API does not describe one."""
    try:
        async with httpx.AsyncClient(timeout=10.0, verify=build_ssl_context()) as client:
            headers = {"Authorization": f"Bearer {access.token}"}
            service = await client.get(f"{access.host}/v1/services/{service_id}", headers=headers)
            service.raise_for_status()
            deployment_id = _KoyebServiceDeploymentReply.model_validate(service.json()).service.latest_deployment_id
            if deployment_id is None:
                return None
            response = await client.get(f"{access.host}/v1/deployments/{deployment_id}", headers=headers)
            response.raise_for_status()
            return _KoyebDeployment.model_validate(response.json().get("deployment"))
    except (httpx.HTTPError, AttributeError, ValueError):
        return None


async def _raise_if_koyeb_deployment_failed(
    service_id: str, image: str, access: KoyebApiAccess, *, registry_secret: str | None
) -> None:
    """Stop sandbox creation for good when Koyeb reports that the deployment failed.

    Another attempt would create a new sandbox from the same image with the same token and fail
    the same way, so the error is not retryable and carries Koyeb's own reason.
    """
    deployment = await _koyeb_latest_deployment(service_id, access)
    if deployment is None or deployment.status not in _KOYEB_FAILED_DEPLOYMENT_STATUSES:
        return
    reason = "; ".join(deployment.messages) or "no reason given"
    message = f"The sandbox deployment failed with status {deployment.status}: {reason}."
    if registry_secret is None:
        message += (
            f" If the sandbox could not pull {image}, make the image public or set "
            "AGENTS_SDK_MISTRAL_SANDBOX_REGISTRY_SECRET to a registry secret that can pull it."
        )
    raise ApplicationError(
        message,
        type=KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE,
        non_retryable=True,
    )


async def _raise_if_sandbox_gateway_unresolvable(
    service_id: str, access: KoyebApiAccess, settings: KoyebSandboxRuntimeSettings
) -> None:
    """Stop sandbox creation for good when this process cannot resolve the sandbox gateway's host.

    A self-hosted Cloud Runtime may hand out a gateway that only its cluster resolves, such as
    `http://sandbox-gateway`. koyeb-sdk's `wait_ready` would poll it until its timeout, on every attempt.
    """
    # The Mistral-operated cloud hands out public gateways: it pays no extra call.
    if not settings.is_self_hosted():
        return
    # koyeb-sdk sends sandbox calls to the variable when set, else to the deployment's gateway.
    gateway_url = os.environ.get(_KOYEB_SANDBOX_GATEWAY_ENV)
    if not gateway_url:
        deployment = await _koyeb_latest_deployment(service_id, access)
        if deployment is None or deployment.metadata is None or deployment.metadata.sandbox is None:
            return
        gateway_url = deployment.metadata.sandbox.public_url or ""
    try:
        parts = urlsplit(gateway_url)
        host = parts.hostname
        if not host:
            return
        # koyeb-sdk's httpx client sends the gateway through the proxy of its scheme (or `all`), which may resolve
        # what this host cannot.
        proxies = getproxies()
        if (proxies.get(parts.scheme) or proxies.get("all")) and not proxy_bypass(host):
            return
        await asyncio.get_running_loop().getaddrinfo(host, None)
    except ValueError:
        # A malformed URL or host name: the readiness wait judges it, as before this check.
        return
    except socket.gaierror as error:
        # Only "no such name" is final: any other lookup failure may pass on the next poll.
        # shortcut: copies koyeb-sdk's gateway and proxy choice and checks DNS only, so a name that resolves but
        # does not route still waits for the ready timeout; move the check into koyeb-sdk's wait_ready once it
        # reports an unreachable gateway, and keep only this message here.
        if error.errno != socket.EAI_NONAME:
            return
        raise ApplicationError(
            f"MistralSandbox cannot reach its sandbox gateway {gateway_url}: {host} does not resolve where this "
            "agent runs. A self-hosted install may serve its default gateway only inside its cluster. Set "
            "AGENTS_SDK_MISTRAL_SANDBOX_GATEWAY_URL in the agent's environment to the install's public sandbox "
            "gateway, such as https://sandboxes.<domain>, then restart the agent.",
            type=SANDBOX_CREATE_REFUSED_ERROR_TYPE,
            non_retryable=True,
        ) from error


class _KoyebInstanceTypeUsage(BaseModel):
    instance_type: str = ""
    used: int = 0
    limit: int = 0


class _KoyebQuotaUsage(BaseModel):
    """The fields of a Koyeb `GET /v1/quotas/organizations/{id}/usage` reply that a new sandbox counts against."""

    apps_used: int = 0
    apps_limit: int = 0
    services_used: int = 0
    services_limit: int = 0
    memory_mb_used: int = 0
    memory_mb_limit: int = 0
    instances_by_type: list[_KoyebInstanceTypeUsage] = Field(default_factory=list)

    def exhausted(self, instance_type: str, requested_memory_mb: int | None) -> list[str]:
        counts = [
            ("apps", self.apps_used, self.apps_limit),
            ("services", self.services_used, self.services_limit),
            *(
                (f"{usage.instance_type} instances", usage.used, usage.limit)
                for usage in self.instances_by_type
                if usage.instance_type == instance_type
            ),
        ]
        # A missing or zero limit says nothing about the organization's quota.
        exhausted = [f"{name} ({used} of {limit} used)" for name, used, limit in counts if 0 < limit <= used]
        # Memory runs out before it is fully used: a sandbox needs room for its whole instance. Without
        # the instance's size, only a full memory quota shows that it cannot fit.
        if 0 < self.memory_mb_limit < self.memory_mb_used + (requested_memory_mb or 1):
            needs = f", the sandbox needs {requested_memory_mb} MB" if requested_memory_mb else ""
            exhausted.append(f"memory ({self.memory_mb_used} of {self.memory_mb_limit} MB used{needs})")
        return exhausted


# Koyeb counts memory quota in decimal units: a "1GB" instance uses 1000 MB of it.
_KOYEB_CATALOG_MB_PER_UNIT = {"MB": 1, "GB": 1000}


class _KoyebCatalogInstance(BaseModel):
    """The field of a Koyeb `GET /v1/catalog/instances/{id}` instance that sizes its memory quota use."""

    memory: str

    def memory_mb(self) -> int | None:
        """The memory in MB, from the catalog's whole-number "512MB" or "2GB" form."""
        number, unit = self.memory[:-2], self.memory[-2:]
        if not number.isdigit() or unit not in _KOYEB_CATALOG_MB_PER_UNIT:
            return None
        return int(number) * _KOYEB_CATALOG_MB_PER_UNIT[unit]


async def _koyeb_instance_memory_mb(
    client: httpx.AsyncClient, access: KoyebApiAccess, headers: dict[str, str], instance_type: str
) -> int | None:
    try:
        response = await client.get(f"{access.host}/v1/catalog/instances/{instance_type}", headers=headers)
        response.raise_for_status()
        return _KoyebCatalogInstance.model_validate(response.json().get("instance")).memory_mb()
    except (httpx.HTTPError, AttributeError, ValueError):
        return None


def _koyeb_api_refusal_status(error: BaseException) -> int | None:
    """The 4xx status of a Koyeb API refusal, raised directly or wrapped in koyeb-sdk's SandboxError."""
    for candidate in (error, error.__cause__):
        status = getattr(candidate, "status", None)
        if isinstance(status, int) and 400 <= status < 500:
            return status
    return None


def _is_koyeb_api_refusal(error: BaseException) -> bool:
    """Whether the Koyeb API refused a request, as raised directly or wrapped in koyeb-sdk's SandboxError."""
    return _koyeb_api_refusal_status(error) is not None


def _koyeb_api_access(settings: KoyebSandboxRuntimeSettings, host: str | None = None) -> KoyebApiAccess:
    """`settings.api_access(host)`; a missing credential fails the activity for good.

    Every retry reads the same environment, so a retry only delays the error.
    """
    try:
        return settings.api_access(host)
    except MissingSandboxCredentialError as error:
        raise ApplicationError(str(error), type=MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE, non_retryable=True) from error


def _raise_if_koyeb_access_denied(
    error: BaseException,
    access: KoyebApiAccess,
    settings: KoyebSandboxRuntimeSettings,
) -> None:
    """Stop sandbox creation for good when the credential may not create sandboxes.

    Another attempt sends the same credential and is refused the same way. Mistral Cloud refuses a
    Mistral identity without sandbox access with a bare 403, so the error names the role it lacks.
    """
    status = _koyeb_api_refusal_status(error)
    if status not in (401, 403):
        return
    if access.host == settings.cloud_api_host:
        message = (
            f"Mistral Cloud refused to create the sandbox (HTTP {status}): the Mistral identity this process "
            "uses (MISTRAL_API_KEY, or the worker's service account) does not have access to Mistral Cloud "
            "sandboxes. Give it the cloud_user role, then start the session again."
        )
    else:
        message = (
            f"The sandbox API refused to create the sandbox (HTTP {status}): the sandbox API token "
            "(AGENTS_SDK_KOYEB_SANDBOX_API_TOKEN, KOYEB_API_TOKEN or KOYEB_API_KEY) is invalid or may not create "
            "sandboxes. Remove the deprecated token and use a Mistral identity with the cloud_user role, "
            "then start the session again."
        )
    raise ApplicationError(message, type=MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE, non_retryable=True)


def _raise_if_no_koyeb_api(
    error: BaseException,
    access: KoyebApiAccess,
    settings: KoyebSandboxRuntimeSettings,
) -> None:
    """Stop sandbox creation for good when no Koyeb API answers at the configured host.

    The Koyeb API answers a 404 with an error body that koyeb-sdk parses. A 404 whose body it cannot
    parse comes from a gateway with no route to that API, such as a self-hosted install without its
    Cloud API, and every retry gets it again.
    """
    if not any(
        getattr(candidate, "status", None) == 404 and getattr(candidate, "data", ...) is None
        for candidate in cause_chain(error)
    ):
        return
    if access.host == settings.cloud_api_host:
        fix = "Set AGENTS_SDK_MISTRAL_CLOUD_API_URL to the URL of the Mistral Cloud API"
    else:
        fix = "Set AGENTS_SDK_MISTRAL_SANDBOX_API_HOST to the URL of the sandbox API"
    raise ApplicationError(
        f"No sandbox API answers at {access.host}: creating the sandbox got HTTP 404 from that host. "
        f"{fix}, then start the session again.",
        type=SANDBOX_CREATE_REFUSED_ERROR_TYPE,
        non_retryable=True,
    )


async def _raise_if_koyeb_quota_exhausted(
    error: BaseException,
    instance_type: str,
    access: KoyebApiAccess,
    settings: KoyebSandboxRuntimeSettings,
) -> None:
    """Stop sandbox creation for good when the organization has no quota left for another sandbox.

    Koyeb refuses an exhausted quota with a generic precondition failure that other refusals share,
    so the organization's quota usage, not the refusal, tells the two apart. It is read only after a
    refusal, so a healthy create costs nothing more.

    The organization is found through one of its apps: Mistral Cloud does not serve Koyeb's
    `/v1/account/organization`. An organization with no app has no full quota to report.
    """
    if not _is_koyeb_api_refusal(error):
        return
    try:
        async with httpx.AsyncClient(timeout=10.0, verify=build_ssl_context()) as client:
            headers = {"Authorization": f"Bearer {access.token}"}
            apps = await client.get(f"{access.host}/v1/apps", params={"limit": "1"}, headers=headers)
            apps.raise_for_status()
            organization_id = apps.json()["apps"][0]["organization_id"]
            response = await client.get(
                f"{access.host}/v1/quotas/organizations/{organization_id}/usage", headers=headers
            )
            response.raise_for_status()
            usage = _KoyebQuotaUsage.model_validate(response.json().get("usage"))
            requested_memory_mb = (
                await _koyeb_instance_memory_mb(client, access, headers, instance_type)
                if usage.memory_mb_limit > 0
                else None
            )
    except (httpx.HTTPError, AttributeError, IndexError, KeyError, TypeError, ValueError):
        return
    exhausted = usage.exhausted(instance_type, requested_memory_mb)
    if not exhausted:
        return
    backend = "Mistral Cloud" if access.host == settings.cloud_api_host else "Koyeb"
    raise ApplicationError(
        f"{backend} refused to create the sandbox: the organization has reached its quota of "
        f"{', '.join(exhausted)}. Delete the sandboxes and apps you no longer need, or ask for a "
        "higher quota, then start the session again.",
        type=MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE,
        non_retryable=True,
    )


def koyeb_sandbox_class() -> Any | None:
    """Return koyeb-sdk's AsyncSandbox, or None when koyeb-sdk is missing or too old to provide it.

    The one check of the Koyeb SDK contract: `agents serve` and the worker refuse to start on None, and
    sandbox creation fails on it, so a worker never starts with an SDK it cannot create sandboxes with.
    """
    try:
        from koyeb import AsyncSandbox  # type: ignore[import-untyped]  # noqa: PLC0415
    except ImportError as error:
        # name is "koyeb" both when the package is absent and when it lacks AsyncSandbox (an older
        # koyeb-sdk, or another package by that name). A dependency of koyeb failing to import is not
        # a missing extra, so it propagates.
        if error.name == "koyeb":
            return None
        raise
    return AsyncSandbox


# koyeb-sdk reads its sandbox gateway override from the process environment only.
_KOYEB_SANDBOX_GATEWAY_ENV = "KOYEB_SANDBOX_GATEWAY_URL"


def _require_koyeb_sdk() -> Any:
    sandbox_class = koyeb_sandbox_class()
    if sandbox_class is None:
        # A Session start checks this before it creates the sandbox; this covers any other path.
        raise AgentsError(preflight.missing_sandbox_extra("MistralSandbox", "cloud"))
    _export_sandbox_gateway_url(KoyebSandboxRuntimeSettings())
    return sandbox_class


def _export_sandbox_gateway_url(settings: KoyebSandboxRuntimeSettings) -> None:
    """Hand ``AGENTS_SDK_MISTRAL_SANDBOX_GATEWAY_URL`` to koyeb-sdk, which sends each sandbox call there."""
    if settings.gateway_url is not None:
        os.environ[_KOYEB_SANDBOX_GATEWAY_ENV] = settings.gateway_url.rstrip("/")


async def _claim_koyeb_sandbox(
    definition: KoyebSandboxDefinition,
    access: KoyebApiAccess,
) -> KoyebCreateV2Result | None:
    sandbox_id = definition.pre_provisioned_sandbox_id
    if sandbox_id is None:
        return None

    AsyncSandbox = _require_koyeb_sdk()

    try:
        sandbox = cast(
            _KoyebSandbox,
            await AsyncSandbox.get_from_id(
                id=sandbox_id,
                api_token=access.token,
                host=access.host,
            ),
        )
    except Exception as error:
        # A wrong "absent" lookup only costs a cold create, so an untyped not-found also falls back.
        if _is_confirmed_koyeb_sandbox_absence(error) or "not found" in str(error).lower():
            return None
        raise

    created_at_epoch_seconds = await _koyeb_service_created_at_epoch_seconds(
        sandbox.service_id,
        access,
    )
    try:
        await sandbox.update_lifecycle(
            delete_after_delay=_koyeb_delete_after_delay(
                definition.ttl_seconds,
                created_at_epoch_seconds,
            )
        )
    except Exception as error:
        _record_koyeb_api_error("extend_ttl", error)
        raise
    return KoyebCreateV2Result(state=_koyeb_sandbox_state(sandbox, access), claimed=True)


@workflows.activity(
    name="vibe_harness_koyeb_create",
    retry_policy_max_attempts=KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS,
    start_to_close_timeout=KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT,
)
async def _koyeb_create(request: KoyebCreateRequest) -> KoyebCreateResult:
    """Complete create activities scheduled before setup became a separate step."""

    result = await _run_koyeb_create(request, run_setup_script=True)
    return KoyebCreateResult(state=result.state)


@workflows.activity(
    name="vibe_harness_koyeb_create_v2",
    retry_policy_max_attempts=KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS,
    start_to_close_timeout=KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT,
)
async def _koyeb_create_v2(request: KoyebCreateRequest) -> KoyebCreateV2Result:
    """Create a sandbox whose setup script runs later as a provisioning step."""

    return await _run_koyeb_create(request, run_setup_script=False)


async def _run_koyeb_create(
    request: KoyebCreateRequest,
    *,
    run_setup_script: bool,
) -> KoyebCreateV2Result:
    AsyncSandbox = _require_koyeb_sdk()

    definition = request.definition
    settings = KoyebSandboxRuntimeSettings()
    access = _koyeb_api_access(settings)
    claimed = await _claim_koyeb_sandbox(definition, access)
    if claimed is not None:
        return claimed
    pool_claim = await claim_from_service_pool(definition, settings, access, request_id=request.name)
    if pool_claim is not None:
        opened = await _open_service_pool_sandbox(
            pool_claim, definition, access, settings, run_setup_script=run_setup_script
        )
        if opened is not None:
            return opened
    started_at = time.monotonic()
    phase = _CreatePhase()
    try:
        with _timed_create_phase("sdk_create"):
            try:
                sandbox = await AsyncSandbox.create(
                    **koyeb_service_spec(definition, settings),
                    name=request.name,
                    wait_ready=False,
                    api_token=access.token,
                    host=access.host,
                    delete_after_delay=definition.ttl_seconds,
                    idle_timeout=definition.idle_timeout_seconds,
                    _experimental_enable_light_sleep=definition.enable_light_sleep,
                )
            except Exception as error:
                _raise_if_koyeb_access_denied(error, access, settings)
                _raise_if_no_koyeb_api(error, access, settings)
                await _raise_if_koyeb_quota_exhausted(error, definition.instance_type, access, settings)
                raise
        await _prepare_new_koyeb_sandbox(
            sandbox, definition, access, settings, run_setup_script=run_setup_script, phase=phase
        )
        state = _koyeb_sandbox_state(cast(_KoyebSandbox, sandbox), access)
    except Exception:
        _record_koyeb_create(definition, outcome="failure", failure_phase=phase.current, started_at=started_at)
        raise
    _record_koyeb_create(definition, outcome="success", failure_phase="none", started_at=started_at)
    return KoyebCreateV2Result(state=state)


async def _open_service_pool_sandbox(
    claim: ServicePoolClaim,
    definition: KoyebSandboxDefinition,
    access: KoyebApiAccess,
    settings: KoyebSandboxRuntimeSettings,
    *,
    run_setup_script: bool,
) -> KoyebCreateV2Result | None:
    """Ready a sandbox claimed from a service pool, as a created one; None when it is already gone."""

    AsyncSandbox = _require_koyeb_sdk()
    try:
        sandbox = await AsyncSandbox.get_from_id(id=claim.service_id, api_token=access.token, host=access.host)
    except Exception as error:
        # A retried claim replays a sandbox an earlier attempt deleted: create one instead.
        if _is_confirmed_koyeb_sandbox_absence(error) or "not found" in str(error).lower():
            logger.warning("koyeb_service_pool_sandbox_gone", service_id=claim.service_id)
            return None
        raise
    started_at = time.monotonic()
    phase = _CreatePhase()
    try:
        try:
            service = await _koyeb_service(sandbox.service_id, access)
            # Koyeb still lists a sandbox while it deletes it.
            if service is not None and service.status in _KOYEB_DELETED_STATUSES:
                logger.warning("koyeb_service_pool_sandbox_gone", service_id=claim.service_id)
                return None
            # First, so Koyeb deletes the sandbox even if this activity dies: a pool sandbox has no lifetime.
            created_at_epoch_seconds = (
                None if service is None or service.created_at is None else service.created_at.timestamp()
            )
            try:
                await sandbox.update_lifecycle(
                    delete_after_delay=_koyeb_delete_after_delay(definition.ttl_seconds, created_at_epoch_seconds)
                )
            except Exception as error:
                _record_koyeb_api_error("extend_ttl", error)
                raise
        except BaseException:
            with suppress(Exception):
                await _delete_koyeb_sandbox(sandbox)
            raise
        await _prepare_new_koyeb_sandbox(
            sandbox, definition, access, settings, run_setup_script=run_setup_script, phase=phase
        )
        state = _koyeb_sandbox_state(cast(_KoyebSandbox, sandbox), access)
    except Exception:
        _record_koyeb_create(definition, outcome="failure", failure_phase=phase.current, started_at=started_at)
        raise
    _record_koyeb_create(definition, outcome="success", failure_phase="none", started_at=started_at)
    return KoyebCreateV2Result(
        state={**state, "claim_id": claim.claim_id},
        source="service_pool_warm" if claim.prewarmed else "service_pool_cold",
    )


@dataclass(slots=True)
class _CreatePhase:
    current: KoyebCreatePhase = "sdk_create"


async def _prepare_new_koyeb_sandbox(
    sandbox: Any,
    definition: KoyebSandboxDefinition,
    access: KoyebApiAccess,
    settings: KoyebSandboxRuntimeSettings,
    *,
    run_setup_script: bool,
    phase: _CreatePhase,
) -> None:
    """Wait until a new sandbox runs commands and start what its definition asks for; delete it on failure."""

    try:
        phase.current = "gateway_check"
        await _raise_if_sandbox_gateway_unresolvable(sandbox.service_id, access, settings)
        phase.current = "wait_ready"
        with _timed_create_phase("wait_ready"):
            try:
                ready = await sandbox.wait_ready(timeout=definition.wait_ready_timeout_seconds)
            except Exception:
                phase.current = "wait_ready_error"
                await _raise_if_koyeb_deployment_failed(
                    sandbox.service_id, definition.image, access, registry_secret=settings.registry_secret
                )
                raise
            if not ready:
                phase.current = "wait_ready_timeout"
                await _raise_if_koyeb_deployment_failed(
                    sandbox.service_id, definition.image, access, registry_secret=settings.registry_secret
                )
                raise RuntimeError("MistralSandbox wait_ready timed out")
        phase.current = "readiness_probe"
        await _wait_until_koyeb_sandbox_ready(
            sandbox,
            definition,
            include_docker_probe=False,
        )
        phase.current = "workspace"
        await _ensure_koyeb_workspace(sandbox, definition)
        if definition.docker_daemon_enabled:
            phase.current = "docker_daemon_start"
            with _timed_create_phase("docker_daemon_start"):
                # Its output only shows in an error: its lines keep their endings.
                result = await _exec_with_partial_results(
                    sandbox,
                    _koyeb_docker_daemon_start_command(definition),
                    cwd=None,
                    env=None,
                    timeout=definition.setup_script_timeout_seconds,
                    partial_results=None,
                )
                if result.exit_code != 0:
                    raise RuntimeError(f"MistralSandbox Docker daemon startup failed: {_execution_output(result)}")
            phase.current = "docker_probe"
            await _wait_until_koyeb_sandbox_ready(
                sandbox,
                definition,
                include_docker_probe=True,
            )
        if run_setup_script and definition.setup_script:
            phase.current = "setup_script"
            with _timed_create_phase("setup_script"):
                # Its output only shows in an error: its lines keep their endings.
                result = await _exec_with_partial_results(
                    sandbox,
                    definition.setup_script,
                    cwd=None,
                    env=None,
                    timeout=definition.setup_script_timeout_seconds,
                    partial_results=None,
                )
                if result.exit_code != 0:
                    raise _setup_script_error(result)
    except BaseException:
        with suppress(Exception):
            await _delete_koyeb_sandbox(sandbox)
        raise
    phase.current = "sdk_create"


@contextmanager
def _timed_create_phase(phase: KoyebCreatePhase) -> Iterator[None]:
    started_at = time.monotonic()
    try:
        yield
    except Exception:
        koyeb_sandbox_metrics().record_create_phase(
            phase=phase, outcome="failed", duration_seconds=time.monotonic() - started_at
        )
        raise
    koyeb_sandbox_metrics().record_create_phase(
        phase=phase, outcome="completed", duration_seconds=time.monotonic() - started_at
    )


def _record_koyeb_create(
    definition: KoyebSandboxDefinition,
    *,
    outcome: Literal["success", "failure"],
    failure_phase: KoyebCreatePhase,
    started_at: float,
) -> None:
    koyeb_sandbox_metrics().record_create(
        path="workflow",
        outcome=outcome,
        failure_phase=failure_phase,
        region=definition.region,
        duration_seconds=time.monotonic() - started_at,
    )


@workflows.activity(
    name="vibe_harness_koyeb_attach",
    retry_policy_max_attempts=6,
)
async def _koyeb_attach(request: KoyebAttachRequest) -> KoyebCreateResult:
    """Look up a live Sandbox by its service identity for a Session that borrows it.

    The worker's Koyeb credential reaches every Sandbox of every Session it runs, so the
    lookup alone grants nothing: the Sandbox must be one the child's root provisioned.
    """

    AsyncSandbox = _require_koyeb_sdk()
    access = _koyeb_api_access(KoyebSandboxRuntimeSettings())
    try:
        sandbox = cast(
            _KoyebSandbox,
            await AsyncSandbox.get_from_id(
                id=request.service_id,
                api_token=access.token,
                host=access.host,
            ),
        )
    except Exception as error:
        if _is_confirmed_koyeb_sandbox_absence(error):
            # A deleted Sandbox stays deleted: fail the attach now instead of retrying it.
            raise ApplicationError(
                "MistralSandbox no longer exists",
                type=WorkflowSandboxLostError.__name__,
                non_retryable=True,
            ) from error
        raise
    if not _is_borrowable_by(sandbox, request) and not await _is_claimed_by_root(sandbox, request, access):
        logger.warning(
            "koyeb_sandbox_borrow_refused",
            service_id=request.service_id,
            sandbox_name=sandbox.name,
            root_session_id=str(request.root_session_id),
        )
        # The caller named the service; it must not learn whose Sandbox it is.
        raise ApplicationError(
            "A child Session can only use its root Session's sandbox",
            type=SANDBOX_BORROW_REFUSED_ERROR_TYPE,
            non_retryable=True,
        )
    return KoyebCreateResult(state=_koyeb_sandbox_state(sandbox, access))


async def _is_claimed_by_root(sandbox: _KoyebSandbox, request: KoyebAttachRequest, access: KoyebApiAccess) -> bool:
    """Whether Koyeb's record of the root's pool claim, which nobody else can change, names this Sandbox."""
    if request.claim_id is None:
        return False
    try:
        claim = await read_claim(request.claim_id, access)
    except Exception as error:
        if getattr(error, "status", None) == 404:
            return False
        raise
    return claim.service_id.lower() == sandbox.service_id.lower() and is_named_for_root_session(
        claim.request_id, request.root_session_id
    )


def _is_borrowable_by(sandbox: _KoyebSandbox, request: KoyebAttachRequest) -> bool:
    """Whether the child's root provisioned this Sandbox.

    A root that creates its Sandbox names it after its own Workflow ID, which is its Session
    ID, so the name is the ownership check: it binds the Sandbox to the root Session ID the
    request names. A root that claims the pre-provisioned Sandbox keeps the pool's name; the
    worker's own binding names that Sandbox instead. By design, every root of that dedicated
    worker, whoever started it, shares the pre-provisioned Sandbox.
    """
    if sandbox.name is not None and is_named_for_root_session(sandbox.name, request.root_session_id):
        return True
    return request.pre_provisioned_service_id is not None and (
        request.pre_provisioned_service_id.lower() == sandbox.service_id.lower()
    )


def _none_if_malformed(value: object, handler: ValidatorFunctionWrapHandler) -> object:
    try:
        return handler(value)
    except ValidationError:
        return None


# An optional value that a restore ignores, rather than rejects, when it is malformed.
type _LenientOptional[T] = Annotated[T | None, WrapValidator(_none_if_malformed)]


class _KoyebSandboxState(BaseModel):
    """The durable state `_koyeb_sandbox_state` writes, as a restore reads it back."""

    sandbox_id: str
    app_id: str
    service_id: str
    # A malformed URL pair is dropped, and a malformed token in a well-formed pair becomes None.
    sandbox_url: _LenientOptional[tuple[str, _LenientOptional[str]]] = None
    # Absent from state saved before the API host was kept.
    api_host: _LenientOptional[str] = None


async def _restore_koyeb_sandbox(state: JsonObject) -> _KoyebSandbox:
    AsyncSandbox = _require_koyeb_sdk()

    try:
        restored = _KoyebSandboxState.model_validate(state)
    except ValidationError as error:
        raise RuntimeError("MistralSandbox state is incomplete") from error
    access = _koyeb_api_access(KoyebSandboxRuntimeSettings(), host=restored.api_host)
    try:
        secret = await _koyeb_sandbox_secret(restored.service_id, access)
    except Exception as error:
        _record_koyeb_api_error("resolve_sandbox", error)
        raise
    sandbox = AsyncSandbox(
        sandbox_id=restored.sandbox_id,
        app_id=restored.app_id,
        service_id=restored.service_id,
        sandbox_secret=secret.get_secret_value(),
        api_token=access.token,
        host=access.host,
    )
    if restored.sandbox_url is not None:
        sandbox._sandbox_url = restored.sandbox_url
    return cast(_KoyebSandbox, sandbox)


async def _execute_koyeb_sandbox_command(
    sandbox: _KoyebSandbox,
    command: str,
    *,
    state: JsonObject,
    cwd: str | None,
    env: dict[str, str] | None,
    timeout: int,
    api_operation: KoyebApiOperation = "exec",
    keeps_line_endings: bool = False,
    partial_results: SandboxPartialResults | None = None,
) -> _KoyebExecution:
    try:
        # A command whose output is shown, as the helper's frames or in an error, keeps its line endings, also when it
        # shows no frames (a retried attempt, a publisher that did not open): joined with nothing between them, as
        # Koyeb's own buffered result does, frames could not be told apart to be removed, nor lines read in an error.
        if keeps_line_endings:
            result = await _exec_with_partial_results(
                sandbox, command, cwd=cwd, env=env, timeout=timeout, partial_results=partial_results
            )
        else:
            result = await _exec_buffered(sandbox, command, cwd=cwd, env=env, timeout=timeout)
    except Exception as error:
        if await _confirm_koyeb_sandbox_absence(state):
            koyeb_sandbox_metrics().record_api_error(operation=api_operation, error_kind="not_found")
            raise WorkflowSandboxLostError("MistralSandbox no longer exists") from error
        _record_koyeb_api_error(api_operation, error)
        raise
    # The deadline ends a request to a sandbox that is gone before Koyeb's own timeout, which would have raised.
    if isinstance(result, _CollectedExecution) and result.timed_out and await _timed_out_sandbox_is_gone(state):
        koyeb_sandbox_metrics().record_api_error(operation=api_operation, error_kind="not_found")
        raise WorkflowSandboxLostError("MistralSandbox no longer exists")
    return result


async def _timed_out_sandbox_is_gone(state: JsonObject) -> bool:
    """Whether the sandbox of a timed-out command is gone, unconfirmed past ``_TIMED_OUT_ABSENCE_CHECK_SECONDS``: the
    command used its whole timeout, and the activity's slack past it must hold the check."""

    with suppress(TimeoutError):
        async with asyncio.timeout(_TIMED_OUT_ABSENCE_CHECK_SECONDS):
            return await _confirm_koyeb_sandbox_absence(state)
    return False


async def _exec_buffered(
    sandbox: _KoyebSandbox, command: str, *, cwd: str | None, env: dict[str, str] | None, timeout: int
) -> _KoyebExecution:
    """Run ``command`` and return its output as Koyeb's own buffered result does, each stream's lines joined with
    nothing between them; a command still running at ``timeout`` stops (``_exec_within_timeout``)."""

    stdout: list[str] = []
    stderr: list[str] = []
    result = await _exec_within_timeout(
        sandbox, command, cwd=cwd, env=env, timeout=timeout, on_stdout=stdout.append, on_stderr=stderr.append
    )
    if result is None:
        return _timed_out(timeout, stdout="".join(stdout), stderr="".join(stderr))
    return _CollectedExecution(
        exit_code=result.exit_code,
        duration=result.duration,
        stdout="".join(stdout),
        stderr="".join(stderr) + (result.stderr or ""),
    )


async def _exec_with_partial_results(
    sandbox: _KoyebSandbox,
    command: str,
    *,
    cwd: str | None,
    env: dict[str, str] | None,
    timeout: int,
    partial_results: SandboxPartialResults | None,
) -> _KoyebExecution:
    """Run ``command``, feeding its stderr to ``partial_results``, when they are shown, as each line arrives.

    Koyeb sends each line without its line ending, so this adds them back. Its callbacks are synchronous: lines go
    through a queue that one task feeds to ``partial_results`` in order. A command still running at ``timeout`` stops
    (``_exec_within_timeout``).
    """

    stdout: list[str] = []
    stderr: list[str] = []
    # Only shown partial results read the lines: without them, nothing queues lines nobody reads.
    received: asyncio.Queue[str | None] | None = None
    feeding: asyncio.Task[None] | None = None
    if partial_results is not None:
        received = asyncio.Queue()
        feeding = asyncio.create_task(_feed_koyeb_stderr(partial_results, received))

    def on_stderr(line: str) -> None:
        stderr.append(line)
        if received is not None:
            received.put_nowait(line)

    try:
        result = await _exec_within_timeout(
            sandbox, command, cwd=cwd, env=env, timeout=timeout, on_stdout=stdout.append, on_stderr=on_stderr
        )
    except BaseException:
        await _drop_partial_results(feeding)
        raise
    collected_stdout = "".join(f"{line}\n" for line in stdout)
    collected_stderr = "".join(f"{line}\n" for line in stderr)
    if result is None:
        await _drop_partial_results(feeding)
        return _timed_out(timeout, stdout=collected_stdout, stderr=collected_stderr)
    if feeding is not None and received is not None:
        received.put_nowait(None)
        await feeding
    return _CollectedExecution(
        exit_code=result.exit_code,
        duration=result.duration,
        stdout=collected_stdout,
        stderr=collected_stderr + (result.stderr or ""),
    )


async def _exec_within_timeout(
    sandbox: _KoyebSandbox,
    command: str,
    *,
    cwd: str | None,
    env: dict[str, str] | None,
    timeout: int,
    on_stdout: Callable[[str], None],
    on_stderr: Callable[[str], None],
) -> _KoyebExecution | None:
    """Run ``command``, each line of its output to its stream's callback; None when it was still running at
    ``timeout``.

    Koyeb streams every exec and applies ``timeout`` to each read of the stream, so a command that keeps printing never
    times out there: this deadline does, and ending the request stops the command in the sandbox. A command that fails
    to start sends no line, and Koyeb returns its error as the result's stderr.
    """

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    running = asyncio.ensure_future(
        sandbox.exec(
            command,
            **({} if cwd is None else {"cwd": cwd}),
            env=env,
            timeout=timeout,
            on_stdout=on_stdout,
            on_stderr=on_stderr,
        )
    )
    try:
        done, _ = await asyncio.wait([running], timeout=timeout)
        if running in done:
            # Koyeb applies the same limit to its own reads, so its timeout can end the request at the deadline.
            error = running.exception()
            if error is not None and _is_timeout(error) and loop.time() >= deadline:
                return None
            return running.result()
        return None
    finally:
        # Past the deadline, or when the caller is cancelled.
        await _end_request(running)


async def _end_request(running: asyncio.Future[_KoyebExecution]) -> None:
    """Cancel ``running`` until it ends: anyio, under Koyeb's client, can swallow a cancellation while it connects."""

    while not running.done():
        running.cancel()
        await asyncio.wait([running], timeout=0.1)
    if not running.cancelled():
        # Read, so that an error the request raised once cancelled is not logged as never retrieved.
        running.exception()


def _timed_out(timeout: int, *, stdout: str, stderr: str) -> _CollectedExecution:
    """A command stopped at its timeout, as the other sandboxes report one: exit code 124, the output it printed and a
    note."""

    note = f"MistralSandbox command timed out after {timeout}s"
    printed = stderr.rstrip("\n")
    return _CollectedExecution(
        exit_code=TIMEOUT_EXIT_CODE,
        duration=float(timeout),
        stdout=stdout,
        stderr=f"{printed}\n{note}" if printed else note,
        timed_out=True,
    )


async def _drop_partial_results(feeding: asyncio.Task[None] | None) -> None:
    """Drop the updates still queued, when the command ends without a result to show: none of them would."""

    if feeding is None:
        return
    feeding.cancel()
    # Unlike awaiting the task, this raises only the caller's own cancellation.
    await asyncio.wait([feeding])


async def _feed_koyeb_stderr(partial_results: SandboxPartialResults, received: asyncio.Queue[str | None]) -> None:
    """Feed each line of ``received`` to ``partial_results``, until the ``None`` that ends the command."""

    while (line := await received.get()) is not None:
        try:
            await partial_results.feed_stderr(f"{line}\n")
        except Exception as error:  # noqa: BLE001 - partial results are display only: the command's result stands.
            logger.warning("Koyeb partial results could not be shown", error_type=type(error).__name__, exc_info=error)


def _koyeb_error_status(error: BaseException) -> int | None:
    for cause in cause_chain(error):
        if isinstance(cause, httpx.HTTPStatusError):
            return cause.response.status_code
        for attribute in ("status", "status_code"):
            status = getattr(cause, attribute, None)
            if isinstance(status, int):
                return status
    return None


def _koyeb_api_error_kind(error: BaseException) -> KoyebApiErrorKind | None:
    if isinstance(error, WorkflowSandboxLostError):
        return "not_found"
    status = _koyeb_error_status(error)
    if status is None or status < 400:
        return None
    if status == 404:
        return "not_found"
    return "server_5xx" if status >= 500 else "client_4xx"


def _record_koyeb_api_error(operation: KoyebApiOperation, error: BaseException) -> None:
    if (error_kind := _koyeb_api_error_kind(error)) is not None:
        koyeb_sandbox_metrics().record_api_error(operation=operation, error_kind=error_kind)


def _is_timeout(error: BaseException) -> bool:
    return any(isinstance(cause, (TimeoutError, httpx.TimeoutException)) for cause in cause_chain(error))


def _koyeb_exec_failure_outcome(error: BaseException) -> KoyebExecOutcome:
    if isinstance(error, WorkflowSandboxLostError):
        return "expired"
    if _is_timeout(error):
        return "timeout"
    status = _koyeb_error_status(error)
    return "transient" if status is not None and status >= 500 else "error"


def _record_koyeb_exec(
    request: KoyebExecuteRequest, outcome: KoyebExecOutcome, exit_code_class: KoyebExitCodeClass, started_at: float
) -> None:
    koyeb_sandbox_metrics().record_exec(
        operation=request.operation,
        outcome=outcome,
        exit_code_class=exit_code_class,
        duration_seconds=time.monotonic() - started_at,
    )


@contextmanager
def _final_sandbox_loss(activity_type: str) -> Iterator[None]:
    """Fail the named Temporal activity without retries once its sandbox is confirmed lost."""

    try:
        yield
    except WorkflowSandboxLostError as error:
        if is_running_activity(activity_type):
            raise ApplicationError(str(error), type=WorkflowSandboxLostError.__name__, non_retryable=True) from error
        raise


@sealable_activity(
    name="vibe_harness_koyeb_setup_script",
    # Bounded by the script's own exec timeout; this ceiling only catches a hung connection.
    start_to_close_timeout=KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    # A script is not known to be repeatable on the same sandbox, so it runs at most once.
    # The provisioning step retries it on a new sandbox instead.
    retry_policy_max_attempts=1,
)
async def _koyeb_run_setup_script(request: KoyebSetupScriptRequest) -> None:
    async with heartbeat_while_running():
        sandbox = await _restore_koyeb_sandbox(request.state)
        with _timed_create_phase("setup_script"):
            result = await _execute_koyeb_sandbox_command(
                sandbox,
                request.script,
                state=request.state,
                # The pool path runs the script in the image's default directory too.
                cwd=None,
                env=None,
                timeout=request.timeout_seconds,
                # Its output only shows in an error.
                keeps_line_endings=True,
            )
            if result.exit_code != 0:
                raise _setup_script_error(result)


@sealable_activity(
    name="vibe_harness_koyeb_execute",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
)
async def _koyeb_execute(request: KoyebExecuteRequest) -> SandboxExecuteResult:
    async with heartbeat_while_running():
        with _final_sandbox_loss("vibe_harness_koyeb_execute"):
            return await run_koyeb_execute(request)


@sealable_activity(
    name="vibe_harness_koyeb_execute_once",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
)
async def _koyeb_execute_once(request: KoyebExecuteRequest) -> SandboxExecuteResult:
    async with heartbeat_while_running():
        return await run_koyeb_execute(request)


async def run_koyeb_execute(request: KoyebExecuteRequest) -> SandboxExecuteResult:
    """Run one command in the Koyeb sandbox described by the request state, from Activity code."""

    started_at = time.monotonic()
    try:
        async with open_partial_results(request.partial_results, redact=mask_proxy_tokens) as partial_results:
            sandbox = await _restore_koyeb_sandbox(request.state)
            result = await _execute_koyeb_sandbox_command(
                sandbox,
                request.command,
                state=request.state,
                cwd=request.cwd,
                env=request.env or None,
                timeout=request.timeout_seconds,
                api_operation="read_file" if request.operation == "read_file" else "exec",
                keeps_line_endings=request.partial_results is not None,
                partial_results=partial_results,
            )
            if result.exit_code is None or result.duration is None:
                raise RuntimeError("MistralSandbox command returned an incomplete result")
            timed_out = isinstance(result, _CollectedExecution) and result.timed_out
            # Before the partial results close: sending their last update is not the command's time.
            if isinstance(result.duration, int | float) and not timed_out:
                koyeb_sandbox_metrics().record_exec_remote_duration(
                    operation=request.operation, duration_seconds=result.duration
                )
            if timed_out:
                _record_koyeb_exec(request, "timeout", "nonzero", started_at)
            else:
                _record_koyeb_exec(request, "success", "zero" if result.exit_code == 0 else "nonzero", started_at)
    except Exception as error:
        _record_koyeb_exec(request, _koyeb_exec_failure_outcome(error), "na", started_at)
        raise
    return SandboxExecuteResult(
        stdout=mask_proxy_tokens(result.stdout or ""),
        # The helper writes frames on every attempt, also on a retry that does not show them: none may reach the
        # Workflow history.
        stderr=mask_proxy_tokens(sandbox_helpers.partial_result_frames.remove_frames(result.stderr or "")),
        exit_code=result.exit_code,
    )


# Parts of a few MiB keep each filesystem request small. The server stores the text as given, so the
# extract step decodes the base64 of each part.


@sealable_activity(name="vibe_harness_koyeb_write_files")
async def _koyeb_write_files(request: KoyebWriteFilesRequest) -> KoyebWriteFilesResult:
    publication = file_materialization_from_source(request.source)
    resolved = await resolve_file_source(request.source)
    if publication is not None and not resolved.files:
        return KoyebWriteFilesResult(root=request.root, source_result=None)
    with _final_sandbox_loss("vibe_harness_koyeb_write_files"):
        sandbox = await _restore_koyeb_sandbox(request.state)
        await _upload_files(
            sandbox,
            request.root,
            resolved.files,
            state=request.state,
            replace=request.replace,
            publication=publication,
        )
    return KoyebWriteFilesResult(root=request.root, source_result=resolved.result)


async def _upload_files(
    sandbox: _KoyebSandbox,
    root: str,
    files: tuple[ResolvedFile, ...],
    *,
    state: JsonObject,
    replace: bool,
    publication: FileMaterialization | None,
) -> None:
    if publication is not None and replace:
        raise ValueError("immutable materialization must not replace its shared namespace")
    # Resolved bundles have no size cap, so the archive is built off the event loop.
    data = await asyncio.to_thread(lambda: gzip.compress(files_to_tar(files)))
    prefix = upload_prefix()
    parts: list[str] = []
    # Command failures are already classified by `_execute_koyeb_sandbox_command`.
    upload_failed = True

    async def write(part: str, encoded: bytes) -> None:
        await sandbox.filesystem.write_file(part, encoded.decode("ascii"))

    try:
        await upload_parts(data, prefix, parts, write)
        upload_failed = False
        command = extract_files_command(
            prefix,
            len(parts),
            root,
            replace=replace,
            bundle_directory=publication.directory if publication is not None else "",
        )
        result = await _execute_koyeb_sandbox_command(
            sandbox,
            command,
            state=state,
            cwd="/",
            env=None,
            timeout=120,
            api_operation="write_files",
            # Its output only shows in an error.
            keeps_line_endings=True,
        )
        if result.exit_code != 0:
            output = mask_proxy_tokens(result.stderr or result.stdout or "")
            raise RuntimeError(f"MistralSandbox file extraction into {root} failed: {output}")
    except WorkflowSandboxLostError:
        raise
    except BaseException as error:
        if parts:
            with suppress(Exception):
                await sandbox.exec(shlex.join(["rm", "-f", "--", *parts]), cwd="/", timeout=60)
        if upload_failed and isinstance(error, Exception):
            if await _confirm_koyeb_sandbox_absence(state):
                koyeb_sandbox_metrics().record_api_error(operation="write_files", error_kind="not_found")
                raise WorkflowSandboxLostError("MistralSandbox no longer exists") from error
            _record_koyeb_api_error("write_files", error)
        raise


@workflows.activity(
    name=KOYEB_DELETE_ACTIVITY_NAME,
    start_to_close_timeout=SANDBOX_DELETE_ATTEMPT_TIMEOUT,
    retry_policy_max_attempts=SANDBOX_DELETE_MAX_ATTEMPTS,
)
async def _koyeb_delete(request: KoyebDeleteRequest) -> None:
    AsyncSandbox = _require_koyeb_sdk()

    try:
        restored = _KoyebSandboxState.model_validate(request.state)
    except ValidationError as error:
        raise RuntimeError("MistralSandbox state is incomplete") from error
    access = _koyeb_api_access(KoyebSandboxRuntimeSettings(), host=restored.api_host)
    sandbox = AsyncSandbox(
        sandbox_id=restored.sandbox_id,
        app_id=restored.app_id,
        service_id=restored.service_id,
        api_token=access.token,
        host=access.host,
    )
    await _delete_koyeb_sandbox(sandbox)
    koyeb_secrets.evict(restored.service_id)


async def _delete_koyeb_sandbox(sandbox: _KoyebSandbox) -> None:
    started_at = time.monotonic()
    try:
        await sandbox.delete()
    except Exception as error:
        absent = _is_confirmed_koyeb_sandbox_absence(error)
        koyeb_sandbox_metrics().record_delete(
            path="workflow",
            outcome="already_deleted" if absent else "failed",
            duration_seconds=time.monotonic() - started_at,
        )
        if absent:
            return
        raise
    koyeb_sandbox_metrics().record_delete(
        path="workflow", outcome="success", duration_seconds=time.monotonic() - started_at
    )


@workflows.activity(name="vibe_harness_koyeb_confirm_present")
async def _koyeb_confirm_present(request: KoyebPresenceRequest) -> None:
    """Fail without retry once Koyeb confirms the sandbox is gone; any other answer is no answer."""

    state: JsonObject = {"service_id": request.service_id, "app_id": request.app_id, "api_host": request.api_host}
    if await _confirm_koyeb_sandbox_absence(state):
        raise ApplicationError(
            "MistralSandbox no longer exists", type=WorkflowSandboxLostError.__name__, non_retryable=True
        )


@workflows.activity(name="vibe_harness_koyeb_configure_proxy")
async def _koyeb_configure_proxy(request: KoyebProxyRequest) -> SandboxProxyResult:
    """Complete proxy activities persisted before the bootstrap API migration."""

    proxy_url, ca_cert, signing_secret = SandboxProxySettings().require()
    with _final_sandbox_loss("vibe_harness_koyeb_configure_proxy"):
        sandbox = await _restore_koyeb_sandbox(request.state)

    if request.operation == "configure":
        env, command = build_github_proxy_sandbox_setup(
            identity=request.identity,
            repo_whitelist=list(request.definition.repo_whitelist),
            all_accessible_repos=request.definition.all_accessible_repos,
            proxy_url=proxy_url,
            ca_cert=ca_cert,
            signing_secret=signing_secret,
            ttl_seconds=request.definition.ttl_seconds,
            now=request.now,
            github_host=request.definition.github_host,
        )
        expires_at = request.now + request.definition.ttl_seconds
    else:
        renewal = build_github_proxy_token_renewal(
            identity=request.identity,
            proxy_url=proxy_url,
            signing_secret=signing_secret,
            repo_whitelist=list(request.definition.repo_whitelist),
            all_accessible_repos=request.definition.all_accessible_repos,
            ttl_seconds=request.definition.ttl_seconds,
            now=request.now,
            github_host=request.definition.github_host,
        )
        env = dict(renewal.env)
        command = build_github_proxy_token_renewal_command(github_host=request.definition.github_host)
        expires_at = renewal.expires_at

    with _final_sandbox_loss("vibe_harness_koyeb_configure_proxy"):
        result = await _execute_koyeb_sandbox_command(
            sandbox,
            command,
            state=request.state,
            cwd=DEFAULT_WORKSPACE,
            env=env,
            timeout=PROXY_SETUP_TIMEOUT_SECONDS,
            # Its output only shows in an error.
            keeps_line_endings=True,
        )
    if result.exit_code != 0:
        raise RuntimeError(f"Sandbox proxy setup failed: {_execution_output(result)}")
    return SandboxProxyResult(expires_at=expires_at)


@workflows.activity(name="vibe_harness_koyeb_configure_proxy_v2")
async def _koyeb_configure_proxy_v2(request: KoyebBootstrapProxyRequest) -> SandboxProxyResult:
    with _final_sandbox_loss("vibe_harness_koyeb_configure_proxy_v2"):
        try:
            async with SandboxProxyBootstrapClient.from_current_environment() as client:
                bootstrap = await client.bootstrap(request.integration)
            command, env = bootstrap_command(request.integration, bootstrap, request.operation)
            sandbox = await _restore_koyeb_sandbox(request.state)
            # The bootstrap command persists the runtime configuration in the sandbox. Do not return
            # runtime_env through the activity because it can contain short-lived credentials that would
            # then enter Workflow history.
            result = await _execute_koyeb_sandbox_command(
                sandbox,
                command,
                state=request.state,
                cwd=DEFAULT_WORKSPACE,
                env=env,
                timeout=PROXY_SETUP_TIMEOUT_SECONDS,
            )
            if result.exit_code != 0:
                raise SandboxBootstrapError(f"Sandbox Proxy {request.operation} command failed in the sandbox")
        except SandboxBootstrapRefusedError as error:
            raise refusal_for_temporal(error) from None
        except (SandboxBootstrapError, WorkflowSandboxUnavailableError):
            raise
        except Exception:
            raise SandboxBootstrapError("Sandbox Proxy activity failed") from None
    return SandboxProxyResult(expires_at=bootstrap.expires_at)


class KoyebCapabilitySandbox(BaseModel):
    """Connection material for the sandbox already opened by the Workflow."""

    type: Literal["koyeb"] = "koyeb"
    definition: KoyebSandboxDefinition
    state: dict[str, JsonValue] = Field(repr=False)
    generation: int = Field(default=1, ge=1)
    propagate_sandbox_loss: bool = False

    @model_validator(mode="after")
    def require_existing_sandbox(self) -> "KoyebCapabilitySandbox":
        if any(not isinstance(self.state.get(key), str) for key in ("sandbox_id", "app_id", "service_id")):
            raise ValueError("MistralSandbox capability access requires an existing session sandbox")
        return self

    async def attach(self) -> KoyebSandboxDriver:
        driver = KoyebSandboxDriver(self.definition, self.state)
        await driver.attach()
        return driver


class _KoyebBackend:
    sandbox_kind: SandboxKind = "mistral"

    def driver(
        self,
        authored: contracts.MistralSandbox,
        restored_state: JsonObject | None,
        *,
        proxy_identity: SandboxProxyIdentity | None,
        metrics: SandboxMetrics,
        session_deadline_unix_seconds: float | None = None,
    ) -> KoyebSandboxDriver:
        return KoyebSandboxDriver(
            authored,
            restored_state,
            proxy_identity=proxy_identity,
            metrics=metrics,
            delete_at_unix_seconds=session_deadline_unix_seconds if sandbox_follows_session(authored) else None,
        )

    open_borrowed = staticmethod(open_borrowed_koyeb_sandbox)

    def capability_connection(
        self,
        authored: contracts.MistralSandbox,
        state: dict[str, JsonValue],
        *,
        generation: int,
        propagate_sandbox_loss: bool = False,
    ) -> KoyebCapabilitySandbox:
        # The Workflow-owned driver renews proxy credentials before scheduling the activity, so the
        # connection carries no proxy and reconnecting does not renew them a second time.
        return KoyebCapabilitySandbox(
            definition=KoyebSandboxDefinition.from_authored(authored, proxy=False),
            state=state,
            generation=generation,
            propagate_sandbox_loss=propagate_sandbox_loss,
        )

    def config_issues(self) -> list[str]:
        return preflight.koyeb_config_issues()

    def missing_package(self, env: Mapping[str, str] | None) -> str | None:
        if koyeb_sandbox_class() is not None:
            return None
        return preflight.missing_sandbox_extra("MistralSandbox", "cloud", env)


KOYEB_BACKEND: ManagedSandboxBackend = _KoyebBackend()


def _koyeb_sandbox_name(prefix: str, identity: SandboxProvisioningIdentity) -> str:
    return sandbox_name(prefix, identity, max_length=_SANDBOX_NAME_MAX_LENGTH)


def _epoch_seconds() -> int:
    return int(determinism.now().timestamp())


def register_koyeb_sandbox_activities() -> None:
    """Load SDK-owned Koyeb activities before the worker registry snapshot."""
