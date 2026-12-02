import logging
import uuid
from collections.abc import AsyncIterator, Iterable, Mapping, Sequence
from contextlib import AsyncExitStack, asynccontextmanager, suppress
from dataclasses import replace
from types import MappingProxyType, TracebackType
from typing import Literal, TypedDict, Unpack, overload

import aiohttp
import anyio
import pydantic_core
from blokhus_common import models as common_models
from blokhus_common.commands import SERVICE_COMMAND_ID
from blokhus_common.http_filter import HttpRequestFilter
from blokhus_common.secrets import DockerRegistrySecret, SecretBinding

from . import _port_forward, _transport, errors, models
from ._generated import sandboxes_api as api
from ._wire import UNSET, Request, metadata_filter, metadata_values
from .checkpoints import export_checkpoint
from .command import Command
from .commands import CommandsClient
from .files import FilesClient
from .terminal import TerminalConnection

logger = logging.getLogger(__name__)
_VOIDS_UNSUPPORTED = frozenset({404, 405})


class BatchOptions(TypedDict, total=False):
    """Batch and restore fields; omitted or ``None`` ones take server defaults."""

    image: str | None
    resources: common_models.SandboxResources | None
    docker: bool | None
    kvm: bool | None
    env: Mapping[str, str] | None
    secrets: Sequence[SecretBinding] | None
    metadata: Mapping[str, str] | None
    block_network: bool | None
    outbound_cidr_allowlist: Sequence[str] | None
    outbound_domain_allowlist: Sequence[str] | None
    outbound_domain_blocklist: Sequence[str] | None
    http_block_filter: HttpRequestFilter | None
    tailnet_services: Sequence[str] | None
    ttl_seconds: int | None
    # The default user of exec, commands, terminals and files; the image USER still
    # runs startup, services, probes and setup. Restores keep the checkpoint's
    # default unless this is set.
    user: str | None
    # Pause after this many seconds without guest activity; 0 never. Guest calls
    # resume it.
    pause_after_idle_s: int | None
    # Image creates only; restores mount the checkpointed sandbox's volumes.
    volumes: Sequence[common_models.VolumeMount] | None
    # False drops the platform's /opt/tools from a VM that mounts no images.
    platform_tools: bool | None
    # Restores only: fresh inline source values for the checkpointed mounts.
    volume_credentials: Sequence[common_models.UpdateVolumeCredentialsRequest] | None
    # Restores only: False boots new VMs from the checkpoint's files alone, without its
    # memory or processes, with the given resources.
    restore_memory: bool | None
    # Joins these network groups, each named once; members reach each other at IP
    # level, across nodes.
    network_groups: Sequence[str] | None
    # CIDRs routed to this member inside its groups, such as a pod CIDR.
    network_prefixes: Sequence[str] | None


class CreateOptions(BatchOptions, total=False):
    """Fields only a single image create takes."""

    sidecars: Mapping[str, common_models.Sidecar] | None
    after: Mapping[str, common_models.SidecarCondition] | None
    readiness_probe: common_models.ReadinessProbe | None
    # Restores the snapshot of an earlier create with the same setup, image and
    # resources, or runs the setup once and snapshots it; create waits either way.
    setup: common_models.SandboxSetup | None
    fuse: bool | None
    cgroup_delegation: bool | None
    # More names that every VM of the sandbox resolves to the sandbox VM.
    aliases: Sequence[str] | None
    host_aliases: Sequence[common_models.HostAlias] | None


def _created(payload: bytes, *, batch: bool) -> list[models.CreateSandboxResponse]:
    if batch:
        return list(
            models.CreateSandboxBatchResponse.model_validate_json(payload).sandboxes
        )
    return [models.CreateSandboxResponse.model_validate_json(payload)]


async def _delete_unconfirmed_create(
    client: aiohttp.ClientSession,
    count: int | None,
    body: bytes,
    headers: Mapping[str, str],
    timeout_s: float,
    connect_timeout_s: float,
    config: models.ClientConfig,
) -> None:
    """Void an ambiguous create's key; an API without voids recovers what the key
    admitted and deletes it."""

    async def delete(sandbox_id: str) -> None:
        await _transport.call(
            client,
            api.delete_sandbox(sandbox_id=sandbox_id),
            config=config,
            timeout=limits,
        )

    key = headers["Idempotency-Key"]
    limits = _transport.timeout(timeout_s, connect=connect_timeout_s)
    try:
        voided = await _transport.request_retrying(
            client,
            api.void_create(
                idempotency_key=key, batch_count=UNSET if count is None else count
            ),
            config=config,
            timeout=limits,
        )
        if voided.status not in _VOIDS_UNSUPPORTED:
            await _transport.raise_for_response(voided)
            return
        voided.release()
        payload = await _transport.call(
            client,
            _create_request(count is not None, body, key, wait=False),
            config=config,
            timeout=limits,
        )
        async with anyio.create_task_group() as tasks:
            for item in _created(payload, batch=count is not None):
                tasks.start_soon(delete, item.sandbox_id)
    except Exception:
        logger.warning(
            "Failed to clean up an unconfirmed Blokhus create (%s)", key, exc_info=True
        )


def _create_request(batch: bool, body: bytes, key: str, *, wait: bool) -> Request:
    if batch:
        return api.create_sandbox_batch(
            idempotency_key=key, create_sandbox_batch_request_body=body, wait=wait
        )
    return api.create_sandbox(
        idempotency_key=key, create_sandbox_request=body, wait=wait
    )


_START_REFUSALS = frozenset({
    common_models.SandboxFailureReason.SECRET_NOT_FOUND,
    common_models.SandboxFailureReason.SECRET_INVALID,
})


def _start_refused(body: bytes) -> bool:
    """A 422 of admitted sandboxes that failed to start, not a setup or input 422."""
    try:
        error = errors.ApiError.model_validate_json(body)
    except pydantic_core.ValidationError:
        return False
    return error.failures is not None or error.failure_reason in _START_REFUSALS


async def _post_create(
    client: aiohttp.ClientSession,
    count: int | None,
    body: bytes,
    *,
    idempotency_key: str | None,
    timeout_s: float,
    connect_timeout_s: float,
    config: models.ClientConfig,
) -> list[models.CreateSandboxResponse]:
    """Create and wait; an SDK-owned key lets failures delete what was admitted."""
    headers = {
        "Idempotency-Key": uuid.uuid4().hex
        if idempotency_key is None
        else idempotency_key,
        "Content-Type": "application/json",
    }
    try:
        response = await _transport.request_retrying(
            client,
            _create_request(
                count is not None, body, headers["Idempotency-Key"], wait=True
            ),
            config=config,
            timeout=_transport.timeout(timeout_s, connect=connect_timeout_s),
        )
        # A waited create can fail or be superseded after admission, without IDs.
        if (
            response.status >= 500
            or response.status == 409
            or (response.status == 422 and _start_refused(await response.read()))
        ):
            await _transport.raise_for_response(response)
    except (
        aiohttp.ClientError,
        TimeoutError,
        errors.SandboxSDKError,
        anyio.get_cancelled_exc_class(),
    ):
        if idempotency_key is None:
            await _transport.shielded(
                _delete_unconfirmed_create(
                    client, count, body, headers, timeout_s, connect_timeout_s, config
                )
            )
        raise
    await _transport.raise_for_response(response)
    return _created(await response.read(), batch=count is not None)


_MAX_READY_POLL_S = 900.0


async def _readiness(
    target: _transport.Target, timeout: float
) -> models.SandboxReadiness:
    """Long-poll `/ready` for up to `timeout` seconds; 0 reads the current state."""
    payload = await _transport.call(
        target.client,
        api.wait_sandbox_ready(sandbox_id=target.sandbox_id, timeout=timeout),
        config=target.config,
        timeout=_transport.timeout(
            target.config.request_timeout_s,
            connect=target.config.connect_timeout_s,
            read=timeout + target.config.request_timeout_s,
        ),
    )
    return models.SandboxReadiness.model_validate_json(payload)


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

    def __init__(self, target: _transport.Target) -> None:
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
        """Open a shell. With `hold_paused`, a server that supports it keeps the
        terminal open across a pause and resumes the sandbox on input; the
        connection's `holds_paused` says whether it does."""
        return await TerminalConnection._open(
            self._target, rows=rows, cols=cols, hold_paused=hold_paused, user=user
        )

    async def resources(
        self, *, range: models.ResourceRange = "15m"
    ) -> models.ResourcePage:
        """Read CPU and memory usage of this VM over `range`."""
        payload = await self._target.send(
            self._target.route(
                api.get_resources, api.sidecar_get_resources, range=range
            )
        )
        return models.ResourcePage.model_validate_json(payload)

    @asynccontextmanager
    async def forward_port(
        self, *, remote_port: int, local_port: int = 0
    ) -> AsyncIterator[int]:
        async with _port_forward.forward_port(
            self._target, remote_port=remote_port, local_port=local_port
        ) as bound_port:
            yield bound_port

    @asynccontextmanager
    async def expose_local_port(self, *, host: str, port: int) -> AsyncIterator[str]:
        """Let this VM reach a TCP service at ``host:port`` on this client.

        Yields the ``address:port`` that processes in the VM connect to. It
        isn't VM loopback. The exposure ends when the context exits.
        """
        async with _port_forward.expose_local_port(
            self._target, host=host, port=port
        ) as address:
            yield address


class SidecarHandle(_Machine):
    """Non-owning sidecar handle; the Sandbox retains pool and lifecycle ownership."""

    def __init__(self, target: _transport.Target, name: str) -> None:
        super().__init__(replace(target, sidecar=name))
        self.name = name

    async def status(self) -> models.MemberState:
        """Read the sidecar's live probe and service state; the sandbox must run."""
        readiness = await _readiness(self._target, 0)
        if self.name not in readiness.sidecars:
            raise errors.api_error(
                409, f"sandbox {self._target.sandbox_id} is not running"
            )
        return readiness.sidecars[self.name]

    @property
    def service(self) -> Command:
        """The sidecar's service, a command the guest started from the image.

        Each access observes it from the start: stream its output, await its
        exit, or read its status.
        """
        return self.commands.get_command(SERVICE_COMMAND_ID)


class Sandbox(_Machine):
    def __init__(
        self,
        *,
        sandbox_id: str,
        endpoint_url: str | None,
        client: aiohttp.ClientSession,
        config: models.ClientConfig,
        client_lease: _transport.SharedClient | None = None,
        sidecars: Iterable[str] = (),
    ) -> None:
        endpoint = _transport.SandboxEndpoint(
            endpoint_url, config.base_url if config.endpoints_via_base_url else None
        )
        super().__init__(_transport.Target(client, config, endpoint, sandbox_id))
        self.sandbox_id = sandbox_id
        self._client = client
        self._config = config
        self._client_lease = client_lease
        self.sidecars: Mapping[str, SidecarHandle] = MappingProxyType({
            name: SidecarHandle(self._target, name) for name in sidecars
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
        client: aiohttp.ClientSession | None,
        config: models.ClientConfig | None,
    ) -> list["Sandbox"]:
        """A ``count`` selects the batch endpoint, which also restores checkpoints."""
        fields = {**request, "count": count, "snapshot_id": snapshot_id}
        # APIs without nested containers reject the field, so send it only when set.
        if not fields.get("cgroup_delegation"):
            fields.pop("cgroup_delegation", None)
        if fields.get("platform_tools") is not False:
            fields.pop("platform_tools", None)
        body = pydantic_core.to_json(
            {key: value for key, value in fields.items() if value is not None},
            exclude_none=True,
        )
        config = config if config is not None else models.ClientConfig()
        client, lease = _transport.SharedClient.acquire(client, config)
        try:
            created = await _post_create(
                client,
                count,
                body,
                idempotency_key=idempotency_key,
                timeout_s=config.lifecycle_timeout_s,
                connect_timeout_s=config.connect_timeout_s,
                config=config,
            )
        except BaseException:
            if lease is not None:
                await lease.release()
            raise
        if lease is not None:
            lease.references += len(created) - 1
        return [
            cls(
                sandbox_id=item.sandbox_id,
                endpoint_url=item.endpoint_url,
                client=client,
                config=config,
                client_lease=lease,
                sidecars=sidecars,
            )
            for item in created
        ]

    @overload
    @classmethod
    async def create(
        cls,
        *,
        snapshot_id: None = None,
        idempotency_key: str | None = None,
        client: aiohttp.ClientSession | None = None,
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
        client: aiohttp.ClientSession | None = None,
        config: models.ClientConfig | None = None,
        **request: Unpack[BatchOptions],
    ) -> "Sandbox": ...

    @classmethod
    async def create(
        cls,
        *,
        snapshot_id: str | None = None,
        idempotency_key: str | None = None,
        client: aiohttp.ClientSession | None = None,
        config: models.ClientConfig | None = None,
        **request: Unpack[CreateOptions],
    ) -> "Sandbox":
        """Create one sandbox; a checkpoint restore is a batch of one."""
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
            client=client,
            config=config,
        )
        if (setup := request.get("setup")) is not None:
            try:
                await sandbox._wait_for_setup(setup.timeout_seconds)
            except BaseException:
                with suppress(errors.SandboxSDKError):
                    await sandbox.__aexit__(None, None, None)
                raise
        return sandbox

    @classmethod
    async def create_many(
        cls,
        count: int,
        *,
        snapshot_id: str | None = None,
        idempotency_key: str | None = None,
        client: aiohttp.ClientSession | None = None,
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
                client=client,
                config=config,
            )
        )

    @classmethod
    async def get(
        cls,
        sandbox_id: str,
        *,
        client: aiohttp.ClientSession | None = None,
        config: models.ClientConfig | None = None,
    ) -> "Sandbox":
        config = config if config is not None else models.ClientConfig()
        client, lease = _transport.SharedClient.acquire(client, config)
        try:
            payload = await _transport.call(
                client,
                api.get_sandbox(sandbox_id=sandbox_id),
                config=config,
                timeout=_transport.timeout(
                    config.request_timeout_s, connect=config.connect_timeout_s
                ),
            )
        except BaseException:
            if lease is not None:
                await lease.release()
            raise
        status = models.SandboxStatus.model_validate_json(payload)
        return cls(
            sandbox_id=status.sandbox_id,
            endpoint_url=status.endpoint_url,
            client=client,
            config=config,
            client_lease=lease,
            sidecars=status.sidecars,
        )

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
        sort: models.SandboxSort = "created_at",
        direction: models.SortDirection = "desc",
        limit: int | None = None,
        client: aiohttp.ClientSession | None = None,
        config: models.ClientConfig | None = None,
    ) -> list[models.SandboxStatus]:
        """List sandboxes matching every filter; filters take one or more values."""
        filters = metadata_filter(metadata)
        sandboxes: list[models.SandboxStatus] = []
        cursor: models.SandboxListCursor | None = None
        config = config if config is not None else models.ClientConfig()
        async with _transport.borrowed(client, config) as session:
            while limit is None or len(sandboxes) < limit:
                size = 1_000 if limit is None else min(1_000, limit - len(sandboxes))
                response = models.SandboxListResponse.model_validate_json(
                    await _transport.call(
                        session,
                        api.list_sandboxes(
                            sort=sort,
                            direction=direction,
                            limit=size,
                            metadata=filters,
                            cursor=cursor if cursor is not None else UNSET,
                            phase=[
                                common_models.SandboxPhase(value).value
                                for value in metadata_values(phase)
                            ],
                            image=list(metadata_values(image)),
                            node=list(metadata_values(node)),
                            sandbox_id=list(metadata_values(sandbox_id)),
                            checkpoint_id=list(metadata_values(checkpoint_id)),
                        ),
                        config=config,
                        timeout=_transport.timeout(
                            config.request_timeout_s, connect=config.connect_timeout_s
                        ),
                    )
                )
                sandboxes += response.sandboxes
                cursor = response.next_cursor
                if cursor is None:
                    break
        return sandboxes

    async def status(self) -> models.SandboxStatus:
        payload = await _transport.call(
            self._client,
            api.get_sandbox(sandbox_id=self.sandbox_id),
            config=self._config,
            timeout=_transport.timeout(
                self._config.request_timeout_s, connect=self._config.connect_timeout_s
            ),
        )
        status = models.SandboxStatus.model_validate_json(payload)
        self._target.endpoint.url = status.endpoint_url
        return status

    async def readiness(self) -> models.SandboxReadiness:
        """Read the live probe state of the sandbox and its sidecars once."""
        return await _readiness(self._target, 0)

    async def wait_until_ready(self, timeout: float = 60.0) -> None:
        """Wait until the sandbox and every sidecar pass their readiness probes.

        Long-polls the API in requests of at most 15 minutes. A sidecar service
        that exits before it is ready raises `SandboxSDKError` with
        `SidecarStartFailed`, as during create; `TimeoutError` names the VMs still
        not ready after `timeout` seconds.
        """
        remaining = timeout
        while True:
            poll = min(remaining, _MAX_READY_POLL_S)
            readiness = await _readiness(self._target, poll)
            remaining -= poll
            if readiness.ready:
                return
            if remaining <= 0:
                break
        waiting = [] if readiness.health.ready else ["sandbox"]
        waiting += [
            name for name, sidecar in readiness.sidecars.items() if not sidecar.ready
        ]
        raise TimeoutError(
            f"Sandbox {self.sandbox_id} was not ready after {timeout}s: "
            f"{', '.join(waiting)}"
        )

    async def _lifecycle(self, wire: Request) -> None:
        await _transport.call(
            self._client,
            wire,
            config=self._config,
            timeout=_transport.timeout(
                self._config.lifecycle_timeout_s, connect=self._config.connect_timeout_s
            ),
        )

    async def _owned_lifecycle(self, wire: Request) -> None:
        """Pause or resume at the sandbox endpoint, else at the base URL.

        A plain 404 means nothing at the endpoint routes the call (an older gateway
        or leaf); the base URL still serves it.
        """
        wire = replace(
            wire, headers=(*wire.headers, ("Idempotency-Key", uuid.uuid4().hex))
        )
        owned = self._owned(wire)
        if owned is wire:
            await self._lifecycle(wire)
            return
        try:
            await self._lifecycle(owned)
        except errors.SandboxSDKError as error:
            match error.detail:
                case errors.ApiError(status=404):
                    await self._lifecycle(wire)
                case _:
                    raise

    def _owned(self, wire: Request) -> Request:
        """Send a pause or resume to the API that serves this sandbox's guest calls.

        It is the API in the sandbox's own region, next to its node, which commits
        pauses and resumes itself. Other calls stay on the base URL, whose responses
        carry the endpoint.
        """
        if self._target.endpoint.url is None:
            return wire
        return wire.at(self._target.endpoint.path(""))

    async def _wait_for_setup(self, timeout_s: float) -> None:
        """Poll until the setup ends; the API deletes a sandbox whose setup failed."""
        with anyio.fail_after(self._config.lifecycle_timeout_s + timeout_s):
            while (status := await self.status()).phase is not (
                common_models.SandboxPhase.RUNNING
            ):
                setup = status.setup
                if setup and setup.state is common_models.SetupState.FAILED:
                    raise errors.api_error(
                        422, f"setup of {self.sandbox_id} failed: {setup.error}"
                    )
                if status.phase is not common_models.SandboxPhase.PENDING:
                    raise errors.api_error(
                        409, f"sandbox {self.sandbox_id} entered {status.phase}"
                    )
                await anyio.sleep(self._config.poll_interval_s)

    async def _wait_for_phase(
        self, target_phase: common_models.SandboxPhase
    ) -> models.SandboxStatus:
        with anyio.fail_after(self._config.lifecycle_timeout_s):
            while (status := await self.status()).phase is not target_phase:
                if status.phase in {
                    common_models.SandboxPhase.FAILED,
                    common_models.SandboxPhase.TERMINATED,
                }:
                    raise errors.api_error(
                        409, f"sandbox {self.sandbox_id} entered {status.phase}"
                    )
                await anyio.sleep(self._config.poll_interval_s)
        return status

    @overload
    async def pause(
        self, *, wait: Literal[True] = True, ttl_seconds: int | None = None
    ) -> str: ...

    @overload
    async def pause(
        self, *, wait: Literal[False], ttl_seconds: int | None = None
    ) -> str | None: ...

    async def pause(
        self, *, wait: bool = True, ttl_seconds: int | None = None
    ) -> str | None:
        """Checkpoint and pause the sandbox; return the checkpoint ID.

        A guest call that resumed the sandbox before the pause returned still
        counts: the checkpoint was committed. With `wait=False`, return once the
        API committed the checkpoint, without polling for PAUSED; the ID is then
        None unless such a call resumed it, and `status().snapshot_id` names it.
        The API deletes the checkpoint `ttl_seconds` after it is taken, 7 days by
        default and at most.
        """
        try:
            await self._owned_lifecycle(
                api.pause_sandbox(
                    sandbox_id=self.sandbox_id,
                    pause_sandbox_request={"ttl_seconds": ttl_seconds}
                    if ttl_seconds is not None
                    else UNSET,
                )
            )
        except errors.SandboxSDKError as error:
            match error.detail:
                case errors.PauseCommittedThenResumed(snapshot_id=snapshot_id):
                    return snapshot_id
            raise
        if not wait:
            return None
        status = await self._wait_for_phase(common_models.SandboxPhase.PAUSED)
        assert status.snapshot_id is not None, "Paused sandbox has no checkpoint ID"
        return status.snapshot_id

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
        default and at most.
        """
        request = common_models.SnapshotSandboxRequest(
            kind=kind, metadata=dict(metadata or {}), ttl_seconds=ttl_seconds
        )
        payload = await _transport.call(
            self._client,
            api.snapshot_sandbox(
                sandbox_id=self.sandbox_id,
                idempotency_key=uuid.uuid4().hex,
                snapshot_sandbox_request=request.model_dump(
                    mode="json", exclude_none=True
                ),
            ),
            config=self._config,
            timeout=_transport.timeout(
                self._config.lifecycle_timeout_s, connect=self._config.connect_timeout_s
            ),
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
        return await export_checkpoint(
            await self.snapshot(kind="disk"),
            image=image,
            format=format,
            secret=secret,
            wait=wait,
            client=self._client,
            config=self._config,
        )

    async def resume(self, *, wait: bool = True) -> None:
        """Restore the sandbox from its checkpoint.

        With `wait=False`, return once the restore is queued: guest calls made
        meanwhile wait server-side until the sandbox runs.
        """
        await self._owned_lifecycle(api.resume_sandbox(sandbox_id=self.sandbox_id))
        if wait:
            await self._wait_for_phase(common_models.SandboxPhase.RUNNING)

    async def set_ttl(self, seconds: int | None) -> models.SandboxStatus:
        """Delete the sandbox `seconds` from now, or never with None. Guest
        operations within 5 minutes of the deadline move it 30 minutes out.
        """
        payload = await _transport.call(
            self._client,
            api.set_sandbox_ttl(
                sandbox_id=self.sandbox_id,
                set_sandbox_ttl_request={"ttl_seconds": seconds},
            ),
            config=self._config,
            timeout=_transport.timeout(
                self._config.request_timeout_s, connect=self._config.connect_timeout_s
            ),
        )
        return models.SandboxStatus.model_validate_json(payload)

    async def set_memory(self, limit: str) -> models.SandboxStatus:
        """Change the running sandbox's memory limit; its request is capped at it."""
        payload = await _transport.call(
            self._client,
            api.set_sandbox_memory(
                sandbox_id=self.sandbox_id,
                set_sandbox_memory_request=common_models.SetSandboxMemoryRequest(
                    memory_limit=limit
                ),
            ),
            config=self._config,
            timeout=_transport.timeout(
                self._config.request_timeout_s, connect=self._config.connect_timeout_s
            ),
        )
        return models.SandboxStatus.model_validate_json(payload)

    async def sync_volumes(self, *, timeout: float = 30.0) -> None:
        """Commit the volume writes of this sandbox and its sidecars made before the
        call, and refresh their view of what other sandboxes committed.

        Call it on a writer before another sandbox reads, and on the reader to see
        new files at once. Raises `SandboxSDKError` naming the mount that failed.
        """
        await _transport.call(
            self._client,
            api.sync_volumes(
                sandbox_id=self.sandbox_id,
                sync_volumes_request={"timeout_ms": round(timeout * 1000)},
            ),
            config=self._config,
            timeout=_transport.timeout(
                self._config.request_timeout_s,
                connect=self._config.connect_timeout_s,
                read=timeout + self._config.request_timeout_s,
            ),
        )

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
        await _transport.call(
            self._client,
            api.update_volume_credentials(
                sandbox_id=self.sandbox_id,
                update_volume_credentials_request={
                    key: value for key, value in body.items() if value is not None
                },
            ),
            config=self._config,
            timeout=_transport.timeout(
                self._config.request_timeout_s, connect=self._config.connect_timeout_s
            ),
        )

    async def kill(self) -> None:
        await self._lifecycle(api.delete_sandbox(sandbox_id=self.sandbox_id))

    async def __aenter__(self) -> "Sandbox":
        return self

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_value: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        with anyio.CancelScope(shield=True):
            try:
                await self.kill()
            finally:
                lease, self._client_lease = self._client_lease, None
                if lease is not None:
                    await lease.release()
