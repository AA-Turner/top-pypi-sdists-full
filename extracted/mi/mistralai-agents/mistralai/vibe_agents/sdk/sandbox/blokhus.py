"""Experimental Blokhus sandbox: ``BlokhusSandbox`` and its driver and activities.

Public only as ``mistralai.agents.experimental.BlokhusSandbox``. It lives next to ``koyeb.py``, outside
``experimental/``, so its serialized type key survives the class graduating. The worker's capability
access imports this module at load for its connection type, which also registers its activities.
The Blokhus SDK itself is imported lazily, so this module loads without it.
"""

import asyncio
import gzip
import importlib.metadata
import inspect
import ipaddress
import re
import shlex
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import aclosing, asynccontextmanager, suppress
from datetime import timedelta
from typing import TYPE_CHECKING, Annotated, Any, Literal, Self, cast
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    JsonValue,
    StringConstraints,
    TypeAdapter,
    field_validator,
    model_validator,
)
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe.harness import sandbox_helpers
from mistralai.vibe.harness.runtime.agents.models import BlokhusRootSandboxReference, RootSandboxReference
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import sealable_activity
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
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.model import RuntimeModel
from mistralai.vibe.harness.runtime.sandbox import (
    DEFAULT_WORKSPACE,
    SANDBOX_FILES_ROOT,
    FileSource,
    JsonObject,
    SandboxCheckpointing,
    SandboxCheckpointRequest,
    SandboxContinuation,
    SandboxDriver,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxExecution,
    SandboxPartialResults,
    SandboxPartialResultsReader,
    SandboxPausing,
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
    KoyebSandboxRuntimeSettings,
    mistral_token_provider,
    other_install_api_root,
)
from mistralai.vibe_agents.sdk.authoring import contracts, determinism
from mistralai.vibe_agents.sdk.authoring.errors import AgentsError
from mistralai.vibe_agents.sdk.sandbox.blokhus_volumes import (
    VOLUMES,
    BlokhusVolume,
    VolumeMounts,
    Volumes,
    volume_create_deadline,
    volume_expiry_of,
    volume_mount_refusal,
    volume_mounts,
    volume_names,
    volume_ttl_seconds,
)
from mistralai.vibe_agents.sdk.sandbox.bootstrap import (
    SandboxBootstrapError,
    SandboxBootstrapRefusedError,
    SandboxProxyBootstrapClient,
    refusal_for_temporal,
)
from mistralai.vibe_agents.sdk.sandbox.file_materialization import file_materialization_from_source
from mistralai.vibe_agents.sdk.sandbox.file_upload import extract_files_command, upload_parts, upload_prefix
from mistralai.vibe_agents.sdk.sandbox.instance_types import INSTANCE_TYPES, with_runtime_memory_limits
from mistralai.vibe_agents.sdk.sandbox.managed import (
    BLOKHUS_DELETE_ACTIVITY_NAME,
    PROXY_SETUP_TIMEOUT_SECONDS,
    RESTORED_FROM_STATE_KEY,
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
    restored_from,
    sandbox_follows_session,
    sandbox_name,
    sandbox_ttl_seconds,
    seconds_since,
)
from mistralai.vibe_agents.sdk.sandbox.metrics import (
    NOOP_SANDBOX_METRICS,
    SandboxCreateSource,
    SandboxKind,
    SandboxMetrics,
    is_cancellation,
    sandbox_create_failure_reason,
)
from mistralai.vibe_agents.sdk.sandbox.proxy_env_file import PROXY_RUNTIME_DIR
from mistralai.vibe_agents.sdk.sandbox.proxy_environment import bootstrap_command, mask_proxy_tokens
from mistralai.vibe_agents.sdk.sandbox.proxy_integrations import SandboxProxyIntegration, proxy_integrations
from mistralai.vibe_agents.sdk.sandbox.proxy_lifecycle import SandboxProxyIdentity
from mistralai.vibe_agents.sdk.sandbox.refusal import (
    MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE,
    SANDBOX_CREATE_REFUSED_ERROR_TYPE,
)

if TYPE_CHECKING:
    import aiohttp
    from blokhus import Command, ExecResult, Sandbox
    from blokhus import Sandbox as SdkSandbox

    from mistralai.vibe_agents.sdk.assembly.sandbox import AgentsSdkSandbox

logger = get_logger(__name__)

# A snapshot takes under a second when little changed, and tens of seconds while a command writes heavily.
_SNAPSHOT_ATTEMPT_TIMEOUT = timedelta(minutes=5)
_SNAPSHOT_KEY_METADATA = "agents_sdk_snapshot_key"
# Checkpoint metadata, to find a Session's checkpoints in Blokhus.
SESSION_METADATA_KEY = "agents_sdk_session_id"
GENERATION_METADATA_KEY = "agents_sdk_change_generation"
_ENSURE_WORKSPACE_COMMAND = f"mkdir -p {shlex.quote(DEFAULT_WORKSPACE)}"
_CHECKPOINT_TAG_PREFIX = "tag:"
# Sandbox Proxy tokens are bound to the user who started the sandbox, so a checkpoint that other users' sandboxes
# start from must hold none: no Sandbox Proxy folder, and no git setting that sends requests through the proxy.
_PROXY_STATE_FOUND_EXIT_CODE = 3
_NO_PROXY_STATE_COMMAND = (
    f"if test -e {shlex.quote(PROXY_RUNTIME_DIR)} || "
    "git config --global --get-regexp '^http\\.(.*\\.)?(proxy|extraheader)$' >/dev/null 2>&1; "
    f"then exit {_PROXY_STATE_FOUND_EXIT_CODE}; fi"
)
_DOCKER_READY_COMMAND = "for _ in $(seq 60); do docker info >/dev/null 2>&1 && exit 0; sleep 1; done; exit 1"
_TIMEOUT_EXIT_CODE = 124
_MISSING_CREDENTIAL = "BlokhusSandbox needs a service-account token or MISTRAL_API_KEY."
# A private host's full tailnet hostname, `<service>.<tailnet>.ts.net`: the only name Sandbox Proxy can be skipped
# for, since a bare service name does not say which tailnet it is on.
_TAILNET_HOSTNAME = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.){2}ts\.net", re.IGNORECASE | re.ASCII)


def _require_full_tailnet_hostnames(hosts: tuple[str, ...]) -> tuple[str, ...]:
    for host in hosts:
        if _TAILNET_HOSTNAME.fullmatch(host) is None:
            raise ValueError(
                f"BlokhusSandbox reaches private hosts on its tailnet only, each by its full hostname "
                f"'<service>.<tailnet>.ts.net', not {host!r}"
            )
    return hosts


PrivateHosts = Annotated[tuple[str, ...], AfterValidator(_require_full_tailnet_hostnames)]
_PRIVATE_HOSTS = TypeAdapter(PrivateHosts)
# Blokhus's own rule for a tag name, so a name it refuses fails when the agent is declared or its state is read.
_CheckpointTagName = Annotated[
    str, StringConstraints(max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*$")
]
_CHECKPOINT_TAG: TypeAdapter[str | None] = TypeAdapter(_CheckpointTagName | None)
# Keep in sync with the `blokhus` extra. From 0.214.0 the SDK reads no BLOKHUS_API_URL or BLOKHUS_API_KEY,
# so the worker token cannot be sent to a host the environment picks. 0.446 drops aiohttp and the `client`
# argument this module passes to `Sandbox.create` and `Sandbox.get`.
_BLOKHUS_SDK_VERSIONS = ">=0.214.0,<0.446"
# Outlives every retry of the create activity, which reuses the sandbox through its idempotency key.
_PROVISIONAL_TTL_SECONDS = (
    int((KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT * KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS).total_seconds()) + 30 * 60
)
# Caps the best-effort pause on a Docker fallback, so a slow Blokhus does not delay the empty sandbox.
_FALLBACK_PAUSE_TIMEOUT_SECONDS = 30
# Carried in metadata and as the create idempotency key, so the Koyeb app-name budget does not apply.
_SANDBOX_NAME_MAX_LENGTH = 64
# The Mistral Cloud instance types Blokhus offers, so a definition sized for MistralSandbox gets the same size on
# Blokhus: all but 2xlarge.
_INSTANCE_TYPES = {name: size for name, size in INSTANCE_TYPES.items() if name != "2xlarge"}


class BlokhusSandbox(contracts.MistralSandbox):
    """A sandbox Mistral runs for each session as a Blokhus microVM. Experimental.

    It works as ``MistralSandbox`` does: the same size, lifetime, network, setup script, Docker,
    Sandbox Proxy and subagent sharing, minus the options that only Mistral Cloud has. Install
    the experimental ``blokhus`` extra. On a Mistral-managed deployment, it authenticates with the
    deployment's service-account token, else with ``MISTRAL_API_KEY``.
    ``egress=EgressPolicy.custom(allow_cidrs=...)`` takes IPv4 ranges only.

    An option you leave out reads its default from the same ``AGENTS_SDK_MISTRAL_SANDBOX_<OPTION>``
    environment variables as ``MistralSandbox``.

    Args:
        image: The container image to run. Defaults to Mistral's public sandbox image.
        supports_background_processes: Whether the model can keep commands running in the background.
            Defaults to ``True`` when you leave out ``image`` and to ``False`` when you pass it.
        instance_type: The CPU, memory and disk of that Mistral Cloud instance type, such as
            ``"small"``, ``"medium"`` or ``"large"``. ``"2xlarge"`` is not offered. Defaults to ``"medium"``.
        name_prefix: The start of the sandbox's name. Defaults to ``"unknown"``.
        ttl_seconds: How long after its creation Blokhus deletes the sandbox, whatever happens.
            When neither this option nor its environment variable is set, a durable session's sandbox
            lives as long as the session can, as for ``MistralSandbox``. An in-process run's sandbox
            gets 24 hours.
        idle_timeout_seconds: The seconds without activity before the sandbox pauses; the next command
            or file transfer resumes it. Defaults to ``0``, which leaves it to the Blokhus deployment.
        default_exec_timeout_seconds: The time limit of a command that does not set its own.
            Defaults to ``30``.
        docker_daemon_enabled: Whether to start a Docker daemon in the sandbox. Defaults to ``False``.
        setup_script: A shell command run once after the sandbox starts.
        setup_script_timeout_seconds: The time limit of ``setup_script``. Defaults to ``300``.
        network: ``Network.none()``, the default, or ``Network.all()``.
        egress: ``EgressPolicy.custom(allow_cidrs=...)``, the IPv4 ranges to open on top of ``Network.none()``.
        header_bindings: ``GitHubBinding``, ``MistralApiBinding``, ``HeaderBinding`` and ``WorkspaceHeaderBindings``,
            which Sandbox Proxy serves, as for ``MistralSandbox``.
        pre_provisioned_sandbox_id: The ID of a running Blokhus sandbox to use instead of creating one.
        private_hosts: The private hosts that your organization's network lets the sandbox reach, over TLS, each
            by its full hostname ``"<service>.<tailnet>.ts.net"``, such as ``"grafana-mcp.example-tailnet.ts.net"``.
            They need a network: ``Network.all()`` or ``EgressPolicy.custom``. Blokhus refuses the sandbox if
            the caller's organization may not use that network, and a host the network does not grant to
            Blokhus sandboxes stays unreachable. Commands reach these hosts directly, not through Sandbox
            Proxy. Defaults to none.
        volumes: The volumes to mount, as ``BlokhusVolume`` entries, at most 16, each at its own path; every mount
            of one volume is read-only, or every one read-write. The worker's volume source issues their credentials
            as the session's user, and Blokhus mounts them on its node, so they need no network. A sandbox with
            volumes ends before those credentials expire. Not with ``pre_provisioned_sandbox_id``. Defaults to none.
        hooks: Sandbox hooks, as for ``MistralSandbox``.
        access: Who can use the sandbox, as for ``MistralSandbox``.
        limit_runtime_memory: As for ``MistralSandbox``.
        checkpoint_tag: A Blokhus checkpoint tag that points to a checkpoint of a sandbox where ``setup_script`` already
            ran, taken from a new sandbox with the resources of ``instance_type`` and Docker as
            ``docker_daemon_enabled`` that never ran Sandbox Proxy, never from an agent session's sandbox. A new sandbox
            starts from it and skips the script; the creation hooks still run. When the tag is missing, Blokhus refuses
            its checkpoint, or Docker does not run in it although ``docker_daemon_enabled`` is set, the sandbox starts
            empty and runs the script. A checkpoint that holds Sandbox Proxy files or git proxy settings fails the
            create. Needs ``setup_script``; not with ``pre_provisioned_sandbox_id`` or ``volumes``. Defaults to none.
    """

    _checkpoints_by_default = True

    def __init__(
        self,
        *,
        image: str | None = None,
        supports_background_processes: bool | None = None,
        instance_type: str | None = None,
        name_prefix: str | None = None,
        ttl_seconds: int | None = None,
        idle_timeout_seconds: int | None = None,
        default_exec_timeout_seconds: int | None = None,
        docker_daemon_enabled: bool | None = None,
        setup_script: str | None = None,
        setup_script_timeout_seconds: int | None = None,
        network: contracts.Network | None = None,
        egress: contracts.EgressPolicy | None = None,
        header_bindings: Sequence[contracts.SandboxHeaderBinding] = (),
        pre_provisioned_sandbox_id: str | None = None,
        private_hosts: Sequence[str] = (),
        volumes: Sequence[BlokhusVolume] = (),
        hooks: Sequence[contracts.SandboxHook] = (),
        access: contracts.SandboxAccess | None = None,
        limit_runtime_memory: bool = False,
        checkpoint_tag: str | None = None,
    ) -> None:
        self.private_hosts = tuple(private_hosts)
        self.volumes = tuple(volumes)
        self.checkpoint_tag = checkpoint_tag
        super().__init__(
            image=image,
            supports_background_processes=supports_background_processes,
            instance_type=instance_type,
            name_prefix=name_prefix,
            ttl_seconds=ttl_seconds,
            idle_timeout_seconds=idle_timeout_seconds,
            default_exec_timeout_seconds=default_exec_timeout_seconds,
            docker_daemon_enabled=docker_daemon_enabled,
            setup_script=setup_script,
            setup_script_timeout_seconds=setup_script_timeout_seconds,
            network=network,
            egress=egress,
            header_bindings=header_bindings,
            pre_provisioned_sandbox_id=pre_provisioned_sandbox_id,
            hooks=hooks,
            access=access,
        )
        # Set here, not passed on: MistralSandbox warns for it, and a name of agents.experimental does not warn.
        self._limit_runtime_memory = limit_runtime_memory
        # Fails at import, not at the first session: a Mistral Cloud-only size or an IPv6 range, also one
        # that came from AGENTS_SDK_MISTRAL_SANDBOX_* settings, raises a ValueError (pydantic's) here. Not the
        # proxy: a HeaderBinding's secret is known only once the agent binds it (bind_secret_origins), as for
        # MistralSandbox.
        BlokhusSandboxDefinition.from_authored(self, proxy=False)

    def _managed_backend(self) -> ManagedSandboxBackend:
        return BLOKHUS_BACKEND

    @property
    def _acts_for_session_user(self) -> bool:
        # The volume credentials are issued for the session's user, with its on-behalf-of execution token.
        return bool(self.volumes)

    def to_unified_state(self) -> dict[str, JsonValue]:
        return {
            **super().to_unified_state(),
            "private_hosts": list(self.private_hosts),
            # Names and paths only: the credentials are fetched when the sandbox is created.
            "volumes": [volume.model_dump(mode="json") for volume in self.volumes],
            # Left out when unset, so an SDK that does not know it still reads the state.
            **({} if self.checkpoint_tag is None else {"checkpoint_tag": self.checkpoint_tag}),
        }

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        values = dict(state)
        # Absent from the state of a sandbox serialized before the option existed.
        private_hosts = _PRIVATE_HOSTS.validate_python(values.pop("private_hosts", ()))
        volumes = VOLUMES.validate_python(values.pop("volumes", ()))
        checkpoint_tag = _CHECKPOINT_TAG.validate_python(values.pop("checkpoint_tag", None))
        restored = super().from_unified_state(values)
        restored.private_hosts = private_hosts
        restored.volumes = volumes
        restored.checkpoint_tag = checkpoint_tag
        return restored

    @classmethod
    def _restore(cls, **options: Any) -> Self:
        # The state carries every MistralSandbox option; the ones Blokhus does not take hold defaults.
        # Reading the constructor keeps one list of options, so a new one cannot be dropped on restore.
        accepted = inspect.signature(cls.__init__).parameters
        return cls(**{name: value for name, value in options.items() if name in accepted})


class BlokhusSandboxDefinition(RuntimeModel):
    """Serializable Blokhus configuration derived from SDK-owned authoring."""

    type: Literal["blokhus"] = "blokhus"
    image: str
    instance_type: str
    name_prefix: str
    ttl_seconds: Annotated[int, Field(ge=60)] = DEFAULT_SESSION_LIFETIME_SECONDS
    idle_timeout_seconds: Annotated[int, Field(ge=0)] = 0
    default_exec_timeout_seconds: Annotated[int, Field(ge=1)] = 30
    docker_daemon_enabled: bool = False
    setup_script: str | None = None
    setup_script_timeout_seconds: Annotated[
        int, Field(ge=1, le=int(KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT.total_seconds()))
    ] = 300
    egress: contracts.EgressPolicy = contracts.EgressPolicy()
    pre_provisioned_sandbox_id: str | None = None
    private_hosts: PrivateHosts = ()
    volumes: Volumes = ()
    proxy: SandboxProxyDefinition | None = None
    # Left out when off, so a worker that does not know it still reads the definition.
    limit_runtime_memory: bool = Field(default=False, exclude_if=lambda value: not value)
    # Left out when unset, for the same reason.
    checkpoint_tag: _CheckpointTagName | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="before")
    @classmethod
    def _drop_retired_empty_options(cls, data: Any) -> Any:
        # A definition in Workflow history from an earlier SDK may carry an option this version no longer has, left
        # at its empty default, as 1.2.0rc4's renamed volume list, or `tailnet_services` from 1.2.0rc2 on, on
        # every Blokhus sandbox. It changes nothing, so it is dropped; a retired option that holds a value is
        # still refused.
        if not isinstance(data, dict):
            return data
        return {
            key: value
            for key, value in data.items()
            if key in cls.model_fields or not (isinstance(value, list | tuple) and not value)
        }

    @field_validator("instance_type")
    @classmethod
    def _require_known_instance_type(cls, instance_type: str) -> str:
        if instance_type not in _INSTANCE_TYPES:
            raise ValueError(
                f"BlokhusSandbox does not size instance type {instance_type!r}; "
                f"pass one of {', '.join(_INSTANCE_TYPES)}"
            )
        return instance_type

    @field_validator("egress")
    @classmethod
    def _require_ipv4(cls, egress: contracts.EgressPolicy) -> contracts.EgressPolicy:
        if any(ipaddress.ip_network(cidr, strict=False).version != 4 for cidr in egress.allow_cidrs):
            raise ValueError("BlokhusSandbox opens IPv4 ranges only in EgressPolicy.custom")
        return egress

    @model_validator(mode="after")
    def _require_a_new_sandbox_for_volumes(self) -> Self:
        if self.volumes and self.pre_provisioned_sandbox_id is not None:
            raise ValueError(
                "BlokhusSandbox mounts volumes only in a sandbox it creates, not a pre_provisioned_sandbox_id"
            )
        return self

    @model_validator(mode="after")
    def _require_a_setup_script_for_the_checkpoint_tag(self) -> Self:
        if self.checkpoint_tag is None:
            return self
        if self.setup_script is None:
            raise ValueError("BlokhusSandbox runs setup_script when checkpoint_tag is missing: pass a setup_script")
        if self.pre_provisioned_sandbox_id is not None:
            raise ValueError("BlokhusSandbox starts from checkpoint_tag only a sandbox it creates")
        if self.volumes:
            raise ValueError("BlokhusSandbox does not start a sandbox with volumes from checkpoint_tag")
        return self

    @model_validator(mode="after")
    def _require_network_for_private_hosts(self) -> Self:
        if self.private_hosts and self.egress.mode == "block_all":
            raise ValueError(
                "BlokhusSandbox reaches private_hosts only with a network: "
                "pass network=Network.all() or egress=EgressPolicy.custom(...)"
            )
        return self

    @classmethod
    def from_authored(cls, authored: contracts.MistralSandbox, *, proxy: bool = True) -> "BlokhusSandboxDefinition":
        """The definition of ``authored``, with its Sandbox Proxy integrations unless ``proxy`` is ``False``."""
        return cls(
            image=authored.image,
            instance_type=authored.instance_type,
            name_prefix=authored.name_prefix,
            ttl_seconds=authored.ttl_seconds,
            idle_timeout_seconds=authored.idle_timeout_seconds,
            default_exec_timeout_seconds=authored.default_exec_timeout_seconds,
            docker_daemon_enabled=authored.docker_daemon_enabled,
            setup_script=authored.setup_script,
            setup_script_timeout_seconds=authored.setup_script_timeout_seconds,
            egress=authored.egress_policy,
            pre_provisioned_sandbox_id=authored.pre_provisioned_sandbox_id,
            private_hosts=authored.private_hosts if isinstance(authored, BlokhusSandbox) else (),
            volumes=authored.volumes if isinstance(authored, BlokhusSandbox) else (),
            limit_runtime_memory=authored._limit_runtime_memory,
            checkpoint_tag=authored.checkpoint_tag if isinstance(authored, BlokhusSandbox) else None,
            proxy=SandboxProxyDefinition(
                integrations=proxy_integrations(
                    authored.header_bindings, authored._session_git_access, authored.secret_origins
                )
            )
            if proxy and authored._serves_sandbox_proxy
            else None,
        )


class BlokhusSandboxDriver(SandboxDriver, SandboxPartialResultsReader, SandboxCheckpointing, SandboxPausing):
    reads_partial_results: Literal[True] = True

    def __init__(
        self,
        authored: contracts.MistralSandbox | BlokhusSandboxDefinition,
        restored_state: JsonObject | None,
        *,
        metrics: SandboxMetrics = NOOP_SANDBOX_METRICS,
        delete_at_unix_seconds: float | None = None,
    ) -> None:
        self._metrics = metrics
        self._definition = (
            authored
            if isinstance(authored, BlokhusSandboxDefinition)
            else BlokhusSandboxDefinition.from_authored(authored)
        )
        # When set, every sandbox this driver creates, a replacement included, ends at this time
        # instead of a fixed lifetime after its creation.
        self._delete_at_unix_seconds = delete_at_unix_seconds
        self._state = dict(restored_state or {})
        self._proxy: SandboxProxyResource | None = None
        # The sandbox already holds what setup_script does: a claimed pre-provisioned one, or one from checkpoint_tag.
        self._set_up = False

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
        if not isinstance(sandbox_id, str):
            raise RuntimeError("Created Blokhus Sandbox has no sandbox identity")
        return BlokhusRootSandboxReference(provider="blokhus", sandbox_id=sandbox_id, workdir=self.workspace)

    async def confirm_present(self) -> None:
        """Before lending: ask Blokhus whether the sandbox is gone; only a confirmed absence raises."""

        sandbox_id = self._state.get("sandbox_id")
        if not isinstance(sandbox_id, str):
            return
        await _blokhus_confirm_present(BlokhusPresenceRequest(sandbox_id=sandbox_id))

    @property
    def sandbox_id(self) -> str | None:
        sandbox_id = self._state.get("sandbox_id")
        return sandbox_id if isinstance(sandbox_id, str) else None

    @property
    def restored_from(self) -> str | None:
        return restored_from(self._state)

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        await self._create(identity, None)

    async def create_from_checkpoint(self, identity: SandboxProvisioningIdentity, checkpoint_id: str) -> None:
        await self._create(identity, checkpoint_id)

    async def _create(self, identity: SandboxProvisioningIdentity, checkpoint_id: str | None) -> None:
        if self._state.get("sandbox_id") is not None:
            await self.attach()
            return
        requested_at = determinism.now().timestamp()
        ttl_seconds = sandbox_ttl_seconds(self._definition.ttl_seconds, self._delete_at_unix_seconds, requested_at)
        checkpoint_id = self._checkpoint_to_restore(checkpoint_id)
        tag = self._definition.checkpoint_tag
        # A restore of the Session's own checkpoint comes first: it holds the Session's changes too.
        starts_from_tag = checkpoint_id is None and tag is not None
        if starts_from_tag:
            checkpoint_id = f"{_CHECKPOINT_TAG_PREFIX}{tag}"
        try:
            result = await _blokhus_create(
                BlokhusCreateRequest(
                    definition=self._definition.model_copy(
                        update={
                            "proxy": None,
                            "setup_script": None,
                            "checkpoint_tag": None,
                            "ttl_seconds": ttl_seconds,
                        }
                    ),
                    name=sandbox_name(self._definition.name_prefix, identity, max_length=_SANDBOX_NAME_MAX_LENGTH),
                    checkpoint_id=checkpoint_id,
                )
            )
        except Exception as error:
            if not is_cancellation(error):
                self._metrics.record_sandbox_create(
                    sandbox="blokhus",
                    source="unknown",
                    outcome="failure",
                    reason=sandbox_create_failure_reason(error),
                    replacement=identity.generation > 1,
                    duration_seconds=seconds_since(requested_at),
                )
            raise
        self._metrics.record_sandbox_create(
            sandbox="blokhus",
            source=_create_source(result, starts_from_tag=starts_from_tag),
            outcome="success",
            reason="none",
            replacement=identity.generation > 1,
            duration_seconds=seconds_since(requested_at),
        )
        self._state = result.state
        if starts_from_tag:
            # Not a restore of this Session's sandbox: unlike after one, the creation hooks run.
            self._set_up = self._state.pop(RESTORED_FROM_STATE_KEY, None) is not None
            return
        self._set_up = result.claimed

    def _checkpoint_to_restore(self, checkpoint_id: str | None) -> str | None:
        if checkpoint_id is not None and self._definition.volumes:
            # A restore remounts the checkpoint's volumes, with credentials the volume source must issue anew;
            # until that is built, a sandbox with volumes starts empty.
            logger.warning("blokhus_restore_skipped_for_volumes", volumes=volume_names(self._definition.volumes))
            return None
        return checkpoint_id

    async def attach(self) -> None:
        if self._state.get("sandbox_id") is None:
            raise RuntimeError("Blokhus Sandbox has no restored state to attach to")
        await self._open_proxy(configure=False)

    async def configure_new_proxy(self) -> None:
        await self._open_proxy(configure=True)

    async def run_setup_script(self) -> None:
        script = self._definition.setup_script
        # A restored sandbox holds what the script produced on the sandbox it was saved from.
        if not script or self._set_up or restored_from(self._state) is not None:
            return
        await _blokhus_run_setup_script(
            BlokhusSetupScriptRequest(
                state=self._state,
                script=script,
                timeout_seconds=self._definition.setup_script_timeout_seconds,
            )
        )

    async def checkpoint(self, request: SandboxCheckpointRequest) -> str:
        result = await _blokhus_snapshot(
            BlokhusSnapshotRequest(
                sandbox_id=self._require_sandbox_id(),
                idempotency_key=request.idempotency_key,
                metadata={
                    SESSION_METADATA_KEY: request.session_id,
                    GENERATION_METADATA_KEY: str(request.change_generation),
                },
            )
        )
        return result.checkpoint_id

    async def pause(self) -> str:
        """Pause rather than delete: deleting a Blokhus sandbox expires its checkpoints 10 minutes later, while a
        paused one keeps the checkpoint it is paused on."""

        # TODO(checkpoint-ttl): Blokhus deletes a checkpoint, with a sandbox paused on it, 7 days after it is taken,
        # so a Session idle 7 days after its last change loses its files. A checkpoint tag, or a longer TTL from
        # Blokhus, would keep them.
        result = await _blokhus_pause(BlokhusPauseRequest(sandbox_id=self._require_sandbox_id()))
        return result.checkpoint_id

    async def resume(self) -> None:
        await _blokhus_resume(BlokhusPauseRequest(sandbox_id=self._require_sandbox_id()))

    def _require_sandbox_id(self) -> str:
        sandbox_id = self.sandbox_id
        if sandbox_id is None:
            raise RuntimeError("Blokhus sandbox is not created")
        return sandbox_id

    async def delete(self) -> None:
        if not isinstance(self._state.get("sandbox_id"), str):
            return
        await _blokhus_delete(BlokhusStateRequest(state=self._state))
        self._state = {}

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        started_at = determinism.now().timestamp()
        try:
            result = await self._execute(request)
        except Exception as error:
            if not is_cancellation(error):
                self._metrics.record_sandbox_exec(
                    sandbox="blokhus", outcome="error", duration_seconds=seconds_since(started_at)
                )
            raise
        self._metrics.record_sandbox_exec(
            sandbox="blokhus",
            outcome="success" if result.exit_code == 0 else "nonzero_exit",
            duration_seconds=seconds_since(started_at),
        )
        return result

    async def _execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        command = request.command
        if request.operation_name != "sandbox_proxy":
            await self.ensure_proxy_credentials()
            if self._proxy is not None:
                if self._definition.private_hosts:
                    command = _bypass_proxy_for(command, self._definition.private_hosts)
                command = self._proxy.prepare_command(command)
        execute = _blokhus_execute_once if request.retry_mode == "at_most_once" else _blokhus_execute
        return await execute(
            BlokhusExecuteRequest(
                state=self._state,
                command=command,
                cwd=request.cwd,
                timeout_seconds=require_sandbox_execute_timeout(
                    request.timeout_seconds or self._definition.default_exec_timeout_seconds
                ),
                env=request.env,
                partial_results=command_tool_result_target(),
            )
        )

    async def ensure_proxy_credentials(self) -> None:
        if self._proxy is not None:
            await self._proxy.renew_if_needed()

    async def configure_proxy(self, integration: SandboxProxyIntegration) -> int:
        result = await _blokhus_configure_proxy(
            BlokhusProxyRequest(operation="setup", state=self._state, integration=integration)
        )
        return result.expires_at

    async def renew_proxy(self, integration: SandboxProxyIntegration) -> int:
        result = await _blokhus_configure_proxy(
            BlokhusProxyRequest(operation="renewal", state=self._state, integration=integration)
        )
        return result.expires_at

    @property
    def files_root(self) -> str:
        return SANDBOX_FILES_ROOT

    def resolve_files_root(self, namespace: str) -> str:
        return managed_files_root(namespace)

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        if not isinstance(self._state.get("sandbox_id"), str):
            raise RuntimeError("Blokhus sandbox is not created")
        root = self.resolve_files_root(request.root)
        result = await _blokhus_write_files(
            BlokhusWriteFilesRequest(state=self._state, root=root, source=request.source, replace=request.replace)
        )
        return SandboxWriteFilesResult(root=result.root, source_result=result.source_result)

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        return await read_file(
            self.execute,
            request,
            workspace=self.workspace,
            timeout_seconds=self._definition.default_exec_timeout_seconds,
            provider="Blokhus",
        )

    async def _open_proxy(self, *, configure: bool) -> None:
        if self._definition.proxy is None:
            return
        self._proxy = SandboxProxyResource(self._definition.proxy, self)
        if configure:
            await self._proxy.configure()
        else:
            self._proxy.attach_existing_sandbox()


async def open_borrowed_blokhus_sandbox(
    reference: RootSandboxReference,
    authored: contracts.Sandbox,
    host: "AgentsSdkSandbox",
    *,
    execution: SandboxExecution,
    root_session_id: UUID,
    restored: SandboxContinuation | None,
    bash_max_timeout: DeclaredBashMaxTimeout,
) -> SandboxResource:
    """Open a child Session on its root's Blokhus Sandbox; the child never deletes it.

    A first open refuses a Sandbox its root did not provision, as the Koyeb path does.
    """
    if not isinstance(reference, BlokhusRootSandboxReference):
        refuse_other_provider_reference("Blokhus")

    async def attach() -> JsonObject:
        attached = await _blokhus_attach(
            BlokhusAttachRequest(
                sandbox_id=reference.sandbox_id,
                root_session_id=root_session_id,
                # From the worker's own binding, never from the child's start input.
                pre_provisioned_sandbox_id=authored.pre_provisioned_sandbox_id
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
        provider="Blokhus",
    )


class BlokhusCapabilitySandbox(BaseModel):
    """Connection material for the sandbox the Workflow already opened, for a capability activity."""

    type: Literal["blokhus"] = "blokhus"
    definition: BlokhusSandboxDefinition
    state: dict[str, JsonValue] = Field(repr=False)
    generation: int = Field(default=1, ge=1)
    propagate_sandbox_loss: bool = False

    @model_validator(mode="after")
    def require_existing_sandbox(self) -> Self:
        if not isinstance(self.state.get("sandbox_id"), str):
            raise ValueError("Blokhus capability access requires an existing session sandbox")
        return self

    @classmethod
    def connect(
        cls,
        authored: BlokhusSandbox,
        state: dict[str, JsonValue],
        *,
        generation: int,
        propagate_sandbox_loss: bool = False,
    ) -> Self:
        # The Workflow-owned driver renews proxy credentials before scheduling the activity;
        # reconnecting must not renew them a second time.
        return cls(
            definition=BlokhusSandboxDefinition.from_authored(authored, proxy=False),
            state=state,
            generation=generation,
            propagate_sandbox_loss=propagate_sandbox_loss,
        )

    async def attach(self) -> "BlokhusSandboxDriver":
        driver = BlokhusSandboxDriver(self.definition, self.state)
        await driver.attach()
        return driver


class BlokhusCreateRequest(RuntimeModel):
    definition: BlokhusSandboxDefinition
    name: str
    # A checkpoint to create the sandbox from: it keeps the checkpoint's image and files.
    checkpoint_id: str | None = None


class BlokhusCreateResult(RuntimeModel):
    state: JsonObject
    claimed: bool = False


class BlokhusSnapshotRequest(RuntimeModel):
    sandbox_id: str = Field(min_length=1)
    # Stable across this activity's retries, so that a retry gets the checkpoint the first attempt took.
    idempotency_key: str = Field(min_length=1)
    # Merged over the sandbox's own metadata on the checkpoint.
    metadata: dict[str, str] = Field(default_factory=dict)


class BlokhusSnapshotResult(RuntimeModel):
    checkpoint_id: str


class BlokhusPauseRequest(RuntimeModel):
    sandbox_id: str = Field(min_length=1)


class BlokhusAttachRequest(RuntimeModel):
    """A child's request to borrow a root's Sandbox. Nothing here is trusted until the attach checks it
    against what Blokhus reports for the sandbox."""

    sandbox_id: str = Field(min_length=1)
    root_session_id: UUID
    pre_provisioned_sandbox_id: str | None = None


class BlokhusStateRequest(RuntimeModel):
    state: JsonObject


class BlokhusPresenceRequest(RuntimeModel):
    sandbox_id: str


class BlokhusSetupScriptRequest(RuntimeModel):
    state: JsonObject
    script: str
    timeout_seconds: Annotated[int, Field(ge=1)]


class BlokhusExecuteRequest(RuntimeModel):
    state: JsonObject
    command: str
    cwd: str
    timeout_seconds: Annotated[int, Field(ge=1)]
    env: dict[str, str] = Field(default_factory=dict)
    partial_results: WorkflowToolResultTarget | None = Field(default=None, exclude_if=lambda target: target is None)


class BlokhusWriteFilesRequest(RuntimeModel):
    state: JsonObject
    root: str
    source: FileSource
    replace: bool = False


class BlokhusWriteFilesResult(RuntimeModel):
    root: str
    source_result: JsonValue = None
    # False for an empty publication, which writes nothing to the sandbox.
    wrote: bool = True


class BlokhusProxyRequest(RuntimeModel):
    operation: Literal["setup", "renewal"]
    state: JsonObject
    integration: SandboxProxyIntegration


def blokhus_sdk_available() -> bool:
    """Whether mistralai-blokhus is installed at a version this driver supports."""
    try:
        import blokhus  # noqa: F401, PLC0415
    except ImportError as error:
        if error.name == "blokhus":
            return False
        raise
    from packaging.specifiers import SpecifierSet  # noqa: PLC0415
    from packaging.version import InvalidVersion, Version  # noqa: PLC0415

    try:
        version = Version(importlib.metadata.version("mistralai-blokhus"))
    except (importlib.metadata.PackageNotFoundError, InvalidVersion):
        return False
    # Prereleases such as 0.214.0rc1 sort below 0.214.0, and the specifier excludes them.
    return version in SpecifierSet(_BLOKHUS_SDK_VERSIONS)


def _require_blokhus_sdk() -> type["Sandbox"]:
    if not blokhus_sdk_available():
        # A Session start checks this before it creates the sandbox; this covers any other path. Callers run
        # it outside their `except Exception`, whose handlers import blokhus and would replace this message.
        raise AgentsError(preflight.missing_sandbox_extra("BlokhusSandbox", "blokhus"))
    from blokhus import Sandbox  # noqa: PLC0415

    return Sandbox


def _bypass_proxy_for(command: str, private_hosts: Sequence[str]) -> str:
    """``command``, sending the listed tailnet hosts direct instead of to Sandbox Proxy.

    Blokhus routes the sandbox's tailnet services itself. Sandbox Proxy cannot reach them, and the
    proxy environment sourced before each command sends every other HTTP(S) request to it, other tailnet
    hosts included.
    """

    hosts = shlex.quote(",".join(private_hosts))
    return f'export NO_PROXY="${{NO_PROXY:+$NO_PROXY,}}"{hosts} no_proxy="${{no_proxy:+$no_proxy,}}"{hosts}\n{command}'


def _is_gone(error: BaseException) -> bool:
    from blokhus import SandboxNotFound, SandboxSDKError  # noqa: PLC0415

    return isinstance(error, SandboxSDKError) and isinstance(error.detail, SandboxNotFound)


# One session per event loop, for that loop's life.
_CLIENTS: "dict[asyncio.AbstractEventLoop, aiohttp.ClientSession]" = {}


def _blokhus_client() -> dict[str, Any]:
    """The credential and session for a Blokhus SDK call, authenticated as the worker.

    The token is read on every call, because a service-account token rotates. The session is the
    worker's: the SDK pools one per configuration, token included, and frees it only when its
    sandbox closes, so each rotation would leak one.
    """
    import aiohttp  # noqa: PLC0415
    from blokhus.models import ClientConfig  # noqa: PLC0415

    provider = mistral_token_provider()
    if provider is None:
        raise ApplicationError(_MISSING_CREDENTIAL, type=MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE, non_retryable=True)
    # The key goes where every other call of the SDK goes: on another install, to its own Blokhus route.
    install = other_install_api_root()
    base_url = {} if install is None else {"base_url": f"{install}/v1/blokhus"}
    config = ClientConfig(api_key=provider.get_token(), **base_url)
    # A session holds its loop, so a closed loop's entry is dropped here rather than by a weak key.
    for closed in [loop for loop in _CLIENTS if loop.is_closed()]:
        del _CLIENTS[closed]
    loop = asyncio.get_running_loop()
    client = _CLIENTS.get(loop)
    if client is None or client.closed:
        # The SDK's own session settings; the key is sent per request, never stored on the session.
        connect = min(config.request_timeout_s, config.connect_timeout_s)
        client = _CLIENTS[loop] = aiohttp.ClientSession(
            base_url=f"{config.base_url.rstrip('/')}/",
            cookie_jar=aiohttp.DummyCookieJar(),
            timeout=aiohttp.ClientTimeout(
                total=None, connect=connect, sock_connect=connect, sock_read=config.node_recovery_timeout_s
            ),
            connector=aiohttp.TCPConnector(limit=0, limit_per_host=0),
        )
    return {"client": client, "config": config}


_REQUEST_REFUSED_ERROR_TYPE = "BlokhusRequestRefusedError"


def _refusal(error: BaseException, *, refused_type: str = SANDBOX_CREATE_REFUSED_ERROR_TYPE) -> ApplicationError | None:
    """The non-retryable error for a request Blokhus refused for good, or None if a retry can help."""
    from blokhus import ApiError, SandboxSDKError  # noqa: PLC0415

    if not isinstance(error, SandboxSDKError) or not isinstance(error.detail, ApiError) or error.transient:
        return None
    status = error.detail.status
    if not 400 <= status < 500 or status == 409:
        return None
    reason = error.detail.message or f"HTTP {status}"
    if status in (401, 403):
        return ApplicationError(
            f"Your organization has no access to BlokhusSandbox: {reason}",
            type=MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE,
            non_retryable=True,
        )
    return ApplicationError(f"Blokhus refused the request: {reason}", type=refused_type, non_retryable=True)


async def _get_sandbox(state: JsonObject) -> "Sandbox":
    sandbox_id = state.get("sandbox_id")
    if not isinstance(sandbox_id, str):
        raise RuntimeError("Blokhus sandbox state is incomplete")
    Sandbox = _require_blokhus_sdk()
    try:
        return await Sandbox.get(sandbox_id, **_blokhus_client())
    except Exception as error:
        if _is_gone(error):
            raise WorkflowSandboxLostError("Blokhus sandbox no longer exists") from error
        if (refused := _refusal(error)) is not None:
            raise refused from error
        raise


@asynccontextmanager
async def _final_sandbox_loss() -> AsyncIterator[None]:
    """Fail the activity at once, without retries, once Blokhus confirms its sandbox is gone or refuses a request.

    The harness turns a loss into a `sandbox_lost` tool failure; a gone sandbox never comes back. A refusal
    (401, 403 or another permanent 4xx) would be refused again on every retry.
    """
    try:
        yield
    except WorkflowSandboxLostError as error:
        raise ApplicationError(str(error), type=WorkflowSandboxLostError.__name__, non_retryable=True) from error
    except Exception as error:
        if _is_gone(error):
            raise ApplicationError(
                "Blokhus sandbox no longer exists", type=WorkflowSandboxLostError.__name__, non_retryable=True
            ) from error
        if (refused := _refusal(error, refused_type=_REQUEST_REFUSED_ERROR_TYPE)) is not None:
            raise refused from error
        raise


async def _exec(
    sandbox: "Sandbox",
    command: str,
    *,
    cwd: str | None,
    env: dict[str, str] | None,
    timeout: int,
    partial_results: SandboxPartialResults | None = None,
) -> "ExecResult":
    result = await _exec_unmasked(sandbox, command, cwd=cwd, env=env, timeout=timeout, partial_results=partial_results)
    return result.model_copy(
        update={"stdout": mask_proxy_tokens(result.stdout), "stderr": mask_proxy_tokens(result.stderr)}
    )


async def _exec_unmasked(
    sandbox: "Sandbox",
    command: str,
    *,
    cwd: str | None,
    env: dict[str, str] | None,
    timeout: int,
    partial_results: SandboxPartialResults | None,
) -> "ExecResult":
    from blokhus import ExecResult, ExecTimeout, OutputLost, SandboxSDKError  # noqa: PLC0415

    try:
        handle = sandbox.commands.exec(command, cwd=cwd, env=env, timeout_ms=timeout * 1000)
        if partial_results is None:
            return await handle
        return await _wait_showing_partial_results(sandbox, handle, partial_results)
    except SandboxSDKError as error:
        if isinstance(error.detail, ExecTimeout):
            # The helper's frames first, so the note does not follow the blank line one leaves.
            seen = sandbox_helpers.partial_result_frames.remove_frames(error.detail.stderr)
            stderr = f"{seen}\nBlokhus sandbox command timed out after {timeout}s".lstrip("\n")
            return ExecResult(stdout=error.detail.stdout, stderr=stderr, exit_code=_TIMEOUT_EXIT_CODE)
        # The command finished, so its exit code stands; only part of its output was dropped.
        if isinstance(error.detail, OutputLost):
            return ExecResult(
                stdout=error.detail.stdout,
                stderr=error.detail.stderr,
                exit_code=error.detail.exit_code,
                stdout_lost_bytes=error.detail.lost_bytes.get("stdout", 0),
                stderr_lost_bytes=error.detail.lost_bytes.get("stderr", 0),
            )
        if _is_gone(error):
            raise WorkflowSandboxLostError("Blokhus sandbox no longer exists") from error
        raise


# Blokhus sends a command's status as an observer connects; it waits up to 15 seconds for an unknown command.
_OBSERVER_FIRST_EVENT_SECONDS = 15
# Far above what the helper's frames carry: its output limit per field, base64-encoded, and a few dozen bytes a frame.
_MAX_OBSERVED_STDERR_BYTES = 1_000_000


async def _wait_showing_partial_results(
    sandbox: "Sandbox", handle: "Command", partial_results: SandboxPartialResults
) -> "ExecResult":
    """Wait for ``handle``'s result while another observer of its command feeds its stderr to ``partial_results``.

    A handle has one reader, and its own wait keeps the output and applies the SDK's result rules (a timeout, lost
    output, the output limit). Blokhus lets another handle observe the same command, so the stderr is read there.
    ``handle`` stays the command's reader from its start, as without partial results: Blokhus holds back a command
    that outruns a connected reader, but keeps its output for a reader that connects later only while its buffers
    allow. The observer opens with the command: Blokhus waits up to 15 seconds for an unknown command to start. Its
    failure, or output it misses, only costs the partial results.
    """

    observing = asyncio.create_task(_feed_stderr(sandbox, handle.command_id, partial_results))
    try:
        return await handle
    finally:
        # The final result replaces the partial one, so the observer's last output is not waited for.
        observing.cancel()
        await asyncio.wait([observing])


async def _feed_stderr(sandbox: "Sandbox", command_id: str, partial_results: SandboxPartialResults) -> None:
    # An observer's handle counts as acknowledged, so the SDK retries its connection for as long as the command runs,
    # without raising. Blokhus sends the command's status as an observer connects: an observer with no event by the
    # deadline is stuck, and only the live output is lost by stopping it. Any event lifts the deadline.
    first_event = asyncio.timeout(_OBSERVER_FIRST_EVENT_SECONDS)
    observed = 0
    try:
        async with first_event:
            # Closed here, not by the generator's finalizer after the activity returns, when a cancel lands in it.
            async with aclosing(sandbox.commands.get_command(command_id).stream()) as events:
                async for event in events:
                    first_event.reschedule(None)
                    if event.state != "output" or event.stream != "stderr":
                        continue
                    # A command can write to the helper's stderr itself, far past what its frames carry.
                    observed += len(event.data)
                    if observed > _MAX_OBSERVED_STDERR_BYTES:
                        logger.warning("Blokhus partial results stopped: too much stderr", command_id=command_id)
                        return
                    await partial_results.feed_stderr(event.data.decode("utf-8", errors="replace"))
    except TimeoutError as error:
        if first_event.expired():
            logger.warning("Blokhus partial results stopped: no output", command_id=command_id)
        else:
            # A timeout of the stream itself, such as a server read's: re-raised, the cancel that ends the call would
            # discard it unlogged.
            logger.warning(
                "Blokhus partial results stopped",
                command_id=command_id,
                error_type=type(error).__name__,
                exc_info=error,
            )
    except Exception as error:  # noqa: BLE001 - partial results are display only: the call goes on without them.
        logger.warning(
            "Blokhus partial results stopped", command_id=command_id, error_type=type(error).__name__, exc_info=error
        )


async def _run_checked(sandbox: "Sandbox", command: str, *, cwd: str, timeout: int, stage: str) -> None:
    result = await _exec(sandbox, command, cwd=cwd, env=None, timeout=timeout)
    if result.exit_code != 0:
        output = result.stderr.strip() or result.stdout.strip() or "<empty output>"
        raise RuntimeError(f"Blokhus {stage} failed: {output}")


async def _claim_blokhus_sandbox(definition: BlokhusSandboxDefinition) -> BlokhusCreateResult | None:
    sandbox_id = definition.pre_provisioned_sandbox_id
    if sandbox_id is None:
        return None
    Sandbox = _require_blokhus_sdk()
    from blokhus import SandboxPhase  # noqa: PLC0415

    try:
        sandbox = await Sandbox.get(sandbox_id, **_blokhus_client())
        if (await sandbox.status()).phase in (SandboxPhase.TERMINATED, SandboxPhase.FAILED):
            return None
        await sandbox.set_ttl(definition.ttl_seconds)
    except Exception as error:
        if _is_gone(error):
            return None
        if (refused := _refusal(error)) is not None:
            raise refused from error
        raise
    return BlokhusCreateResult(state={"sandbox_id": sandbox.sandbox_id}, claimed=True)


def _create_source(result: BlokhusCreateResult, *, starts_from_tag: bool) -> SandboxCreateSource:
    restored = restored_from(result.state) is not None
    if starts_from_tag:
        # Its own source, so a tag that never hits shows on a dashboard instead of passing for a normal start.
        if restored:
            return "checkpoint_tag"
        return "checkpoint_tag_fallback"
    if restored:
        return "checkpoint"
    if result.claimed:
        return "pool"
    return "fresh"


@workflows.activity(
    name="vibe_harness_blokhus_create",
    retry_policy_max_attempts=KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS,
    start_to_close_timeout=KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT,
)
async def _blokhus_create(request: BlokhusCreateRequest) -> BlokhusCreateResult:
    Sandbox = _require_blokhus_sdk()
    definition = request.definition
    # A restore needs a sandbox made from its checkpoint, never the pre-provisioned one.
    claimed = await _claim_blokhus_sandbox(definition) if request.checkpoint_id is None else None
    if claimed is not None:
        return claimed
    from blokhus import SandboxResources, SandboxSDKError  # noqa: PLC0415

    cpu, memory, disk = _INSTANCE_TYPES[definition.instance_type]
    egress = definition.egress
    # The volumes' credentials, as the session's user; the sandbox ends before they expire.
    mounts: VolumeMounts | None = await volume_mounts(definition.volumes) if definition.volumes else None

    async def create(checkpoint_id: str | None, idempotency_key: str) -> "SdkSandbox":
        async with volume_create_deadline(definition.volumes):
            return await Sandbox.create(
                snapshot_id=checkpoint_id,
                idempotency_key=idempotency_key,
                **_blokhus_client(),
                # A sandbox created from a checkpoint boots the checkpoint's image.
                image=definition.image if checkpoint_id is None else None,
                # Files only: a checkpoint with memory restores only on its own resources, and a restore says
                # running processes are gone.
                restore_memory=False if checkpoint_id is not None else None,
                resources=SandboxResources(cpu_limit=cpu, memory_limit=memory, disk_limit=disk),
                ttl_seconds=min(
                    definition.ttl_seconds
                    if mounts is None
                    else volume_ttl_seconds(definition.ttl_seconds, mounts.expires_at),
                    _PROVISIONAL_TTL_SECONDS,
                ),
                # A create from a checkpoint refuses the option; the restored sandbox runs Docker all the same.
                docker=(definition.docker_daemon_enabled or None) if checkpoint_id is None else None,
                env=(
                    with_runtime_memory_limits(KoyebSandboxRuntimeSettings().extra_env, definition.instance_type)
                    if definition.limit_runtime_memory
                    else dict(KoyebSandboxRuntimeSettings().extra_env)
                )
                or None,
                metadata={"name": request.name, **(mounts.metadata if mounts is not None else {})},
                # Commands and file transfers resume a sandbox that paused when idle.
                pause_after_idle_s=definition.idle_timeout_seconds or None,
                block_network=egress.mode == "block_all" or None,
                outbound_cidr_allowlist=list(egress.allow_cidrs) if egress.mode == "custom" else None,
                tailnet_services=list(definition.private_hosts) or None,
                volumes=mounts.volumes if mounts is not None else None,
            )

    restored = request.checkpoint_id
    try:
        # The name is stable across this activity's retries, so a retry after a lost result gets the
        # sandbox the first attempt created instead of a second one.
        try:
            sandbox = await create(restored, request.name)
        except SandboxSDKError as error:
            if restored is None or not (_is_missing_checkpoint(error) or _refusal(error) is not None):
                raise
            # The checkpoint or tag expired, was deleted, or cannot be restored (a missing tag is a 404 that only
            # `_refusal` matches): the Session goes on in an empty sandbox, which its lifecycle reports. A key of its
            # own, so a retry repeats this fallback, not the failed restore.
            if restored.startswith(_CHECKPOINT_TAG_PREFIX):
                logger.warning("blokhus_checkpoint_tag_unusable", checkpoint_id=restored, error=str(error.detail)[:200])
            else:
                logger.warning("blokhus_restore_refused", checkpoint_id=restored, error=str(error.detail)[:200])
            restored = None
            sandbox = await create(None, f"{request.name}-empty")
    except SandboxSDKError as error:
        # Another attempt would send the same refused request, or wait on the same failed sandbox.
        if (refused := volume_mount_refusal(error, definition.volumes) or _refusal(error)) is not None:
            raise refused from error
        raise
    # Not killed on failure: a retry reuses it through the same key and repeats these idempotent
    # checks. Until they pass it lives on a provisional TTL, so a sandbox that never passes them goes
    # away soon after the last attempt instead of at the session lifetime.
    try:
        if restored is not None and restored.startswith(_CHECKPOINT_TAG_PREFIX):
            await _ensure_workspace_without_proxy_state(sandbox, restored)
            if definition.docker_daemon_enabled and not await _docker_ready(sandbox):
                # A checkpoint saved without Docker boots without it, and waiting on this sandbox again would not
                # change that. Paused, not deleted, so a retry finds it through the same key; its next command resumes
                # it. A pause that fails or times out is only logged: the sandbox may run until its provisional TTL.
                # shortcut: this paused sandbox lives up to the provisional TTL, void its key once the Blokhus SDK can.
                # ttl_seconds bounds the pause checkpoint (memory and disk), which Blokhus keeps 7 days by default.
                try:
                    async with asyncio.timeout(_FALLBACK_PAUSE_TIMEOUT_SECONDS):
                        await sandbox.pause(wait=False, ttl_seconds=_PROVISIONAL_TTL_SECONDS)
                except Exception as error:
                    logger.warning(
                        "blokhus_checkpoint_tag_pause_failed",
                        sandbox_id=sandbox.sandbox_id,
                        error=repr(error)[:200],
                    )
                logger.warning(
                    "blokhus_checkpoint_tag_unusable",
                    checkpoint_id=restored,
                    error="Docker is not running in a sandbox started from the tag",
                )
                restored = None
                sandbox = await create(None, f"{request.name}-empty")
                await _run_checked(sandbox, _ENSURE_WORKSPACE_COMMAND, cwd="/", timeout=60, stage="workspace setup")
                await _run_checked(sandbox, _DOCKER_READY_COMMAND, cwd="/", timeout=90, stage="Docker readiness probe")
            else:
                # The driver drops the tag from the state, so this line is the record of which sessions it reached.
                logger.info(
                    "blokhus_started_from_checkpoint_tag", checkpoint_id=restored, sandbox_id=sandbox.sandbox_id
                )
        else:
            await _run_checked(sandbox, _ENSURE_WORKSPACE_COMMAND, cwd="/", timeout=60, stage="workspace setup")
            if definition.docker_daemon_enabled:
                await _run_checked(sandbox, _DOCKER_READY_COMMAND, cwd="/", timeout=90, stage="Docker readiness probe")
        # With volumes, the lifetime follows the credentials the sandbox was created with (on a retry, the first
        # attempt's), counted from now: a slow create or setup must not carry it past their expiry.
        await sandbox.set_ttl(
            definition.ttl_seconds
            if mounts is None
            else volume_ttl_seconds(definition.ttl_seconds, await volume_expiry_of(sandbox))
        )
    except SandboxSDKError as error:
        if (refused := _refusal(error)) is not None:
            raise refused from error
        raise
    state: JsonObject = {"sandbox_id": sandbox.sandbox_id}
    if restored is not None:
        state[RESTORED_FROM_STATE_KEY] = restored
    return BlokhusCreateResult(state=state)


async def _ensure_workspace_without_proxy_state(sandbox: "Sandbox", restored: str) -> None:
    """Create the workspace, or fail for good and delete a sandbox whose tagged checkpoint holds Sandbox Proxy state."""

    command = f"{_NO_PROXY_STATE_COMMAND}\n{_ENSURE_WORKSPACE_COMMAND}"
    result = await _exec(sandbox, command, cwd="/", env=None, timeout=60)
    if result.exit_code == 0:
        return
    if result.exit_code != _PROXY_STATE_FOUND_EXIT_CODE:
        # A timeout or a broken shell says nothing about the checkpoint: a retry checks it again.
        output = result.stderr.strip() or result.stdout.strip() or f"exit code {result.exit_code}"
        raise RuntimeError(f"Blokhus Sandbox Proxy check and workspace setup failed: {output}")
    # The refusal is the error to report; a sandbox left behind ends with its provisional lifetime.
    with suppress(Exception):
        await sandbox.kill()
    raise ApplicationError(
        f"Checkpoint tag {restored.removeprefix(_CHECKPOINT_TAG_PREFIX)} holds Sandbox Proxy files or git "
        "http.proxy or http.extraheader settings: the agent's author must take the checkpoint from a new sandbox that "
        "never ran Sandbox Proxy, never from an agent session's sandbox",
        type=SANDBOX_CREATE_REFUSED_ERROR_TYPE,
        non_retryable=True,
    )


async def _docker_ready(sandbox: "Sandbox") -> bool:
    result = await _exec(sandbox, _DOCKER_READY_COMMAND, cwd="/", env=None, timeout=90)
    if result.exit_code == 0:
        return True
    if result.exit_code == 1:
        # The probe waited its full minute: Docker does not run in this sandbox.
        return False
    # A timeout or a broken shell says nothing about Docker: fail the attempt, so a retry checks the same sandbox.
    output = result.stderr.strip() or result.stdout.strip() or "<empty output>"
    raise RuntimeError(f"Blokhus Docker readiness probe failed: {output}")


def _is_missing_checkpoint(error: BaseException) -> bool:
    from blokhus import ApiError, SandboxSDKError  # noqa: PLC0415

    return (
        isinstance(error, SandboxSDKError)
        and isinstance(error.detail, ApiError)
        and error.detail.status == 404
        and "snapshot not found" in (error.detail.message or "")
    )


@sealable_activity(
    name="vibe_harness_blokhus_setup_script",
    start_to_close_timeout=KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
)
async def _blokhus_run_setup_script(request: BlokhusSetupScriptRequest) -> None:
    async with heartbeat_while_running(), _final_sandbox_loss():
        sandbox = await _get_sandbox(request.state)
        # The image's working directory, as on Koyeb.
        result = await _exec(sandbox, request.script, cwd=None, env=None, timeout=request.timeout_seconds)
        if result.exit_code != 0:
            # The type the harness unwraps, so the Session ends with the script's exit code and output.
            output = result.stderr.strip() or result.stdout.strip()
            raise SandboxSetupScriptFailedError.from_output("Blokhus", result.exit_code, output)


@workflows.activity(name="vibe_harness_blokhus_attach", retry_policy_max_attempts=6)
async def _blokhus_attach(request: BlokhusAttachRequest) -> BlokhusCreateResult:
    """Look up a live Sandbox for a Session that borrows it."""

    from blokhus import SandboxPhase  # noqa: PLC0415

    async with _final_sandbox_loss():
        sandbox = await _get_sandbox({"sandbox_id": request.sandbox_id})
        status = await sandbox.status()
        # A deleted Sandbox is still found, in its final phase.
        if status.phase in (SandboxPhase.TERMINATED, SandboxPhase.FAILED):
            raise WorkflowSandboxLostError("Blokhus sandbox no longer exists")
    # A sandbox created outside the SDK, such as a pre-provisioned one, can carry no metadata.
    name = (status.metadata or {}).get("name")
    if not _is_borrowable_by(sandbox.sandbox_id, name, request):
        logger.warning(
            "blokhus_sandbox_borrow_refused",
            sandbox_id=request.sandbox_id,
            root_session_id=str(request.root_session_id),
        )
        # The caller named the sandbox; it must not learn whose Sandbox it is.
        raise ApplicationError(
            "A child Session can only use its root Session's sandbox",
            type=SANDBOX_BORROW_REFUSED_ERROR_TYPE,
            non_retryable=True,
        )
    return BlokhusCreateResult(state={"sandbox_id": sandbox.sandbox_id})


def _is_borrowable_by(sandbox_id: str, name: str | None, request: BlokhusAttachRequest) -> bool:
    """Whether the child's root provisioned this Sandbox: its name carries the root Session's hash, or it is the
    worker's pre-provisioned Sandbox, which every root of that worker shares."""
    if name is not None and is_named_for_root_session(name, request.root_session_id):
        return True
    return request.pre_provisioned_sandbox_id is not None and request.pre_provisioned_sandbox_id == sandbox_id


@sealable_activity(
    name="vibe_harness_blokhus_execute",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
)
async def _blokhus_execute(request: BlokhusExecuteRequest) -> SandboxExecuteResult:
    return await _run_blokhus_execute(request)


@sealable_activity(
    name="vibe_harness_blokhus_execute_once",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
)
async def _blokhus_execute_once(request: BlokhusExecuteRequest) -> SandboxExecuteResult:
    return await _run_blokhus_execute(request)


async def _run_blokhus_execute(request: BlokhusExecuteRequest) -> SandboxExecuteResult:
    async with (
        heartbeat_while_running(),
        _final_sandbox_loss(),
        open_partial_results(request.partial_results, redact=mask_proxy_tokens) as partial_results,
    ):
        sandbox = await _get_sandbox(request.state)
        result = await _exec(
            sandbox,
            request.command,
            cwd=request.cwd,
            env=request.env or None,
            timeout=request.timeout_seconds,
            partial_results=partial_results,
        )
    return SandboxExecuteResult(
        stdout=result.stdout,
        # The helper's frames, which it writes also on a retry that shows none: not part of the command's output.
        stderr=sandbox_helpers.partial_result_frames.remove_frames(result.stderr),
        exit_code=result.exit_code,
        stdout_truncated=result.stdout_lost_bytes > 0,
        stderr_truncated=result.stderr_lost_bytes > 0,
    )


@sealable_activity(name="vibe_harness_blokhus_write_files")
async def _blokhus_write_files(request: BlokhusWriteFilesRequest) -> BlokhusWriteFilesResult:
    async with _final_sandbox_loss():
        return await _write_files(request)


async def _write_files(request: BlokhusWriteFilesRequest) -> BlokhusWriteFilesResult:
    publication = file_materialization_from_source(request.source)
    resolved = await resolve_file_source(request.source)
    if publication is not None and not resolved.files:
        return BlokhusWriteFilesResult(root=request.root, source_result=None, wrote=False)
    if publication is not None and request.replace:
        raise ValueError("immutable materialization must not replace its shared namespace")
    sandbox = await _get_sandbox(request.state)
    # Resolved bundles have no size cap, so the archive is built off the event loop.
    data = await asyncio.to_thread(lambda: gzip.compress(files_to_tar(resolved.files)))
    prefix = upload_prefix()
    parts: list[str] = []
    try:
        await upload_parts(data, prefix, parts, sandbox.files.put)
        command = extract_files_command(
            prefix,
            len(parts),
            request.root,
            replace=request.replace,
            bundle_directory=publication.directory if publication is not None else "",
        )
        result = await _exec(sandbox, command, cwd="/", env=None, timeout=120)
        if result.exit_code != 0:
            raise RuntimeError(f"Blokhus file extraction into {request.root} failed: {result.stderr or result.stdout}")
    except BaseException:
        if parts:
            with suppress(Exception):
                await _exec(sandbox, shlex.join(["rm", "-f", "--", *parts]), cwd="/", env=None, timeout=60)
        raise
    return BlokhusWriteFilesResult(root=request.root, source_result=resolved.result)


@workflows.activity(name="vibe_harness_blokhus_confirm_present")
async def _blokhus_confirm_present(request: BlokhusPresenceRequest) -> None:
    """Fail without retry once Blokhus confirms the sandbox is gone; any other answer is no answer."""

    from blokhus import SandboxPhase  # noqa: PLC0415

    try:
        async with _final_sandbox_loss():
            sandbox = await _get_sandbox({"sandbox_id": request.sandbox_id})
            status = await sandbox.status()
            # A deleted Sandbox is still found, in its final phase.
            if status.phase in (SandboxPhase.TERMINATED, SandboxPhase.FAILED):
                raise WorkflowSandboxLostError("Blokhus sandbox no longer exists")
    except Exception as error:
        if isinstance(error, ApplicationError) and error.type == WorkflowSandboxLostError.__name__:
            raise
        # The child's attach checks the sandbox again, so an unknown answer must not fail the spawn.
        logger.warning("blokhus_sandbox_presence_unknown", error_type=type(error).__name__)


@workflows.activity(
    name="vibe_harness_blokhus_snapshot",
    start_to_close_timeout=_SNAPSHOT_ATTEMPT_TIMEOUT,
    retry_policy_max_attempts=3,
)
async def _blokhus_snapshot(request: BlokhusSnapshotRequest) -> BlokhusSnapshotResult:
    """Take a disk checkpoint of a running sandbox, which keeps running."""

    from blokhus.checkpoints import list_checkpoints  # noqa: PLC0415

    key = {_SNAPSHOT_KEY_METADATA: request.idempotency_key}
    async with _final_sandbox_loss():
        # Sandbox.snapshot() takes no idempotency key, so a retry first looks for the checkpoint a lost attempt took.
        taken = [
            checkpoint.checkpoint_id
            for checkpoint in await list_checkpoints(metadata=key, **_blokhus_client())
            if checkpoint.metadata.get(_SNAPSHOT_KEY_METADATA) == request.idempotency_key
        ]
        if taken:
            return BlokhusSnapshotResult(checkpoint_id=taken[0])
        sandbox = await _get_sandbox({"sandbox_id": request.sandbox_id})
        checkpoint_id = await sandbox.snapshot(kind="disk", metadata={**request.metadata, **key})
    return BlokhusSnapshotResult(checkpoint_id=checkpoint_id)


@workflows.activity(
    name="vibe_harness_blokhus_pause",
    start_to_close_timeout=_SNAPSHOT_ATTEMPT_TIMEOUT,
    retry_policy_max_attempts=3,
)
async def _blokhus_pause(request: BlokhusPauseRequest) -> BlokhusSnapshotResult:
    """Pause a sandbox on a checkpoint of its files, memory and processes; its next command resumes it.

    A retry of a pause that went through gets the checkpoint the sandbox is paused on.
    """

    async with _final_sandbox_loss():
        sandbox = await _get_sandbox({"sandbox_id": request.sandbox_id})
        return BlokhusSnapshotResult(checkpoint_id=await sandbox.pause())


@workflows.activity(name="vibe_harness_blokhus_resume", retry_policy_max_attempts=3)
async def _blokhus_resume(request: BlokhusPauseRequest) -> None:
    """Resume a paused sandbox; one already running stays as it is."""

    from blokhus import SandboxPhase  # noqa: PLC0415

    async with _final_sandbox_loss():
        sandbox = await _get_sandbox({"sandbox_id": request.sandbox_id})
        if (await sandbox.status()).phase is not SandboxPhase.RUNNING:
            await sandbox.resume()


@workflows.activity(
    name=BLOKHUS_DELETE_ACTIVITY_NAME,
    start_to_close_timeout=SANDBOX_DELETE_ATTEMPT_TIMEOUT,
    retry_policy_max_attempts=SANDBOX_DELETE_MAX_ATTEMPTS,
)
async def _blokhus_delete(request: BlokhusStateRequest) -> None:
    try:
        sandbox = await _get_sandbox(request.state)
        await sandbox.kill()
    except WorkflowSandboxUnavailableError:
        pass
    except Exception as error:
        if not _is_gone(error):
            raise


@workflows.activity(name="vibe_harness_blokhus_configure_proxy")
async def _blokhus_configure_proxy(request: BlokhusProxyRequest) -> SandboxProxyResult:
    async with _final_sandbox_loss():
        return await _configure_proxy(request)


async def _configure_proxy(request: BlokhusProxyRequest) -> SandboxProxyResult:
    try:
        async with SandboxProxyBootstrapClient.from_current_environment() as client:
            bootstrap = await client.bootstrap(request.integration)
        # The same command Koyeb runs: for the Mistral API it also writes the environment file that
        # each later command sources, so runtime_env never enters Workflow history.
        command, env = bootstrap_command(request.integration, bootstrap, request.operation)
        sandbox = await _get_sandbox(request.state)
        result = await _exec(sandbox, command, cwd=DEFAULT_WORKSPACE, env=env, timeout=PROXY_SETUP_TIMEOUT_SECONDS)
        if result.exit_code != 0:
            raise SandboxBootstrapError(f"Sandbox Proxy {request.operation} command failed in the sandbox")
    except SandboxBootstrapRefusedError as error:
        raise refusal_for_temporal(error) from None
    except (SandboxBootstrapError, WorkflowSandboxUnavailableError):
        raise
    except Exception:
        raise SandboxBootstrapError("Sandbox Proxy activity failed") from None
    return SandboxProxyResult(expires_at=bootstrap.expires_at)


class _BlokhusBackend:
    sandbox_kind: SandboxKind = "blokhus"

    def driver(
        self,
        authored: contracts.MistralSandbox,
        restored_state: JsonObject | None,
        *,
        proxy_identity: SandboxProxyIdentity | None,
        metrics: SandboxMetrics,
        session_deadline_unix_seconds: float | None = None,
    ) -> BlokhusSandboxDriver:
        del proxy_identity
        return BlokhusSandboxDriver(
            authored,
            restored_state,
            metrics=metrics,
            delete_at_unix_seconds=session_deadline_unix_seconds if sandbox_follows_session(authored) else None,
        )

    open_borrowed = staticmethod(open_borrowed_blokhus_sandbox)

    def capability_connection(
        self,
        authored: contracts.MistralSandbox,
        state: dict[str, JsonValue],
        *,
        generation: int,
        propagate_sandbox_loss: bool = False,
    ) -> BlokhusCapabilitySandbox:
        return BlokhusCapabilitySandbox.connect(
            cast(BlokhusSandbox, authored),
            state,
            generation=generation,
            propagate_sandbox_loss=propagate_sandbox_loss,
        )

    def config_issues(self) -> list[str]:
        return [] if mistral_token_provider() is not None else [_MISSING_CREDENTIAL]

    def missing_package(self, env: Mapping[str, str] | None) -> str | None:
        if blokhus_sdk_available():
            return None
        return preflight.missing_sandbox_extra("BlokhusSandbox", "blokhus", env)


BLOKHUS_BACKEND: ManagedSandboxBackend = _BlokhusBackend()


__all__ = [
    "BlokhusSandboxDefinition",
    "BlokhusSandboxDriver",
    "BlokhusVolume",
    "blokhus_sdk_available",
    "open_borrowed_blokhus_sandbox",
]
