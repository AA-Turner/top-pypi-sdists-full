import asyncio
from collections.abc import AsyncIterator, Iterable, Mapping, Sequence
from contextlib import AsyncExitStack, asynccontextmanager, suppress
from types import MappingProxyType, TracebackType
from typing import TYPE_CHECKING, Literal, TypedDict, Unpack, overload

import pydantic_core
from blokhus_common import models as common_models
from blokhus_common.http_filter import HttpRequestFilter
from blokhus_common.secrets import DockerRegistrySecret, SecretBinding
from pydantic import TypeAdapter

from . import _core, errors, models
from .command import Command
from .commands import CommandsClient
from .connectors import Connector
from .files import FilesClient
from .terminal import TerminalConnection

if TYPE_CHECKING:
    import blokhus_core as core


class BatchOptions(TypedDict, total=False):
    """Batch and restore fields; omitted or `None` ones take server defaults."""

    image: str | None
    resources: common_models.SandboxResources | None
    docker: bool | None
    kvm: bool | None
    kernel: common_models.GuestKernel | None
    env: Mapping[str, str] | None
    secrets: Sequence[SecretBinding | Connector] | None
    metadata: Mapping[str, str] | None
    block_network: bool | None
    outbound_cidr_allowlist: Sequence[str] | None
    outbound_domain_allowlist: Sequence[str] | None
    outbound_domain_blocklist: Sequence[str] | None
    http_block_filter: HttpRequestFilter | None
    tailnet_services: Sequence[str] | None
    ttl_seconds: int | None
    user: str | None
    pause_after_idle_s: int | None
    volumes: Sequence[common_models.VolumeMount] | None
    platform_tools: bool | None
    volume_credentials: Sequence[common_models.UpdateVolumeCredentialsRequest] | None
    restore_memory: bool | None
    network_groups: Sequence[str] | None
    network_prefixes: Sequence[str] | None
    regions: Sequence[str] | None
    architecture: Literal["amd64", "arm64"] | None
    qos_class: Literal["shared", "dedicated"] | None
    gang: bool | None
    project: str | None


class CreateOptions(BatchOptions, total=False):
    """Fields only a single image create takes."""

    sidecars: Mapping[str, common_models.Sidecar] | None
    after: Mapping[str, common_models.SidecarCondition] | None
    readiness_probe: common_models.ReadinessProbe | None
    fuse: bool | None
    cgroup_delegation: bool | None
    aliases: Sequence[str] | None
    host_aliases: Sequence[common_models.HostAlias] | None
    trusted_ca_urls: Sequence[str] | None


_STATUSES: TypeAdapter[list[models.SandboxStatus]] = TypeAdapter(
    list[models.SandboxStatus]
)


class SandboxBatch(list["Sandbox"]):
    """A batch of sandboxes; exiting its async context deletes every member."""

    async def __aenter__(self) -> "SandboxBatch":
        return self

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_value: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        async with AsyncExitStack() as stack:
            for sandbox in self:
                stack.push_async_exit(sandbox)


class _Machine:
    """What the sandbox VM and each sidecar VM offer alike."""

    def __init__(self, target: "core.Target") -> None:
        self._target = target
        self.commands = CommandsClient(target)
        self.files = FilesClient(target)

    async def open_terminal(
        self,
        *,
        rows: int = 24,
        cols: int = 80,
        hold_paused: bool = False,
        user: str | None = None,
    ) -> TerminalConnection:
        target = self._target if user is None else self._target.as_user(user)
        return TerminalConnection(
            await target.open_terminal(rows, cols, _core.headers())
        )

    async def resources(
        self, *, range: models.ResourceRange = "15m"
    ) -> models.ResourcePage:
        """Read CPU and memory usage of this VM over `range`."""
        payload = await self._target.resources(range, _core.headers())
        return models.ResourcePage.model_validate_json(payload)

    async def audit(
        self,
        *,
        limit: int | None = None,
        after: str | None = None,
        kind: models.AuditKind | None = None,
    ) -> models.AuditPage:
        """List the API calls that ran or controlled something in this VM,
        newest first.
        """
        options = {"limit": limit, "after": after, "kind": kind}
        payload = await self._target.audit(
            pydantic_core.to_json(options), _core.headers()
        )
        return models.AuditPage.model_validate_json(payload)

    async def logs(
        self,
        *,
        process_id: str | None = None,
        after: str | None = None,
        before: str | None = None,
        limit: int | None = None,
    ) -> models.LogPage:
        """Read the archived output of this VM's processes, oldest record first,
        also after the sandbox is deleted.

        Without a cursor, read the latest records; `earlier_cursor` passed back as
        `before` pages back, and `cursor` passed back as `after` reads newer ones.
        """
        options = {
            "process_id": process_id,
            "after": after,
            "before": before,
            "limit": limit,
        }
        payload = await self._target.logs(
            pydantic_core.to_json(options), _core.headers()
        )
        return models.LogPage.model_validate_json(payload)

    async def log_processes(
        self,
        *,
        limit: int | None = None,
        after: str | None = None,
        pid: int | None = None,
        process_id: str | None = None,
    ) -> models.LogProcessPage:
        """List the processes of this VM that have archived output, with their
        commands, exit codes and resource usage."""
        options = {"limit": limit, "after": after, "pid": pid, "process_id": process_id}
        payload = await self._target.log_processes(
            pydantic_core.to_json(options), _core.headers()
        )
        return models.LogProcessPage.model_validate_json(payload)

    @asynccontextmanager
    async def forward_port(
        self, *, remote_port: int, local_port: int = 0
    ) -> AsyncIterator[int]:
        if not 1 <= remote_port <= 65535:
            raise ValueError(f"remote_port must be in [1, 65535], not {remote_port}")
        if not 0 <= local_port <= 65535:
            raise ValueError(
                f"local_port must be in [0, 65535], 0 for any free port, not "
                f"{local_port}"
            )
        listener = await self._target.forward(remote_port, local_port, _core.headers())
        async with _listening(listener):
            yield listener.port

    @asynccontextmanager
    async def expose_local_port(self, *, host: str, port: int) -> AsyncIterator[str]:
        """Let this VM reach a TCP service at `host:port` on this client.

        Yields the `address:port` that processes in the VM connect to. It
        isn't VM loopback. The exposure ends when the context exits.
        """
        if not 1 <= port <= 65535:
            raise ValueError(f"port must be in [1, 65535], not {port}")
        listener = await self._target.expose(host, port, _core.headers())
        async with _listening(listener):
            yield listener.address


async def _expire_when_lost(listener: "core.Listener", lost: asyncio.Timeout) -> None:
    while True:
        try:
            await listener.next_error()
        except errors.ListenerLostError:
            lost.reschedule(asyncio.get_running_loop().time())
            return
        except (errors.SandboxSDKError, OSError):
            continue
        return


@asynccontextmanager
async def _listening(listener: "core.Listener") -> AsyncIterator[None]:
    try:
        async with asyncio.timeout(None) as lost:
            watcher = asyncio.create_task(_expire_when_lost(listener, lost))
            try:
                yield
            finally:
                watcher.cancel()
    except BaseException as error:
        if not (isinstance(error, TimeoutError) and lost.expired()):
            with suppress(errors.ListenerLostError):
                await _core.shielded(listener.close())
            raise
    await _core.shielded(listener.close())


class SidecarHandle(_Machine):
    """Non-owning sidecar handle; the Sandbox retains lifecycle ownership."""

    def __init__(self, native: "core.Sandbox", name: str) -> None:
        super().__init__(native.target(name))
        self.name = name
        self._sandbox_id = native.id

    async def status(self) -> models.MemberState:
        """Read the sidecar's live probe and service state; the sandbox must run."""
        readiness = models.SandboxReadiness.model_validate_json(
            await self._target.readiness(0, _core.headers())
        )
        if self.name not in readiness.sidecars:
            raise errors.api_error(409, f"sandbox {self._sandbox_id} is not running")
        return readiness.sidecars[self.name]

    @property
    def service(self) -> Command:
        """The sidecar's service, a command the guest started from the image.

        Each access observes it from the start: stream its output, await its
        exit, or read its status.
        """
        return Command(self._target.service())


class Sandbox(_Machine):
    def __init__(
        self,
        *,
        sandbox_id: str,
        endpoint_url: str | None,
        config: models.ClientConfig | None = None,
        sidecars: Iterable[str] = (),
    ) -> None:
        native = _core.client(config).sandbox(sandbox_id, endpoint_url, list(sidecars))
        self._attach(native, native.sidecars)

    @classmethod
    def _wrap(cls, native: "core.Sandbox", sidecars: Iterable[str]) -> "Sandbox":
        sandbox = cls.__new__(cls)
        cls._attach(sandbox, native, sidecars)
        return sandbox

    def _attach(self, native: "core.Sandbox", sidecars: Iterable[str]) -> None:
        super().__init__(native.target(None))
        self.sandbox_id = native.id
        self._native = native
        self.sidecars: Mapping[str, SidecarHandle] = MappingProxyType({
            name: SidecarHandle(native, name) for name in sidecars
        })

    @classmethod
    async def _create(
        cls,
        request: BatchOptions,
        *,
        sidecars: Iterable[str],
        count: int | None,
        snapshot_id: str | None,
        idempotency_key: str | None,
        config: models.ClientConfig | None,
    ) -> list["Sandbox"]:
        if "client" in request:
            raise TypeError(
                "Sandbox.create() no longer takes client, an aiohttp session: "
                "the engine pools connections per config"
            )
        fields = {**request, "count": count, "snapshot_id": snapshot_id}
        if not fields.get("cgroup_delegation"):
            fields.pop("cgroup_delegation", None)
        if not fields.get("gang"):
            fields.pop("gang", None)
        if fields.get("kernel") == "latest":
            fields.pop("kernel")
        if fields.get("platform_tools") is not False:
            fields.pop("platform_tools", None)
        body = pydantic_core.to_json(
            {key: value for key, value in fields.items() if value is not None},
            exclude_none=True,
        )
        native = _core.client(config)
        if count is None:
            created = [await native.create(body, idempotency_key, _core.headers())]
        else:
            created = await native.create_batch(body, idempotency_key, _core.headers())
        names = list(sidecars)
        return [cls._wrap(handle, names) for handle in created]

    @overload
    @classmethod
    async def create(
        cls,
        *,
        snapshot_id: None = None,
        idempotency_key: str | None = None,
        config: models.ClientConfig | None = None,
        **request: Unpack[CreateOptions],
    ) -> "Sandbox": ...

    @overload
    @classmethod
    async def create(
        cls,
        *,
        snapshot_id: str,
        idempotency_key: str | None = None,
        config: models.ClientConfig | None = None,
        **request: Unpack[BatchOptions],
    ) -> "Sandbox": ...

    @classmethod
    async def create(
        cls,
        *,
        snapshot_id: str | None = None,
        idempotency_key: str | None = None,
        config: models.ClientConfig | None = None,
        **request: Unpack[CreateOptions],
    ) -> "Sandbox":
        """Create one sandbox; a checkpoint restore is a batch of one. `snapshot_id`
        is a checkpoint ID, or `tag:<name>` for the checkpoint your tag points to."""
        (sandbox,) = await cls._create(
            request,
            sidecars=[
                name
                for name, sidecar in (request.get("sidecars") or {}).items()
                if not sidecar.exits
            ],
            count=None if snapshot_id is None else 1,
            snapshot_id=snapshot_id,
            idempotency_key=idempotency_key,
            config=config,
        )
        return sandbox

    @classmethod
    async def create_many(
        cls,
        count: int,
        *,
        snapshot_id: str | None = None,
        idempotency_key: str | None = None,
        config: models.ClientConfig | None = None,
        **request: Unpack[BatchOptions],
    ) -> SandboxBatch:
        return SandboxBatch(
            await cls._create(
                request,
                sidecars=(),
                count=count,
                snapshot_id=snapshot_id,
                idempotency_key=idempotency_key,
                config=config,
            )
        )

    @classmethod
    async def get(
        cls, sandbox_id: str, *, config: models.ClientConfig | None = None
    ) -> "Sandbox":
        native = await _core.client(config).get(sandbox_id, _core.headers())
        return cls._wrap(native, native.sidecars)

    @classmethod
    async def list(
        cls,
        *,
        metadata: Mapping[str, str | Sequence[str]] | None = None,
        phase: str | Sequence[str] | None = None,
        image: str | Sequence[str] | None = None,
        node: str | Sequence[str] | None = None,
        sandbox_id: str | Sequence[str] | None = None,
        checkpoint_id: str | Sequence[str] | None = None,
        created_by: str | Sequence[str] | None = None,
        project: str | None = None,
        sort: models.SandboxSort = "created_at",
        direction: models.SortDirection = "desc",
        limit: int | None = None,
        config: models.ClientConfig | None = None,
    ) -> list[models.SandboxStatus]:
        """List sandboxes matching every filter; filters take one or more values.

        `created_by` takes the subjects that `whoami()` returns. `project` is
        available after the control-plane switch.
        """
        options = {
            "metadata": {
                key: _core.values(value) for key, value in (metadata or {}).items()
            },
            "phase": [
                common_models.SandboxPhase(value).value for value in _core.values(phase)
            ],
            "image": _core.values(image),
            "node": _core.values(node),
            "sandbox_id": _core.values(sandbox_id),
            "checkpoint_id": _core.values(checkpoint_id),
            "created_by": _core.values(created_by),
            "project": project,
            "sort": sort,
            "direction": direction,
            "limit": limit,
        }
        payload = await _core.client(config).list(
            pydantic_core.to_json(options), _core.headers()
        )
        return _STATUSES.validate_json(payload)

    async def status(self) -> models.SandboxStatus:
        payload = await self._native.status(_core.headers())
        return models.SandboxStatus.model_validate_json(payload)

    async def readiness(self) -> models.SandboxReadiness:
        """Read the live probe state of the sandbox and its sidecars once."""
        payload = await self._target.readiness(0, _core.headers())
        return models.SandboxReadiness.model_validate_json(payload)

    async def wait_until_ready(self, timeout: float = 60.0) -> None:
        """Wait until the sandbox and every sidecar pass their readiness probes.

        Long-polls the API in requests of at most 15 minutes. A sidecar service
        that exits before it is ready raises `SandboxSDKError` with
        `SidecarStartFailed`, as during create; `TimeoutError` names the VMs still
        not ready after `timeout` seconds.
        """
        await self._native.wait_ready(max(timeout, 0.0), _core.headers())

    @overload
    async def pause(
        self,
        *,
        wait: Literal[True] = True,
        ttl_seconds: int | None = None,
        storage: Literal["remote", "local"] | None = None,
        discard_cuda_state: bool = False,
    ) -> str: ...

    @overload
    async def pause(
        self,
        *,
        wait: Literal[False],
        ttl_seconds: int | None = None,
        storage: Literal["remote", "local"] | None = None,
        discard_cuda_state: bool = False,
    ) -> str | None: ...

    async def pause(
        self,
        *,
        wait: bool = True,
        ttl_seconds: int | None = None,
        storage: Literal["remote", "local"] | None = None,
        discard_cuda_state: bool = False,
    ) -> str | None:
        """Checkpoint and pause the sandbox; return the checkpoint ID.

        A guest call that resumed the sandbox before the pause returned still
        counts: the checkpoint was committed. With `wait=False`, return once the
        API committed the checkpoint, without polling for PAUSED; the ID is then
        None unless such a call resumed it, and `status().snapshot_id` names it.
        The API deletes the checkpoint `ttl_seconds` after it is taken, 7 days by
        default and at most. Once the sandbox is deleted, the checkpoint lives at
        most a server-configured grace longer, currently 1 day, or 10 minutes if only
        its host can resume it. `storage="local"` keeps the
        checkpoint, and those of the sandbox's later idle pauses, on its node: it is
        uploaded only when a restore on another node or the node's drain needs it,
        and it is lost with its node.

        A pause whose request is cut, times out or gets a gateway error while the
        sandbox is Pausing waits until it leaves Pausing, even with `wait=False`:
        it returns the checkpoint ID if the sandbox ends Paused, and raises the
        request's error otherwise.

        `discard_cuda_state=True` pauses a GPU sandbox without its CUDA state:
        CUDA processes are killed; non-CUDA processes resume. The pause is then
        fast and its checkpoint small, since no device memory is saved. The
        checkpoint (`get_checkpoint()`) reports `cuda_state="discarded"` and the
        `terminated_processes`; `status().cuda_state` stays "discarded" after the
        sandbox, or a copy of the checkpoint, resumes. Raises on a sandbox without
        GPUs.
        """
        request = common_models.PauseSandboxRequest(
            ttl_seconds=ttl_seconds,
            discard_cuda_state=discard_cuda_state,
            **({"storage": storage} if storage else {}),
        ).model_dump(mode="json", exclude_defaults=True)
        return await self._native.pause(
            pydantic_core.to_json(request), wait, _core.headers()
        )

    async def snapshot(
        self,
        *,
        kind: Literal["disk"] = "disk",
        metadata: Mapping[str, str] | None = None,
        ttl_seconds: int | None = None,
    ) -> str:
        """Snapshot the sandbox's files while it runs on; return the checkpoint ID.

        Sandboxes created from it boot fresh from those files, with any resources;
        `pause()` keeps memory and processes. `metadata` is merged over the
        sandbox's on the checkpoint. A paused sandbox returns its own checkpoint.
        The API deletes the checkpoint `ttl_seconds` after it is taken, 7 days by
        default and at most. Once the sandbox is deleted, the checkpoint lives at
        most a server-configured grace longer, currently 1 day, or 10 minutes if only
        its host can resume it.
        """
        request = common_models.SnapshotSandboxRequest(
            kind=kind, metadata=dict(metadata or {}), ttl_seconds=ttl_seconds
        )
        payload = await self._native.snapshot(
            request.model_dump_json(exclude_none=True).encode(), _core.headers()
        )
        return common_models.SnapshotSandboxResponse.model_validate_json(
            payload
        ).snapshot_id

    async def export(
        self,
        image: str,
        *,
        format: models.CheckpointExportFormat | str = "oci",
        secret: DockerRegistrySecret | None = None,
        wait: bool = True,
    ) -> models.CheckpointExport:
        """Snapshot the sandbox's files and push them to `image`, as
        `export_checkpoint` does; `snapshot_id` names the snapshot."""
        body = models.CheckpointExportRequest(
            format=models.CheckpointExportFormat(format), image=image, secret=secret
        )
        payload = await self._native.export(
            body.model_dump_json().encode(), wait, _core.headers()
        )
        return models.CheckpointExport.model_validate_json(payload)

    async def resume(
        self, *, wait: bool = True, secrets: Sequence[SecretBinding | Connector] = ()
    ) -> None:
        """Restore the sandbox from its checkpoint.

        With `wait=False`, return once the restore is queued: guest calls made
        meanwhile wait server-side until the sandbox runs. Otherwise a resume that
        fails back to Paused, such as a GPU sandbox's when its host freed no GPU
        within the API's wait, is requested again up to 3 times with backoff
        before `resume_failed` is raised. A secret in `secrets` replaces the
        sandbox's one with the same `env` or registry `host`, keeping its
        placeholder, so restored processes send the new value; one under a new
        `env` reaches commands started after the resume. Only a paused sandbox
        takes them.
        """
        options = pydantic_core.to_json(
            {"wait": wait, "secrets": list(secrets)}, exclude_none=True
        )
        await self._native.resume(options, _core.headers())

    async def set_ttl(self, seconds: int | None) -> models.SandboxStatus:
        """Delete the sandbox `seconds` from now, or never with None. Guest
        operations within 25 minutes of the deadline move it 30 minutes out.
        """
        payload = await self._native.set_ttl(seconds, _core.headers())
        return models.SandboxStatus.model_validate_json(payload)

    async def events(
        self,
        *,
        limit: int = 200,
        before: str | None = None,
        category: Sequence[models.SandboxEventCategory] = (),
        failures: bool = False,
        q: str | None = None,
    ) -> models.SandboxEventPage:
        """Read what happened to and in this sandbox over the last 30 days, newest
        first: state and TTL changes, commands with their outcome, file transfers,
        terminals and more. Pass `next_cursor` back as `before` for older events.
        `q` keeps events whose command text or subject contains it,
        case-insensitively.
        """
        options = {
            "limit": limit,
            "before": before,
            "category": list(category),
            "failures": failures,
            "q": q,
        }
        payload = await self._native.events(
            pydantic_core.to_json(options), _core.headers()
        )
        return models.SandboxEventPage.model_validate_json(payload)

    async def set_memory(self, limit: str) -> models.SandboxStatus:
        """Change the running sandbox's memory limit; its request is capped at it."""
        request = common_models.SetSandboxMemoryRequest(memory_limit=limit)
        payload = await self._native.set_memory(request.memory_limit, _core.headers())
        return models.SandboxStatus.model_validate_json(payload)

    async def sync_volumes(self, *, timeout: float = 30.0) -> None:
        """Commit the volume writes of this sandbox and its sidecars made before the
        call, and refresh their view of what other sandboxes committed.

        Call it on a writer before another sandbox reads, and on the reader to see
        new files at once. Raises `SandboxSDKError` naming the mount that failed.
        """
        await self._native.sync_volumes(timeout, _core.headers())

    async def update_volume_credentials(
        self,
        volume: str,
        *,
        ref: str = "main",
        token: str | None = None,
        proxy: str | None = None,
    ) -> None:
        """Replace the inline `token_value` or `proxy_value` of this sandbox's
        external mounts of `volume` at `ref`, running or paused. Running mounts use
        them within 15 seconds."""
        body = {
            "volume": volume,
            "ref": ref,
            "token_value": token,
            "proxy_value": proxy,
        }
        await self._native.update_volume_credentials(
            pydantic_core.to_json({
                key: value for key, value in body.items() if value is not None
            }),
            _core.headers(),
        )

    async def kill(self) -> None:
        await self._native.delete(_core.headers())

    async def __aenter__(self) -> "Sandbox":
        return self

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_value: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        await _core.shielded(self.kill())
