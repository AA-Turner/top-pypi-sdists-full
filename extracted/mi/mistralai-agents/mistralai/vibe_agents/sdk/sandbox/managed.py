"""What the managed sandbox drivers share: Koyeb and the experimental Blokhus.

Reading a file, naming a sandbox after its root Session and checking that ownership, opening a
borrowed sandbox, and the Sandbox Proxy resource. Each driver calls these inside its own activities,
so no activity name or payload depends on this module.
"""

import base64
import hashlib
import math
import re
import shlex
import time
from collections.abc import Awaitable, Callable, Mapping
from datetime import timedelta
from typing import TYPE_CHECKING, NoReturn, Protocol, runtime_checkable
from uuid import UUID

from pydantic import model_validator
from temporalio.exceptions import ActivityError, ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe.harness.runtime.model import RuntimeModel
from mistralai.vibe.harness.runtime.sandbox import (
    SANDBOX_FILES_ROOT,
    CustomSandboxDefinition,
    JsonObject,
    ReadySandbox,
    SandboxContinuation,
    SandboxDriver,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxExecution,
    SandboxProvisioningIdentity,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxResource,
    normalized_sandbox_root,
    previous_sandbox_files_folder,
    previous_sandbox_files_path,
)
from mistralai.vibe.harness.runtime.sandbox_loss import is_sandbox_lost_error
from mistralai.vibe.harness.runtime.session.configuration import DeclaredBashMaxTimeout
from mistralai.vibe_agents.sdk.authoring import contracts, determinism

from .bootstrap import is_bootstrap_refusal
from .proxy_environment import PROXY_TOKEN_MASK, PROXY_TOKEN_PATTERN, with_proxy_environment
from .proxy_integrations import SandboxProxyIntegration
from .proxy_lifecycle import SandboxProxyEffects, SandboxProxyIdentity, SandboxProxyLifecycle

if TYPE_CHECKING:
    from pydantic import JsonValue

    from mistralai.vibe.harness.runtime.agents.models import RootSandboxReference
    from mistralai.vibe_agents.sdk.app.worker.sandbox_access import CapabilitySandbox
    from mistralai.vibe_agents.sdk.assembly.sandbox import AgentsSdkSandbox

    from .metrics import SandboxKind, SandboxMetrics

PROXY_SETUP_TIMEOUT_SECONDS = 60
ROOT_SESSION_HASH_LENGTH = 16
SANDBOX_BORROW_REFUSED_ERROR_TYPE = "SandboxBorrowRefused"
FILE_NOT_FOUND_EXIT_CODE = 44
# Masks the file's Sandbox Proxy tokens before it encodes the file, which would hide them from the driver's masking.
READ_FILE_PROGRAM = f"""
import base64, pathlib, re, sys
path = pathlib.Path(sys.argv[1])
limit = int(sys.argv[2])
try:
    data = path.read_bytes()
except FileNotFoundError:
    sys.exit({FILE_NOT_FOUND_EXIT_CODE})
assert len(data) <= limit, 'file exceeds max_bytes'
data = re.sub({PROXY_TOKEN_PATTERN.encode()!r}, {PROXY_TOKEN_MASK.encode()!r}, data)
print(base64.b64encode(data).decode('ascii'))
"""


@runtime_checkable
class ManagedSandboxDriver(SandboxDriver, Protocol):
    """A driver the worker provisions in steps: Sandbox Proxy, then the setup script."""

    # TODO(previous-files-root): drop the exception once no Session from before the files root moved can run.
    @property
    def files_root(self) -> str:
        """The folder that holds every folder ``resolve_files_root`` returns, except a folder of the previous root.

        A pure property, so Workflow code can read it.
        """
        ...

    async def ensure_proxy_credentials(self) -> None: ...

    async def configure_new_proxy(self) -> None: ...

    async def run_setup_script(self) -> None: ...


class ManagedSandboxBackend(Protocol):
    """Everything stable code needs from the platform behind a MistralSandbox, which
    ``MistralSandbox._managed_backend()`` returns: Koyeb by default, Blokhus for the experimental subclass."""

    sandbox_kind: "SandboxKind"
    """The ``sandbox`` label of this platform's runtime metrics, and the sandbox kind `agents deploy` sends."""

    def driver(
        self,
        authored: contracts.MistralSandbox,
        restored_state: JsonObject | None,
        *,
        proxy_identity: SandboxProxyIdentity | None,
        metrics: "SandboxMetrics",
        session_deadline_unix_seconds: float | None = None,
    ) -> ManagedSandboxDriver:
        """Build the driver of one Session's sandbox.

        ``session_deadline_unix_seconds`` is the last moment the Session can still run, when a
        durable host knows it; a backend may end the sandboxes it creates there.
        """
        ...

    async def open_borrowed(
        self,
        reference: "RootSandboxReference",
        authored: contracts.Sandbox,
        host: "AgentsSdkSandbox",
        *,
        execution: SandboxExecution,
        root_session_id: UUID,
        restored: SandboxContinuation | None,
        bash_max_timeout: DeclaredBashMaxTimeout,
    ) -> SandboxResource: ...

    def capability_connection(
        self,
        authored: contracts.MistralSandbox,
        state: "dict[str, JsonValue]",
        *,
        generation: int,
        propagate_sandbox_loss: bool = False,
    ) -> "CapabilitySandbox": ...

    def config_issues(self) -> list[str]: ...

    def missing_package(self, env: Mapping[str, str] | None) -> str | None: ...


RESTORED_FROM_STATE_KEY = "restored_from"
"""The driver state key that names the checkpoint a sandbox was created from; absent for an empty sandbox."""


def restored_from(state: "Mapping[str, JsonValue]") -> str | None:
    """The checkpoint a sandbox was created from, as its driver state records it, or None."""

    checkpoint_id = state.get(RESTORED_FROM_STATE_KEY)
    return checkpoint_id if isinstance(checkpoint_id, str) else None


MIN_SANDBOX_TTL_SECONDS = 60
"""The shortest lifetime Mistral Cloud accepts for a sandbox."""


def sandbox_follows_session(sandbox: contracts.MistralSandbox) -> bool:
    """Whether this Session's sandboxes end when the Session can no longer run, not a fixed time after creation."""

    return not sandbox._ttl_is_explicit


def sandbox_ttl_seconds(fixed_ttl_seconds: int, delete_at_unix_seconds: float | None, requested_at: float) -> int:
    """The lifetime of a sandbox requested at ``requested_at``: until ``delete_at_unix_seconds`` when it is set.

    A claimed pool sandbox gets the same end, since its lifecycle is counted from the request too.
    """

    if delete_at_unix_seconds is None:
        return fixed_ttl_seconds
    return max(MIN_SANDBOX_TTL_SECONDS, math.ceil(delete_at_unix_seconds - requested_at))


KOYEB_DELETE_ACTIVITY_NAME = "vibe_harness_koyeb_delete"
BLOKHUS_DELETE_ACTIVITY_NAME = "vibe_harness_blokhus_delete"


# A delete takes seconds. Retried through a short provider outage, since a sandbox left behind runs until its lifetime
# ends, each attempt bounded so that retries do not hold the Session's end for long.
SANDBOX_DELETE_ATTEMPT_TIMEOUT = timedelta(seconds=60)
SANDBOX_DELETE_MAX_ATTEMPTS = 10

_DELETE_ACTIVITY_SANDBOX_KINDS: "Mapping[str, SandboxKind]" = {
    KOYEB_DELETE_ACTIVITY_NAME: "mistral",
    BLOKHUS_DELETE_ACTIVITY_NAME: "blokhus",
}


def managed_sandbox_delete_failure_kind(error: BaseException) -> "SandboxKind | None":
    """The kind of managed sandbox whose failed delete ``error`` is, which the Session can end without, or None.

    Its provider deletes the sandbox when the lifetime ``sandbox_ttl_seconds`` set at its creation ends (a paused
    Blokhus sandbox, when its checkpoint expires), unless a revived run of the Session claims it again by name.
    """

    if not isinstance(error, ActivityError):
        return None
    return _DELETE_ACTIVITY_SANDBOX_KINDS.get(error.activity_type or "")


def refuse_other_provider_reference(provider: str) -> NoReturn:
    # The root's start input names another platform's sandbox, which this worker's binding cannot open.
    raise ApplicationError(
        f"A child Session can only use its root Session's sandbox, and the root's is not a {provider} sandbox",
        type=SANDBOX_BORROW_REFUSED_ERROR_TYPE,
        non_retryable=True,
    )


def managed_files_root(namespace: str) -> str:
    """The folder a managed sandbox writes the files of `namespace` to; it depends on `namespace` alone."""

    namespace = normalized_sandbox_root(namespace)
    # A skill catalog saved before the files root moved names a folder of the previous root.
    # TODO(previous-files-root): remove once no Session from before the files root moved can run.
    if previous_sandbox_files_folder(namespace) == namespace:
        return namespace
    name = namespace.strip("/").replace("/", "-")
    return f"{SANDBOX_FILES_ROOT}/{name}-{hashlib.sha256(namespace.encode()).hexdigest()[:8]}"


# TODO(previous-files-root): remove once no Session from before the files root moved can run.
def managed_files_roots(namespace: str) -> tuple[str, str]:
    """The folder a managed sandbox writes `namespace` to, then the one it wrote it to before its files root moved.

    A skill catalog saved before the move still names the second.
    """

    root = managed_files_root(namespace)
    return root, previous_sandbox_files_path(root)


async def read_file(
    execute: Callable[[SandboxExecuteRequest], Awaitable[SandboxExecuteResult]],
    request: SandboxReadFileRequest,
    *,
    workspace: str,
    timeout_seconds: int,
    provider: str,
) -> SandboxReadFileResult:
    """Read a file through the driver's own `execute`, so it gets the driver's retries and command preparation."""

    command = shlex.join(["python3", "-I", "-c", READ_FILE_PROGRAM, request.path, str(request.max_bytes)])
    result = await execute(
        SandboxExecuteRequest(
            command=command,
            operation_name="read_file",
            arguments={"path": request.path, "max_bytes": request.max_bytes},
            cwd=workspace,
            timeout_seconds=timeout_seconds,
            retry_mode="retry_safe",
        )
    )
    if result.exit_code == FILE_NOT_FOUND_EXIT_CODE:
        raise FileNotFoundError(request.path)
    if result.exit_code != 0:
        raise RuntimeError(f"{provider} read_file failed: {result.stderr or result.stdout}")
    content = result.stdout.strip()
    return SandboxReadFileResult(
        content_base64=content,
        size_bytes=len(base64.b64decode(content.encode("ascii"), validate=True)),
    )


def root_session_digest(execution_id: str) -> str:
    """Hash of the Workflow ID that a Sandbox name carries, binding the Sandbox to the Session that created it."""
    return hashlib.sha256(execution_id.encode()).hexdigest()


def sandbox_name(prefix: str, identity: SandboxProvisioningIdentity, *, max_length: int) -> str:
    """The name of a sandbox this Workflow creates, carrying the hash of its Workflow ID, which is its Session ID."""
    execution_id = workflows.get_execution_id() or hashlib.sha256(str(time.time_ns()).encode()).hexdigest()
    # Hash the execution id so truncation cannot collapse distinct executions onto one name.
    root_session_hash = root_session_digest(execution_id)[:ROOT_SESSION_HASH_LENGTH]
    suffix = f"{root_session_hash}-g{identity.generation}-a{identity.attempt}"
    prefix_budget = max_length - len(suffix) - 1
    return f"{prefix[:prefix_budget].rstrip('-')}-{suffix}"


def is_named_for_root_session(name: str, root_session_id: UUID) -> bool:
    """Whether `sandbox_name` named this sandbox in the Workflow of `root_session_id`."""
    digest = root_session_digest(str(root_session_id))
    return re.fullmatch(rf".*-{digest[:ROOT_SESSION_HASH_LENGTH]}-g\d+-a\d+", name, flags=re.DOTALL) is not None


async def open_borrowed_managed_sandbox(
    authored: contracts.Sandbox,
    host: "AgentsSdkSandbox",
    *,
    execution: SandboxExecution,
    restored: SandboxContinuation | None,
    bash_max_timeout: DeclaredBashMaxTimeout,
    attach: Callable[[], Awaitable[JsonObject]],
    provider: str,
) -> SandboxResource:
    """Open a child Session on its root's managed Sandbox through the root's open path.

    The child gets the same driver, Sandbox Proxy and command preparation as the root, from the same
    authored binding. Only ownership differs: the child never runs the Sandbox's lifecycle hooks and
    never deletes it. A first open calls `attach`, which looks the Sandbox up and refuses one its root
    did not provision; a continued child reopens from its own carried state, like a continued root,
    since only an attach that passed that check produced it.
    """

    if not isinstance(authored, contracts.MistralSandbox) or not isinstance(host.definition, CustomSandboxDefinition):
        raise ValueError(f"Borrowed {provider} Sandbox requires a {provider} worker binding")
    if restored is None or restored.provider_state is None:
        restored = SandboxContinuation(
            sandbox=ReadySandbox(generation=1, attempt=1, provider_state=await attach()),
            session_started=True,
        )
    # Opening from a ready continuation reattaches the root's sandbox; the child never provisions.
    return await SandboxResource.open(
        host.definition.model_copy(update={"hooks": (), "delete_on_cleanup": False}),
        execution=execution,
        config=host.config,
        restored=restored,
        host=host,
        bash_max_timeout=bash_max_timeout,
        replace_on_loss=False,
    )


class SandboxProxyDefinition(RuntimeModel):
    integrations: tuple[SandboxProxyIntegration, ...]

    @model_validator(mode="before")
    @classmethod
    def read_legacy_github_config(cls, data: object) -> object:
        """Accept proxy definitions persisted before integrations were introduced."""

        if not isinstance(data, Mapping) or "integrations" in data:
            return data
        legacy_fields = {
            "repo_whitelist",
            "all_accessible_repos",
            "ttl_seconds",
            "github_host",
        }
        if not any(field in data for field in legacy_fields):
            return data
        promoted = {key: value for key, value in data.items() if key not in legacy_fields}
        promoted["integrations"] = (
            {
                "type": "github",
                "repo_whitelist": data.get("repo_whitelist", ()),
                "all_accessible_repos": data.get("all_accessible_repos", False),
                "ttl_seconds": data.get("ttl_seconds", 3600),
                "host": data.get("github_host", "github.com"),
            },
        )
        return promoted


class SandboxProxyResult(RuntimeModel):
    expires_at: int


class SandboxProxyDriver(Protocol):
    """The driver calls the Sandbox Proxy resource makes."""

    async def delete(self) -> None: ...

    async def configure_proxy(self, integration: SandboxProxyIntegration) -> int: ...

    async def renew_proxy(self, integration: SandboxProxyIntegration) -> int: ...


def seconds_since(started_at: float) -> float:
    """Seconds since `started_at`, an epoch timestamp, for a duration metric."""
    return max(determinism.now().timestamp() - started_at, 0.0)


def _epoch_seconds() -> int:
    return int(determinism.now().timestamp())


class SandboxProxyResource:
    def __init__(
        self,
        definition: SandboxProxyDefinition,
        driver: SandboxProxyDriver,
        *,
        now: Callable[[], int] = _epoch_seconds,
    ) -> None:
        effects = tuple(
            _SandboxProxyIntegrationEffects(integration=integration, driver=driver)
            for integration in definition.integrations
        )
        self._lifecycle = SandboxProxyLifecycle(
            effects=effects,
            delete=driver.delete,
            now=now,
            preserve_error=is_sandbox_lost_error,
            is_refusal=is_bootstrap_refusal,
        )
        self._integrations = definition.integrations

    async def configure(self) -> None:
        await self._lifecycle.initialize_new_sandbox()

    def attach_existing_sandbox(self) -> None:
        self._lifecycle.attach_existing_sandbox()

    async def renew_if_needed(self) -> None:
        await self._lifecycle.before_execute()

    def prepare_command(self, command: str) -> str:
        return with_proxy_environment(self._integrations, command)


class _SandboxProxyIntegrationEffects(SandboxProxyEffects):
    def __init__(
        self,
        *,
        integration: SandboxProxyIntegration,
        driver: SandboxProxyDriver,
    ) -> None:
        self._integration = integration
        self._driver = driver

    async def setup(self) -> int:
        return await self._driver.configure_proxy(self._integration)

    async def renew(self) -> int:
        return await self._driver.renew_proxy(self._integration)


__all__ = [
    "FILE_NOT_FOUND_EXIT_CODE",
    "ManagedSandboxBackend",
    "ManagedSandboxDriver",
    "PROXY_SETUP_TIMEOUT_SECONDS",
    "READ_FILE_PROGRAM",
    "RESTORED_FROM_STATE_KEY",
    "ROOT_SESSION_HASH_LENGTH",
    "SANDBOX_BORROW_REFUSED_ERROR_TYPE",
    "SandboxProxyDefinition",
    "SandboxProxyDriver",
    "SandboxProxyResource",
    "SandboxProxyResult",
    "is_named_for_root_session",
    "refuse_other_provider_reference",
    "managed_files_root",
    "managed_files_roots",
    "open_borrowed_managed_sandbox",
    "read_file",
    "restored_from",
    "root_session_digest",
    "sandbox_name",
    "seconds_since",
]
