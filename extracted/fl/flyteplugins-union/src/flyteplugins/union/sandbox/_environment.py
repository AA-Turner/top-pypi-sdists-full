"""``SandboxEnvironment``: declare a sandbox configuration once and open sandboxes from tasks, scripts, or apps.

A sandbox has no container image. It boots Debian with Python, sized by
``resources`` (CPU and memory), with the environment's variables, secrets, and
network policy::

    code_runner = sandbox.SandboxEnvironment(
        name="code-runner",
        resources=flyte.Resources(cpu=2, memory="2Gi"),
        network=sandbox.Network.pypi(),
    )

    @agent_env.task
    async def agent() -> str:
        async with code_runner.session("check-pandas") as sb:
            await sb.run("pip install pandas")
            r = await sb.run(["python", "-c", "import pandas; print(pandas.__version__)"])
            return r.stdout

Unsupported options raise :class:`SandboxUsageError`; see "Not supported yet"
in :mod:`flyteplugins.union.sandbox`.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable, Dict, List, Literal, Mapping, Optional, Sequence, Tuple, Union

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte import Environment, Resources, Secret
from flyte._deployer import DeploymentContext, register_deployer
from flyte._environment import is_snake_or_kebab_with_numbers
from flyte._secret import SecretRequest

from flyteplugins.union.errors import SandboxSessionError, SandboxUsageError
from flyteplugins.union.io._sandbox_volume import SandboxSnapshot, SandboxVolume
from flyteplugins.union.sandbox import _session
from flyteplugins.union.sandbox._cache import CACHE_PATH, cache_env
from flyteplugins.union.sandbox._client import SandboxClient, cancelled
from flyteplugins.union.sandbox._sandbox import (
    DEFAULT_KEEP,
    Duration,
    Sandbox,
    SnapshotFuture,
    _auth,
    keep_seconds,
    seconds,
)
from flyteplugins.union.sandbox._session import NetworkMode, RuntimeClass, SessionSpec
from flyteplugins.union.sandbox._volumes import (
    MAX_MOUNTS,
    MOUNTS_BACKEND,
    MountMode,
    ScratchVolume,
    SessionDisk,
    SessionMounts,
    SessionVolume,
    disk_fields,
    disk_of,
    keep_fields,
    mounts_fields,
    mounts_of,
    snapshot_fields,
)

logger = logging.getLogger(__name__)

#: Where each error for an unsupported option points.
_SEE = "see 'Not supported yet' in flyteplugins.union.sandbox"


#: What leaving an ``env.connect`` block does to its sandbox.
OnExit = Literal["detach", "suspend", "close"]
_ON_EXIT = ("detach", "suspend", "close")


def _unsupported(what: str, why: str) -> SandboxUsageError:
    return SandboxUsageError(f"sandbox sessions do not support {what} yet: {why}; {_SEE}")


def _check_name(name: Any) -> None:
    """A session's name is a non-empty string: what the session is for."""
    if not isinstance(name, str) or not name.strip():
        raise SandboxUsageError(
            f'a sandbox session needs a name saying what it is for, e.g. env.session("build"); got {name!r}'
        )


def _check_resources(resources: Any) -> None:
    """A session's VM is sized by cpu and memory alone."""
    if resources is None:
        return
    for name in ("gpu", "disk", "shm"):
        if getattr(resources, name, None) is not None:
            raise _unsupported(f"resources {name}=", "a session's VM is sized by cpu and memory only")


@dataclass(frozen=True)
class Network:
    """Outbound network policy for a sandbox. Default: none (loopback only).

    Enforced outside the sandbox on TCP and UDP traffic. Private network ranges
    (cluster pods, services, and nodes) are blocked unless ``allow_cidrs``
    includes them. Link-local addresses (cloud metadata) and loopback are
    always blocked. TLS stays end-to-end.
    """

    #: Allow all outbound traffic except the blocked ranges above.
    open: bool = False
    #: Allow outbound traffic only to these domains (``*.example.com`` matches
    #: subdomains). Other names do not resolve, and TLS server names must match.
    allow_domains: Tuple[str, ...] = ()
    #: Allow outbound traffic only to these CIDR ranges (combined with ``allow_domains``).
    allow_cidrs: Tuple[str, ...] = ()

    def __post_init__(self):
        for field_name in ("allow_domains", "allow_cidrs"):
            value = getattr(self, field_name)
            if isinstance(value, str):
                value = (value,)
            if not all(isinstance(v, str) and v for v in value):
                raise SandboxUsageError(f"Network {field_name}= is a sequence of non-empty strings, not {value!r}")
            object.__setattr__(self, field_name, tuple(value))
        self._mode()

    @classmethod
    def blocked(cls) -> Network:
        """No outbound network (the default)."""
        return cls()

    @classmethod
    def internet(cls) -> Network:
        """Allow all outbound internet traffic (private and link-local ranges remain blocked)."""
        return cls(open=True)

    @classmethod
    def pypi(cls) -> Network:
        """Allow outbound traffic to PyPI only, for ``pip install``."""
        return cls.allow("pypi.org", "*.pypi.org", "files.pythonhosted.org")

    @classmethod
    def allow(cls, *domains: str, cidrs: Union[str, Sequence[str]] = ()) -> Network:
        """Allow outbound traffic only to the given ``domains`` and ``cidrs``."""
        return cls(allow_domains=tuple(domains), allow_cidrs=cidrs)  # type: ignore[arg-type]

    def _mode(self) -> NetworkMode:
        if self.open and (self.allow_domains or self.allow_cidrs):
            raise SandboxUsageError("a sandbox network is either open or an allowlist, not both")
        if self.allow_domains or self.allow_cidrs:
            return "allowlist"
        return "host" if self.open else "none"

    def _allow(self) -> Tuple[str, ...]:
        return tuple(self.allow_domains) + tuple(self.allow_cidrs)

    def _hint(self, env_name: str) -> str:
        """What to say when a command fails, in case the network is why."""
        set_it = f"set network= on SandboxEnvironment {env_name!r} (Network.pypi(), .internet() or .allow(...))"
        if self._mode() == "none":
            return f"hint: this sandbox has no network; if the command needed it, {set_it}"
        if self._mode() == "allowlist":
            return f"hint: this sandbox reaches only {', '.join(self._allow())}; if the command needed more, {set_it}"
        return ""


@dataclass(repr=True)
class SandboxEnvironment(Environment):
    """Configuration for sandboxes opened with :meth:`session` or :meth:`connect`.

    A sandbox has no container image: it boots Debian with Python on its own
    disk. Set :attr:`base_disk` to start every new sandbox on a private copy of
    a previously committed disk.

    It is a flyte environment, so ``flyte deploy`` and a task environment's
    ``depends_on`` accept it; deploying it builds and registers nothing.
    """

    #: Environment name, in snake_case or kebab-case.
    name: str
    #: CPU and memory per sandbox (default 1 vCPU, 1 GiB). Only ``cpu`` and ``memory`` are supported.
    resources: Optional[Resources] = None
    #: Environment variables set for every command. Overrides defaults added by ``mount_cache=True``.
    env_vars: Optional[Dict[str, str]] = None
    #: Secrets injected into the sandbox, as on a Flyte task.
    secrets: Optional[SecretRequest] = None
    #: Outbound network policy; default none (:meth:`Network.blocked`).
    network: Network = field(default_factory=Network)
    #: Maximum lifetime of one sandbox run, in seconds or as a ``timedelta`` (default 1 hour).
    max_duration: Duration = 3600
    #: Queue for sandbox runs; empty inherits the caller's queue.
    queue: str = ""
    #: Labels for standalone sandbox runs (``env.session`` outside a task, and
    #: ``env.connect`` everywhere, including inside a task). Ignored by
    #: ``env.session`` inside a task.
    labels: Optional[Dict[str, str]] = None
    #: Publish each sandbox's disk as an artifact on normal exit: ``True`` uses
    #: the sandbox's name, a string uses that name, ``False`` disables it.
    #: ``env.connect`` always publishes under the sandbox's name.
    publish_on_exit: Union[bool, str] = False
    #: How often a running sandbox flushes its disk to storage (seconds or
    #: ``timedelta``), shortening the final commit. ``None`` disables periodic flushes.
    disk_flush_interval: Optional[Duration] = None
    #: Sandbox runtime: ``"microvm"`` (default) or ``"gvisor"``.
    runtime_class: RuntimeClass = "microvm"
    #: Committed :class:`SandboxVolume` each new sandbox starts on a private copy of;
    #: ``None`` starts on a fresh disk.
    base_disk: Optional[SandboxVolume] = None
    #: Mount an unpersisted cache disk at ``/cache`` and set cache environment
    #: variables for common package managers and build tools (``"microvm"`` only).
    mount_cache: bool = False

    # Inherited from flyte's Environment, and not parameters here: a sandbox
    # has no container image and is not a pod. They keep the values flyte's
    # deploy and run read (``image=None`` builds no image).
    image: Any = field(default=None, init=False, repr=False, compare=False)
    pod_template: Any = field(default=None, init=False, repr=False, compare=False)
    service_account: Optional[str] = field(default=None, init=False, repr=False, compare=False)
    interruptible: bool = field(default=False, init=False, repr=False, compare=False)
    include: Tuple[str, ...] = field(default=(), init=False, repr=False, compare=False)
    description: Optional[str] = field(default=None, init=False, repr=False, compare=False)
    depends_on: List[Environment] = field(default_factory=list, init=False, repr=False, compare=False)

    def __post_init__(self):
        if not isinstance(self.name, str) or not is_snake_or_kebab_with_numbers(self.name):
            raise SandboxUsageError(f"name= must be in snake_case or kebab-case, got {self.name!r}")
        if self.resources is not None and not isinstance(self.resources, Resources):
            raise SandboxUsageError(f"resources= is a flyte.Resources, not {type(self.resources).__name__}")
        if self.env_vars is not None and not (
            isinstance(self.env_vars, dict)
            and all(isinstance(k, str) and isinstance(v, str) for k, v in self.env_vars.items())
        ):
            raise SandboxUsageError(f"env_vars= is a dict of strings to strings, not {self.env_vars!r}")
        if self.secrets and not isinstance(self.secrets, (str, Secret, list)):
            raise SandboxUsageError(f"secrets= is a flyte.Secret, a str or a list of them, not {self.secrets!r}")
        if not isinstance(self.network, Network):
            raise SandboxUsageError(f"network= is a sandbox.Network, not {type(self.network).__name__}")
        _check_resources(self.resources)
        seconds(self.max_duration, "max_duration")
        if self.disk_flush_interval is not None:
            seconds(self.disk_flush_interval, "disk_flush_interval")
        if self.labels is not None and not (
            isinstance(self.labels, dict)
            and all(isinstance(k, str) and isinstance(v, str) for k, v in self.labels.items())
        ):
            raise SandboxUsageError(f"labels= is a dict of strings to strings, not {self.labels!r}")
        if self.runtime_class not in _session.SESSION_TASK_TYPES:
            classes = ", ".join(repr(c) for c in _session.SESSION_TASK_TYPES)
            raise SandboxUsageError(f"runtime_class= is one of {classes}, not {self.runtime_class!r}")
        if not isinstance(self.publish_on_exit, (bool, str)) or self.publish_on_exit == "":
            raise SandboxUsageError(
                f"publish_on_exit= is True, False or the artifact's name, not {self.publish_on_exit!r}"
            )
        _check_base_disk(self.base_disk)
        if not isinstance(self.mount_cache, bool):
            raise SandboxUsageError(f"mount_cache= is True or False, not {self.mount_cache!r}")
        if self.mount_cache and self.runtime_class != "microvm":
            raise SandboxUsageError(
                f"mount_cache=True needs runtime_class='microvm': a {self.runtime_class} sandbox has no cache disk"
            )
        # Sessions suspended through this environment object, by name: (their
        # session, the generation of their snapshot).
        self._suspended: Dict[str, Tuple[_session.Ready, int]] = {}
        # Each suspended session's mounts' modes, by path: what a resume in
        # place may name in mounts= (the same paths, in the same mode).
        self._suspended_mounts: Dict[str, Dict[str, MountMode]] = {}
        # Registers it with flyte, for flyte deploy to find.
        super().__post_init__()

    def _disk_flush_interval(self) -> Optional[float]:
        if self.disk_flush_interval is None:
            return None
        return seconds(self.disk_flush_interval, "disk_flush_interval")

    def _disk_volume(self, volume: SessionVolume) -> SessionVolume:
        """The disk a new session starts on: ``volume`` if given, else
        :attr:`base_disk` (None for a new, empty one)."""
        return self.base_disk if volume is None else volume

    def _spec(self) -> SessionSpec:
        return SessionSpec(
            max_duration=seconds(self.max_duration, "max_duration"),
            network=self.network._mode(),
            network_allow=self.network._allow(),
            secrets=self.secrets,
            # A cache disk comes with the variables that point tools at it; the
            # environment's own win.
            env_vars=tuple(sorted({**(cache_env() if self.mount_cache else {}), **(self.env_vars or {})}.items())),
            resources=self.resources,
            queue=self.queue,
            labels=tuple(sorted((self.labels or {}).items())),
            runtime_class=self.runtime_class,
            mount_cache=self.mount_cache,
        )

    @contextlib.asynccontextmanager
    async def session(
        self,
        name: str,
        *,
        disk: SessionDisk = None,
        mounts: SessionMounts = None,
        snapshot: Optional[Union[SandboxSnapshot, SnapshotFuture]] = None,
        ready_timeout: Duration = 120,
    ) -> AsyncIterator[Sandbox]:
        """Start an ephemeral sandbox and yield its :class:`Sandbox`.

        The sandbox is yielded once ready and closed gracefully
        (:meth:`Sandbox.close`) when the ``async with`` block exits. Raises
        :class:`SandboxSessionError` if it is not ready within
        ``ready_timeout`` (seconds or a ``timedelta``). Outside a task, asking
        the control plane which dataplane serves the sandbox, once it is ready,
        is not bounded by it.

        Inside a task, the sandbox runs as a child action of the task. Outside
        a task (in a script or app), it runs as a standalone sandbox (Flyte
        must be initialized with a project and domain), and another process can
        attach to it via ``connect(sb.name, create=False)`` while it runs.

        ``name`` is a non-empty label for what the sandbox is for (such as
        ``"build"`` or ``"test"``). Resuming a suspended sandbox in place keeps
        its original name.

        ``disk`` sets the sandbox's own disk:

        - ``None`` (default): a private copy of :attr:`base_disk`, or a fresh
          disk if :attr:`base_disk` is ``None``.
        - A committed :class:`SandboxVolume` (or a :class:`SandboxSnapshot`,
          using its disk alone): a private copy of that disk; the source volume
          is unchanged.
        - ``"scratch"``: a local disk that cannot be committed, forked,
          snapshotted, suspended, or published, and cannot be combined with
          ``mounts`` or ``disk_flush_interval``.

        ``mounts`` maps absolute mount paths to committed block volumes, for
        example ``{"/data": ro_vol, "/ckpt": Mount(ckpt, mode="rw")}``. Each
        mount is a private copy; read-only is the default. Writes to a
        read-write mount are discarded on close, cancel, or failure unless you
        call ``await sb.mounts[path].commit()``. At most 6 mounts are allowed
        (at most 4 when ``mount_cache=True``, and none at, over, or under
        ``/cache``). For untrusted code, mount volumes read-only.

        ``snapshot`` (a :class:`SandboxSnapshot` or :class:`SnapshotFuture`,
        mutually exclusive with ``disk``) restores disk, memory, and running
        processes. It resumes the paused sandbox in place only when it was
        suspended through this same ``SandboxEnvironment`` object in this
        process and is still within its ``keep`` duration; otherwise it starts
        a new sandbox restored from the snapshot. Restored processes see the
        pause as a clock jump and lose open network connections. A snapshot
        carries the mounts it was taken with; ``mounts`` may only repeat those
        same paths in the same modes.
        """
        async with self._start_session(
            name, volume=disk_of(disk), volumes=mounts, snapshot=snapshot, ready_timeout=ready_timeout
        ) as sb:
            yield sb

    @contextlib.asynccontextmanager
    async def _start_session(
        self,
        name: str,
        *,
        volume: SessionVolume = None,
        volumes: SessionMounts = None,
        snapshot: Optional[Union[SandboxSnapshot, SnapshotFuture]] = None,
        ready_timeout: Duration = 120,
        mounts_owner: Optional[str] = None,
    ) -> AsyncIterator[Sandbox]:
        """:meth:`session`, and for a fork (:meth:`Sandbox.fork`) the token
        its parent's volumes are recorded under in its disk
        (``mounts_owner``), which the child names to mount them."""
        _check_name(name)
        mounts = mounts_of(volumes)
        _check_cache_mounts(mounts, self.mount_cache)
        if snapshot is not None:
            if volume is not None:
                raise SandboxUsageError("a session takes disk= or snapshot=, not both")
            if isinstance(snapshot, SnapshotFuture):
                # A session suspended here is resumed without waiting for the
                # commit, on a node that lets it be (once the commit is pinned).
                resumed = await self._resume_before_commit(snapshot, mounts)
                if resumed is not None:
                    try:
                        yield resumed
                    finally:
                        await resumed.close()
                    return
                snapshot = await self._committed(snapshot)
            if not isinstance(snapshot, SandboxSnapshot):
                raise SandboxUsageError(
                    f"snapshot= takes a SandboxSnapshot (from sb.snapshot() or sb.suspend()) or a SnapshotFuture, "
                    f"not a {type(snapshot).__name__}"
                )
            resumed = await self._resume_in_place(snapshot.origin_session, snapshot.generation, mounts)
            if resumed is not None:
                try:
                    yield resumed
                finally:
                    await resumed.close()
                return
            disk = snapshot_fields(snapshot)
        else:
            disk = disk_fields(self._disk_volume(volume))
        disk = keep_fields(
            disk,
            session=name,
            publish=self.publish_on_exit,
            disk_flush_interval=self._disk_flush_interval(),
        )
        if (mounts or mounts_owner) and disk.get("disk") == "scratch":
            raise SandboxUsageError(
                "a session that mounts volumes can't be on disk='scratch': its mounts are checkpointed with its disk"
            )
        disk.update(mounts_fields(mounts))
        if mounts_owner:
            disk["disk_mounts_owner"] = mounts_owner
            disk["backend"] = MOUNTS_BACKEND
        ready = await _session.start(
            self._spec(),
            name=name,
            ready_timeout=seconds(ready_timeout, "ready_timeout"),
            env_name=self.name,
            disk=disk,
        )
        try:
            sb = await Sandbox._open(
                ready,
                hint=self.network._hint(self.name),
                env=self,
                scratch=disk["disk"] == "scratch",
            )
        except BaseException:
            await ready.stop("sandbox session did not answer")
            raise
        try:
            yield sb
        finally:
            await sb.close()

    @contextlib.asynccontextmanager
    async def connect(
        self,
        name: str,
        *,
        create: bool = True,
        disk: SessionDisk = None,
        mounts: SessionMounts = None,
        snapshot: Optional[Union[SandboxSnapshot, SnapshotFuture]] = None,
        ready_timeout: Duration = 120,
        on_exit: OnExit = "detach",
        keep: Duration = DEFAULT_KEEP,
        on_phase: Optional[Callable[[_session.ConnectPhase], None]] = None,
    ) -> AsyncIterator[Sandbox]:
        """Connect to the durable :class:`Sandbox` named ``name``, creating it if needed.

        Always uses a standalone sandbox (even when called inside a task, so
        :attr:`labels` apply). ``name`` must be 1 to 30 characters from
        letters, digits, ``.``, ``_``, and ``-``, unique within the configured
        project and domain.

        Behavior depends on the sandbox's current state:

        - **Missing:** created using this environment, ``disk`` (or
          :attr:`base_disk`), and ``mounts``; ``sb.connected == "created"``.
        - **Starting:** waited on until ready.
        - **Running:** joined as is (``sb.connected == "attached"``).
        - **Suspended (within ``keep``):** resumed in place with processes
          intact (``sb.connected == "resumed"``).
        - **Ended (closed, past ``keep``, or past ``max_duration``):** starts a
          new run (``sb.generation`` increments, ``sb.connected == "restored"``)
          from its published disk, and memory too if it ended suspended.

        An existing sandbox keeps its original resources, network, mounts, and
        :attr:`Sandbox.base_disk`. If this environment's :attr:`base_disk`
        differs from the existing sandbox's, a warning is logged.

        Connected sandboxes always publish their disk when a run ends, under
        ``name`` (overriding :attr:`publish_on_exit`), so ``disk="scratch"``
        raises :class:`SandboxUsageError`.

        ``create=False`` only connects to an existing running or suspended
        sandbox. It raises :class:`SandboxNotFound` if none exists and
        :class:`SandboxSessionError` if it has ended. Cannot be combined with
        ``disk``, ``mounts``, or ``snapshot``.

        ``mounts`` applies only when creating a new sandbox; existing sandboxes
        keep their mounts. Read-write mounts carry uncommitted writes forward
        across runs of the same durable sandbox (without committing a new
        version of the source volume). ``sb.mounts`` lists active mounts on
        every connect.

        ``snapshot`` (a :class:`SandboxSnapshot`, or a :class:`SnapshotFuture`
        whose save is awaited first; mutually exclusive
        with ``disk``, ``mounts``, and ``create=False``) restores a newly
        created sandbox from that snapshot with its memory, processes, and
        mounts. The environment's CPU and memory must match ``snapshot.vcpus``
        and ``snapshot.mem_mib``.

        Exiting the ``async with`` block applies ``on_exit`` (unless the block
        already closed, suspended, cancelled, or detached the sandbox):

        - ``"detach"`` (default): disconnects and leaves the sandbox running.
        - ``"suspend"``: pauses the sandbox for ``keep`` (seconds or
          ``timedelta``, at most 1 hour; ``0`` ends it once its snapshot is
          committed). If suspending fails, the sandbox is left running and
          ``sb.left == "suspend_failed"``.
        - ``"close"``: closes the sandbox and waits for its run to finish.

        Waits up to ``ready_timeout`` (seconds or ``timedelta``) before raising
        :class:`SandboxSessionError`. Outside the cluster, asking the control
        plane which dataplane serves the sandbox is not bounded by it, though
        the time it takes comes out of it. A failed connect only deletes a
        sandbox it created itself, never a pre-existing one.

        ``on_phase``, if given, is called with a :class:`ConnectPhase` on each
        progress transition. It runs on the connect event loop and should
        return immediately.
        """
        _check_name(name)
        if on_exit not in _ON_EXIT:
            raise SandboxUsageError(f"on_exit= is one of {', '.join(map(repr, _ON_EXIT))}, not {on_exit!r}")
        keep_s = keep_seconds(keep)
        remote_session = _session._remote()
        remote_session.check_connect_name(name)
        volume, volumes = disk_of(disk), mounts
        if isinstance(volume, ScratchVolume):
            raise SandboxUsageError(
                f"sandbox {name} can't be connected to with disk='scratch': a connected sandbox publishes its disk "
                f"when its run ends, for its next run to start from, and a scratch disk stays on its node. Leave "
                f"disk= out, or pass a SandboxVolume"
            )
        if not create and volume is not None:
            raise SandboxUsageError(
                f"sandbox {name}: disk= is what a new sandbox's disk starts from, and create=False creates none"
            )
        if not create and volumes is not None:
            raise SandboxUsageError(
                f"sandbox {name}: mounts= is what a new sandbox mounts, and create=False creates none"
            )
        if snapshot is not None:
            if not create:
                raise SandboxUsageError(
                    f"sandbox {name}: snapshot= is what a new sandbox is restored from, and create=False creates none"
                )
            if volume is not None:
                raise SandboxUsageError(f"sandbox {name}: takes disk= or snapshot=, not both")
            if volumes is not None:
                raise SandboxUsageError(
                    f"sandbox {name}: a sandbox restored from a snapshot mounts the volumes the snapshot took, "
                    f"and takes no mounts="
                )
            if isinstance(snapshot, SnapshotFuture):
                # A new sandbox is restored from it, so its save must be done.
                snapshot = await snapshot.wait()
            if not isinstance(snapshot, SandboxSnapshot):
                raise SandboxUsageError(
                    f"snapshot= takes a SandboxSnapshot (from sb.snapshot() or sb.suspend()) or a SnapshotFuture, "
                    f"not a {type(snapshot).__name__}"
                )
        mounts = mounts_of(volumes)
        _check_cache_mounts(mounts, self.mount_cache)
        if create and isinstance(self.publish_on_exit, str) and self.publish_on_exit != name:
            logger.info(
                "sandbox %s: its disk is published as %r, its own name, not %r: its next run starts from it",
                name,
                name,
                self.publish_on_exit,
            )
        # Only a connect that may create one says what a new sandbox's disk is.
        disk = None
        if create:
            # Never resumed in place, as a session's snapshot may be: that
            # would be the sandbox it was taken of, not a new one.
            disk = keep_fields(
                snapshot_fields(snapshot) if snapshot is not None else disk_fields(self._disk_volume(volume)),
                session=name,
                publish=True,
                disk_flush_interval=self._disk_flush_interval(),
            )
            disk.update(mounts_fields(mounts))
        ready = await remote_session.connect_remote(
            name,
            self._spec(),
            ready_timeout=seconds(ready_timeout, "ready_timeout"),
            env_name=self.name,
            disk=disk,
            create=create,
            on_phase=on_phase,
        )
        try:
            sb = await Sandbox._open(
                ready,
                hint=self.network._hint(self.name),
                env=self,
            )
        except BaseException as e:
            # Only this call's own sandbox: one that existed is someone's to keep.
            if ready.connected == "created":
                why = "it did not answer once ready"
                try:
                    await asyncio.shield(ready.stop("sandbox session did not answer"))
                    step = "deleted"
                except Exception as stop_error:
                    step, why = "delete_failed", f"{why}; deleting it failed: {stop_error}"
                except BaseException:
                    why = f"{why}; the connect was cancelled while deleting it"
                    remote_session.tell(on_phase, _session.ConnectPhase("delete_failed", name, message=why))
                    raise
                remote_session.tell(on_phase, _session.ConnectPhase(step, name, message=f"{why}: {e}"))
            raise
        _warn_other_base(sb, remote_session.base_of(disk))
        try:
            yield sb
        finally:
            await self._leave(sb, on_exit, keep_s)

    async def _leave(self, sb: Sandbox, on_exit: OnExit, keep_s: float) -> None:
        """What leaving an ``env.connect`` block does: ``on_exit``, unless the
        block already closed, suspended or cancelled the sandbox itself."""
        if sb._closed:
            # The block closed, suspended, cancelled or detached it itself,
            # which said so.
            return
        if on_exit == "close":
            # Until its run has ended, its disk kept: a connect after the
            # block then starts its next run, rather than finding this one
            # still ending.
            await sb.close(wait=True)
            sb.left = "closed"
        elif on_exit == "suspend":
            try:
                await sb.suspend(keep=keep_s)
                sb.left = "suspended"
            except Exception as e:
                # Not lost for a failed suspend: it runs on, for the next connect.
                logger.warning("sandbox %s could not be suspended (%s); leaving it running", sb.name, e)
                await sb.detach()
                sb.left = "suspend_failed"
        else:
            await sb.detach()
            sb.left = "detached"

    def _suspended_session(
        self, ready: _session.Ready, generation: int, mounts: Optional[Dict[str, MountMode]] = None
    ) -> None:
        """Keeps a session :meth:`Sandbox.suspend` paused, at its snapshot of
        ``generation``, with its ``mounts`` (each one's mode, by path), to
        resume in place."""
        self._suspended[ready.name] = (ready, generation)
        self._suspended_mounts[ready.name] = dict(mounts or {})

    async def _committed(self, taken: SnapshotFuture) -> SandboxSnapshot:
        """The snapshot ``taken`` is of, once committed. If it is of a session
        suspended here whose commit failed, that session runs on with nobody
        holding it (its node resumed it), so it is cancelled."""
        try:
            return await taken.wait()
        except BaseException:
            held = self._suspended.get(taken.session)
            if held is not None and held[1] == taken.generation and taken.done():
                self._forget_suspended(taken.session)
                with contextlib.suppress(Exception):
                    await asyncio.shield(held[0].stop("sandbox session's suspend could not be committed"))
            raise

    def _forget_suspended(self, name: str) -> bool:
        """Forgets suspended session ``name``; whether it was still suspended here."""
        self._suspended_mounts.pop(name, None)
        return self._suspended.pop(name, None) is not None

    async def _resume_before_commit(
        self, taken: SnapshotFuture, mounts: Optional[Mapping[str, Tuple[Any, MountMode]]] = None
    ) -> Optional[Sandbox]:
        """The session ``taken`` is of, if suspended here at it, resumed where
        it is while its commit is still under way: what the snapshot holds is
        fixed once the commit is pinned, so a node with early resume runs its
        VM on then, and finishes the commit behind it. None if it isn't
        suspended here at ``taken``, or its commit ended before the node let
        it be resumed (a node without early resume lets it only then): the
        caller then waits for the commit and resumes it as before.

        ``await taken.wait()`` still returns the snapshot once committed, or
        raises if its commit failed: the resumed session runs on either way."""
        delay, most = _EARLY_RESUME_RETRY_S
        # One connection to its node for every ask, not one each.
        client: Optional[SandboxClient] = None
        try:
            while True:
                held = self._suspended.get(taken.session)
                if held is None or held[1] != taken.generation or taken.done():
                    return None
                if client is None:
                    ready = held[0]
                    client = SandboxClient(ready.endpoint, ended=ready.ended, **_auth(ready))
                try:
                    return await self._resume_in_place(
                        taken.session, taken.generation, mounts, committing=taken, client=client
                    )
                except _NotLetIn:
                    pass
                # Waiting, nothing in doubt: a cancel here leaves it suspended.
                # Woken at the commit's end rather than past it; its error is the
                # caller's to raise, from the commit, not here.
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(taken.wait(), delay)
                delay = min(delay * 2, most)
        finally:
            if client is not None:
                await client.close()

    async def _resume_in_place(
        self,
        session: str,
        generation: int,
        mounts: Optional[Mapping[str, Tuple[Any, MountMode]]] = None,
        committing: Optional[SnapshotFuture] = None,
        client: Optional[SandboxClient] = None,
    ) -> Optional[Sandbox]:
        """Resume a suspended session in place, or return None if unavailable.

        ``mounts`` may only name paths the session already mounts, in the same
        mode; anything else raises :class:`SandboxUsageError`.
        """
        held = self._suspended.get(session)
        if held is None or held[1] != generation:
            return None
        _check_resumed_mounts(session, mounts, self._suspended_mounts.get(session, {}))
        ready, _ = held
        ended = await ready.ended(0.0)
        if ended is not None:
            self._forget_suspended(ready.name)
            logger.info("sandbox session %s has ended (%s); restoring its snapshot", ready.name, ended)
            return None
        own = client is None
        if client is None:
            client = SandboxClient(ready.endpoint, ended=ready.ended, **_auth(ready))
        try:
            await client.resume_session()
        except ConnectError as e:
            if committing is not None and _being_suspended(e):
                raise _NotLetIn from e
            self._forget_suspended(ready.name)
            if cancelled(e):
                with contextlib.suppress(Exception):
                    await asyncio.shield(ready.stop("sandbox session resume was interrupted"))
                raise asyncio.CancelledError from e
            # Not suspended any more, or gone from its node (a bare 404 reads
            # as unimplemented): a new session restores it. Anything else
            # leaves it in doubt (paused, or running with its disk frozen), so
            # it is cancelled rather than stranded.
            gone = e.code in (Code.FAILED_PRECONDITION, Code.NOT_FOUND, Code.UNIMPLEMENTED)
            if await ready.ended(0.0) is None:
                await ready.stop(f"sandbox session could not be resumed: {e.message}")
            if gone:
                logger.info("sandbox session %s can't be resumed (%s); restoring its snapshot", ready.name, e.message)
                return None
            raise SandboxSessionError(
                f"sandbox session {ready.name} could not be resumed, and was cancelled: {e.message}. "
                f"Its snapshot outlives it: env.session(name, snapshot=...) restores it on a new session."
            ) from e
        except BaseException:
            # Cancelled mid-resume (or failed outside the call): in doubt as
            # above, so it is cancelled rather than left paused or running.
            self._forget_suspended(ready.name)
            with contextlib.suppress(Exception):
                await asyncio.shield(ready.stop("sandbox session resume was interrupted"))
            raise
        finally:
            if own:
                await client.close()
        self._forget_suspended(ready.name)
        try:
            return await Sandbox._open(ready, hint=self.network._hint(self.name), env=self)
        except BaseException:
            await ready.stop("resumed sandbox session did not answer")
            raise


def _warn_other_base(sb: Sandbox, wanted: Any) -> None:
    """Logs that a sandbox found by ``env.connect`` is on another base than
    the one this connect would have created it on: it keeps the disk it was
    created with (``sb.base_disk``), so code that needs the new base
    should connect to another name, or delete this sandbox first."""
    have = sb.base_disk
    if sb.connected == "created" or wanted is None or have is None or have.uri == wanted.uri:
        return
    logger.warning(
        "sandbox %s is on base %s, not %s, the base this environment would create it on: it keeps the disk it "
        "was created with. Compare sb.base_disk to decide; to move to the new base, delete the sandbox or "
        "connect to another name",
        sb.name,
        have.describe(),
        wanted.describe(),
    )


def _check_base_disk(volume: Any) -> None:
    """Raises :class:`SandboxUsageError` unless ``volume`` is None or a
    committed :class:`SandboxVolume` a session can start on (a
    :class:`SandboxSnapshot` gives its disk alone)."""
    if volume is None:
        return
    if not isinstance(volume, SandboxVolume):
        raise SandboxUsageError(
            f"base_disk= is a committed SandboxVolume (from sb.commit() or SandboxVolume.from_artifact(...)), "
            f"not a {type(volume).__name__}"
        )
    disk_fields(volume)


#: How long a resume before a suspend's commit ends first waits to be asked
#: again, and at most: a node lets it in once the commit is pinned, within a
#: second or two of the pause.
_EARLY_RESUME_RETRY_S = (0.05, 0.5)


def _check_cache_mounts(mounts: Mapping[str, Any], mount_cache: bool) -> None:
    """Validate ``mounts`` against ``mount_cache=True`` limits (no path at,
    over, or under ``/cache``, and at most 4 mounts)."""
    if not mount_cache:
        return
    for path in mounts:
        if path == CACHE_PATH or path.startswith(CACHE_PATH + "/") or CACHE_PATH.startswith(path + "/"):
            raise SandboxUsageError(
                f"mounts= names {path!r}, and mount_cache=True mounts the cache disk at {CACHE_PATH}: "
                f"mount the volume elsewhere"
            )
    if len(mounts) > MAX_MOUNTS - 2:
        raise SandboxUsageError(
            f"a session with mount_cache=True mounts at most {MAX_MOUNTS - 2} volumes (the cache disk takes "
            f"two of the node's {MAX_MOUNTS} slots), and mounts= names {len(mounts)}"
        )


def _check_resumed_mounts(
    session: str, mounts: Optional[Mapping[str, Tuple[Any, MountMode]]], has: Mapping[str, MountMode]
) -> None:
    """Raise :class:`SandboxUsageError` unless every entry in ``mounts`` matches
    an existing mount on ``session`` in the same mode."""
    for path, (_, mode) in sorted((mounts or {}).items()):
        if path not in has:
            raise SandboxUsageError(
                f"sandbox session {session} was suspended without a volume at {path!r}: a session continued "
                f"from a snapshot mounts what it was taken with ({sorted(has) or 'none'}), and mounts= may "
                f"only name those again"
            )
        if has[path] != mode:
            raise SandboxUsageError(
                f"sandbox session {session} mounts {path!r} {has[path]!r}, and mounts= names it {mode!r}: a "
                f"session continued from a snapshot keeps each mount's mode"
            )


def _being_suspended(e: ConnectError) -> bool:
    """Whether a resume was refused while the suspend is still finalizing."""
    return e.code == Code.UNAVAILABLE and "being suspended" in (e.message or "")


class _NotLetIn(Exception):
    """Raised internally when a resume must retry while a suspend finalizes."""


@dataclass
class _DeployedSandboxEnvironment:
    """What deploying a SandboxEnvironment gives: nothing is built or
    registered, as its sandboxes are created when a session starts."""

    env: SandboxEnvironment

    def get_name(self) -> str:
        return self.env.name

    def env_repr(self) -> List[Tuple[str, ...]]:
        return [("environment", self.env.name), ("type", "sandbox")]

    def table_repr(self) -> List[List[Tuple[str, ...]]]:
        return []

    def summary_repr(self) -> str:
        return f"Sandbox environment {self.env.name} (sandboxes start at runtime)"


async def _deploy_sandbox_env(context: DeploymentContext) -> _DeployedSandboxEnvironment:
    env = context.environment
    if not isinstance(env, SandboxEnvironment):
        raise TypeError(f"expected SandboxEnvironment, got {type(env)}")
    return _DeployedSandboxEnvironment(env)


register_deployer(SandboxEnvironment, _deploy_sandbox_env)


__all__ = ["Network", "SandboxEnvironment"]
