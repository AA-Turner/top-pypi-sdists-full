"""``SandboxEnvironment``: declare a sandbox once, start sessions from tasks.

A session runs the platform's Python base, sized by the environment's cpu and
memory, with its env vars, secrets and network::

    code_runner = sandbox.SandboxEnvironment(
        name="code-runner",
        resources=flyte.Resources(cpu=2, memory="2Gi"),
        network=sandbox.Network.pypi(),
    )

    @agent_env.task
    async def agent() -> str:
        async with code_runner.session("check-pandas") as sb:
            await sb.run("pip install pandas")  # raises if it fails
            r = await sb.run(["python", "-c", "import pandas; print(pandas.__version__)"])
            return r.stdout

What is not supported yet, and raises if set, is listed in
:mod:`flyteplugins.union.sandbox` under "Not supported yet".
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, AsyncIterator, Callable, Dict, List, Literal, Mapping, Optional, Tuple, Union

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte import Environment
from flyte._deployer import DeploymentContext, register_deployer

from flyteplugins.union.errors import SandboxSessionError, SandboxUsageError
from flyteplugins.union.io._sandbox_volume import SandboxSnapshot
from flyteplugins.union.sandbox import _session
from flyteplugins.union.sandbox._client import SandboxClient, cancelled
from flyteplugins.union.sandbox._sandbox import Sandbox, SnapshotFuture, _auth, keep_seconds, seconds
from flyteplugins.union.sandbox._session import NetworkMode, RuntimeClass, SessionSpec
from flyteplugins.union.sandbox._volumes import (
    MOUNTS_BACKEND,
    MountMode,
    ScratchVolume,
    SessionMounts,
    SessionVolume,
    disk_fields,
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


def _unsupported(what: str, why: str) -> ValueError:
    return ValueError(f"sandbox sessions do not support {what} yet: {why}; {_SEE}")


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
    """Outbound network for a sandbox. Default: none (loopback only).

    Enforced outside the sandbox, on every TCP and UDP flow: the microVM has no
    network device, and its traffic leaves only through the node's agent.
    Private ranges (the cluster's pods, services and nodes) are refused unless
    ``allow_cidrs`` names them; link-local addresses (the cloud metadata
    server) and loopback are always refused. TLS is end to end.
    """

    #: Allow all outbound traffic (except the ranges above).
    open: bool = False
    #: Allow outbound traffic only to these domains (``*.example.com`` matches
    #: subdomains), through the sandbox's own DNS: other names do not resolve,
    #: and a TLS connection's server name must be one of them.
    allow_domains: Tuple[str, ...] = ()
    #: Allow outbound traffic only to these CIDR ranges (with ``allow_domains``).
    allow_cidrs: Tuple[str, ...] = ()

    @classmethod
    def blocked(cls) -> Network:
        """No outbound network: the default."""
        return cls()

    @classmethod
    def internet(cls) -> Network:
        """All outbound traffic, except the ranges above."""
        return cls(open=True)

    @classmethod
    def pypi(cls) -> Network:
        """Only PyPI, for ``pip install``."""
        return cls.allow("pypi.org", "*.pypi.org", "files.pythonhosted.org")

    @classmethod
    def allow(cls, *domains: str, cidrs: Tuple[str, ...] = ()) -> Network:
        """Outbound only to ``domains`` and ``cidrs``."""
        # One CIDR given bare is one CIDR, not its characters.
        return cls(allow_domains=tuple(domains), allow_cidrs=(cidrs,) if isinstance(cidrs, str) else tuple(cidrs))

    def _mode(self) -> NetworkMode:
        if self.open and (self.allow_domains or self.allow_cidrs):
            raise ValueError("a sandbox network is either open or an allowlist, not both")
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


@dataclass(init=True, repr=True)
class SandboxEnvironment(Environment):
    """A sandbox definition: secrets, env vars, resources, network and lifetime.

    Sessions start from a task with :meth:`session` and run the platform's
    Python base. ``resources`` sizes the VM by cpu and memory (default 1 vCPU,
    1 GiB). Custom images, other resources and pod settings are not supported
    yet and raise; see "Not supported yet" in :mod:`flyteplugins.union.sandbox`.
    """

    image: Any = None
    #: Outbound network; default none.
    network: Network = field(default_factory=Network)
    #: The longest one session lives (seconds, or a ``timedelta``) if its block
    #: doesn't exit first.
    max_duration: Union[int, timedelta] = 3600
    #: Queue the sessions go to; empty inherits the run's.
    queue: str = ""
    #: Labels for its sessions' runs: a session started outside a task (from
    #: an app, a script, a laptop) is a run of its own, and one label on all
    #: of a job's sessions groups them (``labels={"job": "rollouts-0612"}``).
    #: In a task a session is an action of the task's run, which has the
    #: run's own labels: these are not used.
    labels: Optional[Dict[str, str]] = None
    #: Publish each session's disk as an artifact when the session ends
    #: (closed, or its ``max_duration`` run out): True names the artifact as
    #: the session, a string names it that. Its version is the disk's own
    #: hash. ``SandboxVolume.from_artifact(name)`` then gives the disk to
    #: start another session on. A session that is cancelled or fails
    #: publishes nothing. Off by default: the disk ends with its session
    #: unless ``sb.commit()`` or ``sb.close(commit=True)`` kept it.
    publish_on_exit: Union[bool, str] = False
    #: Advanced. How often (seconds, or a ``timedelta``) a running session's
    #: disk is written out to storage, without committing it: no
    #: SandboxVolume comes of it, and nothing can be started from it. It
    #: leaves the commit at the session's end (``publish_on_exit``) less to
    #: write. None never does.
    snapshot_interval: Optional[Union[int, timedelta]] = None
    #: What its sessions run in: ``"microvm"`` (a Firecracker microVM, with a
    #: kernel of its own: it can run Docker, load kernel modules and mount
    #: filesystems; on nodes with nested virtualization) or ``"gvisor"`` (a
    #: gVisor sandbox, on any node). A disk or a snapshot is its runtime
    #: class's: one committed by a session of one class starts no session of
    #: the other, so a sandbox resumed from its disk runs in the class that
    #: made it, whatever this says.
    runtime_class: RuntimeClass = "microvm"

    def __post_init__(self):
        if self.image == "auto":
            self.image = None
        if self.image is not None:
            raise _unsupported("custom images (image=)", "a session runs the platform's Python base")
        for name, unset in (
            ("pod_template", self.pod_template is None),
            ("service_account", self.service_account is None),
            ("interruptible", not self.interruptible),
            ("include", not self.include),
        ):
            if not unset:
                raise _unsupported(f"{name}=", "a session is a microVM, not a pod")
        _check_resources(self.resources)
        seconds(self.max_duration, "max_duration")
        if self.snapshot_interval is not None:
            seconds(self.snapshot_interval, "snapshot_interval")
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
        # Sessions suspended through this environment object, by name: (their
        # session, the generation of their snapshot).
        self._suspended: Dict[str, Tuple[_session.Ready, int]] = {}
        # Each suspended session's mounts' modes, by path: what a resume in
        # place may name in volumes= (the same paths, in the same mode).
        self._suspended_mounts: Dict[str, Dict[str, MountMode]] = {}
        super().__post_init__()
        self._validate_name()
        self.network._mode()

    def _snapshot_interval(self) -> Optional[float]:
        if self.snapshot_interval is None:
            return None
        return seconds(self.snapshot_interval, "snapshot_interval")

    def _spec(self) -> SessionSpec:
        return SessionSpec(
            max_duration=seconds(self.max_duration, "max_duration"),
            network=self.network._mode(),
            network_allow=self.network._allow(),
            secrets=self.secrets,
            env_vars=tuple(sorted((self.env_vars or {}).items())),
            resources=self.resources,
            queue=self.queue,
            labels=tuple(sorted((self.labels or {}).items())),
            runtime_class=self.runtime_class,
        )

    @contextlib.asynccontextmanager
    async def session(
        self,
        name: str,
        *,
        volume: SessionVolume = None,
        volumes: SessionMounts = None,
        snapshot: Optional[Union[SandboxSnapshot, SnapshotFuture]] = None,
        ready_timeout: Union[int, timedelta] = 120,
    ) -> AsyncIterator[Sandbox]:
        """Starts a session and yields its :class:`Sandbox`.

        Inside a task the session is a child action of the task. Outside one,
        in an app or a script, it is a sandbox of its own, started through the
        platform (flyte must be initialised with a project and a domain, as
        ``flyte.init_in_cluster`` does in an app): its :attr:`Sandbox.name` is
        then unique in the project and domain, and :meth:`connect` (``create=False``) reaches it
        from another process by that name.

        ``name`` says what the session is for (``"build"``, ``"snapshot-1"``,
        ``"resume-1"``): it names the session's action, so a run's sessions
        read in order as what happened. Resuming a suspended session in place
        keeps the name it had.

        The session is a child action of the task, run by a sandbox worker with
        no pod. It is yielded once it answers, and ends when the block
        exits: closed gracefully (:meth:`Sandbox.close`, awaited), so it
        succeeds. Fails
        with :class:`SandboxSessionError` if it isn't ready within
        ``ready_timeout`` (seconds, or a ``timedelta``).

        Its disk is ``volume``: by default a new, empty one, which
        :meth:`Sandbox.commit` and :meth:`Sandbox.fork` copy. A
        :class:`SandboxVolume` (from a commit, in this task or another) starts
        it on a copy of that disk, leaving the volume as it is.
        ``ScratchVolume()`` keeps the disk on the node: it can't be committed.

        ``snapshot`` (a :class:`SandboxSnapshot`, instead of ``volume``)
        continues a session from it, its memory and processes as they were.
        If it is a session :meth:`Sandbox.suspend` paused through this same
        ``SandboxEnvironment`` object, still within its ``keep``, that session
        is resumed where it is. Otherwise a
        new session's VM is restored from the snapshot, as many times as it
        is asked: each runs on apart, on a copy of its disk. A restored
        session needs the snapshot's cpu and memory, and a node like the one
        it was taken on; its processes see the time between as a stall, and
        their network connections are gone. ``volume=snapshot`` instead
        starts a session on its disk alone.

        ``volumes`` (with an 's') mounts block volumes in the session, by
        path: ``volumes={"/data": ro_volume, "/ckpt": Mount(ckpt, mode="rw")}``.
        Each is a private copy of the version named, which is unchanged: a
        read-only one (the default) is mounted read-only; what the session
        writes to a read-write one stays in its copy until
        ``sb.volumes["/ckpt"].commit()`` returns it as a new
        :class:`ROBlockVolume`. A session that closes, is cancelled or fails
        drops what it wrote to its volumes since their last commit. They are
        named when the session starts, and never added after. At most six,
        each a committed block volume. A volume committed from a sandbox holds
        a filesystem its code wrote, which the kernel of whatever mounts it
        next reads: for code you don't trust, mount volumes read-only, or none.

        A disk passed as ``volume`` starts with exactly the ``volumes`` named
        here, whatever volumes the session it was committed from mounted. A
        session continued from a ``snapshot`` mounts the volumes it was taken
        with, as they were at that instant (the snapshot carries them);
        ``volumes`` may name the same paths, each in the same mode, and
        nothing else. ``sb.volumes`` lists what the session mounts either way.
        """
        async with self._start_session(
            name, volume=volume, volumes=volumes, snapshot=snapshot, ready_timeout=ready_timeout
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
        ready_timeout: Union[int, timedelta] = 120,
        mounts_owner: Optional[str] = None,
    ) -> AsyncIterator[Sandbox]:
        """:meth:`session`, and for a fork (:meth:`Sandbox.fork`) the token
        its parent's volumes are recorded under in its disk
        (``mounts_owner``), which the child names to mount them."""
        _check_name(name)
        mounts = mounts_of(volumes)
        if snapshot is not None:
            if volume is not None:
                raise SandboxUsageError("a session takes volume= or snapshot=, not both")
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
            disk = disk_fields(volume)
        disk = keep_fields(
            disk,
            session=name,
            publish=self.publish_on_exit,
            snapshot_interval=self._snapshot_interval(),
        )
        if (mounts or mounts_owner) and disk.get("disk") == "scratch":
            raise SandboxUsageError(
                "a session that mounts volumes is on a SandboxVolume (the default), not a ScratchVolume: its "
                "volumes are checkpointed with its disk"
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
        volume: SessionVolume = None,
        volumes: SessionMounts = None,
        snapshot: Optional[SandboxSnapshot] = None,
        ready_timeout: Union[int, timedelta] = 120,
        on_exit: OnExit = "detach",
        keep: Union[int, timedelta] = timedelta(minutes=10),
        on_phase: Optional[Callable[[_session.ConnectPhase], None]] = None,
    ) -> AsyncIterator[Sandbox]:
        """Yields the :class:`Sandbox` named ``name``, creating it if there is
        none: the same sandbox every time, from this process or any other, for
        as long as it lasts. An agent that disconnects (it restarted, its
        laptop slept, it chose to stop for now) connects again by the same
        name and carries on where it was, its files, and its processes if the
        sandbox was suspended or kept running.

        ``name`` is used exactly as given (1 to 30 letters, digits, '.', '_'
        and '-'), in the project and domain flyte was initialised with. The
        sandbox is found in whichever state it is in:

        - none of that name: it is created from this environment (and
          ``volume``, a :class:`SandboxVolume` to start its disk from);
          ``sb.connected == "created"``;
        - starting: it is waited for;
        - running: it is connected to as it is (``"attached"``);
        - suspended (``on_exit="suspend"``, or :meth:`Sandbox.suspend`): it
          is resumed where it was paused, its processes as they were
          (``"resumed"``);
        - suspended for longer than its ``keep``, or past its
          ``max_duration``: its run has ended. A platform with sandbox resume
          starts it again as its next run (``sb.generation`` one more) from
          the disk its last run published, and its memory too where that run
          ended suspended (``"restored"``); one without raises
          :class:`SandboxSessionError` saying so.

        A sandbox that exists already is used as it is: this environment's
        resources, network and the rest are only for creating one, and an
        existing sandbox with others keeps its own.

        A sandbox connected to is always kept resumable: its disk is
        published when its run ends, as the artifact named ``name``
        (whatever the environment's ``publish_on_exit`` says), which
        is what a later run starts from. So its disk can't be a
        :class:`ScratchVolume`.

        ``create=False`` only finds it: a sandbox started elsewhere (by
        another replica of an app, by this app before it restarted, or by
        :meth:`session` outside a task, by its :attr:`Sandbox.name`). It never
        creates one and never starts one whose run has ended again: it fails
        with :class:`SandboxSessionError` if there is none of that name, or
        it has ended. ``volume`` is then not taken.

        ``volumes`` mounts block volumes in a sandbox this call creates, as
        :meth:`session`'s does; a sandbox that exists keeps the ones it was
        created with. Each of its runs mounts them again: a read-write one as
        the sandbox's last run left it (checkpointed when that run ended, as
        its disk is, not committed as a version of the volume), so the
        sandbox carries on with what it wrote. ``sb.volumes`` lists them on
        every connect, as the sandbox's node says.

        ``snapshot`` (a committed :class:`SandboxSnapshot`, from
        :meth:`Sandbox.snapshot` or :meth:`Sandbox.suspend`, instead of
        ``volume``) has a sandbox this call creates restored from it: its
        memory and processes run on from that instant, on a copy of its disk,
        with the volumes the snapshot took. It is how a running sandbox is
        forked into a named, resumable one. A restore needs the snapshot's cpu
        and memory (``snapshot.vcpus``, ``snapshot.mem_mib``) on this
        environment, and a node like the one it was taken on. A sandbox of
        that name that exists already is connected to as it is (check
        ``sb.connected == "created"``); ``snapshot`` goes with neither
        ``volumes`` nor ``create=False``.

        Leaving the block does ``on_exit`` to it: ``"detach"`` (the default)
        leaves it running, for the next connect; ``"suspend"`` pauses it for
        ``keep`` (seconds or a ``timedelta``, at most an hour; 0 ends it once
        its snapshot is committed), for a connect within that to resume in
        milliseconds; ``"close"`` ends it, its disk
        published, and leaving the block waits for that. A sandbox the block closed, suspended or cancelled itself
        is left as it is. A suspend that fails leaves it running rather than
        losing it. ``max_duration`` bounds each run however often it is
        connected to.

        Waits up to ``ready_timeout`` (seconds, or a ``timedelta``) for all of
        it; fails with :class:`SandboxSessionError` past it. Only a sandbox
        this call created is ever deleted on a failure: one that existed is
        never stopped here.

        ``on_phase``, if given, is called with a :class:`ConnectPhase` each
        time what the connect is doing changes (finding the sandbox, waiting
        for a node to start it, starting it again, connecting), and when it
        deletes a sandbox it created and gave up on: for a caller that shows
        progress, since the wait for a node can be long. It is called on the
        connect's own loop, and should return at once.
        """
        _check_name(name)
        if on_exit not in _ON_EXIT:
            raise SandboxUsageError(f"on_exit= is one of {', '.join(map(repr, _ON_EXIT))}, not {on_exit!r}")
        keep_s = keep_seconds(keep)
        remote_session = _session._remote()
        remote_session.check_connect_name(name)
        if isinstance(volume, ScratchVolume):
            raise SandboxUsageError(
                f"sandbox {name} can't be connected to on a ScratchVolume: a connected sandbox publishes its disk "
                f"when its run ends, for its next run to start from, and a ScratchVolume stays on its node. Use "
                f"the default (a new SandboxVolume) or a SandboxVolume"
            )
        if not create and volume is not None:
            raise SandboxUsageError(
                f"sandbox {name}: volume= is what a new sandbox's disk starts from, and create=False creates none"
            )
        if not create and volumes is not None:
            raise SandboxUsageError(
                f"sandbox {name}: volumes= is what a new sandbox mounts, and create=False creates none"
            )
        if snapshot is not None:
            if not create:
                raise SandboxUsageError(
                    f"sandbox {name}: snapshot= is what a new sandbox is restored from, and create=False creates none"
                )
            if volume is not None:
                raise SandboxUsageError(f"sandbox {name}: takes volume= or snapshot=, not both")
            if volumes is not None:
                raise SandboxUsageError(
                    f"sandbox {name}: a sandbox restored from a snapshot mounts the volumes the snapshot took, "
                    f"and takes no volumes="
                )
            if not isinstance(snapshot, SandboxSnapshot):
                raise SandboxUsageError(
                    f"snapshot= takes a committed SandboxSnapshot (from sb.snapshot() or sb.suspend()), "
                    f"not a {type(snapshot).__name__}"
                )
        mounts = mounts_of(volumes)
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
                snapshot_fields(snapshot) if snapshot is not None else disk_fields(volume),
                session=name,
                publish=True,
                snapshot_interval=self._snapshot_interval(),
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
        try:
            yield sb
        finally:
            await self._leave(sb, on_exit, keep_s)

    async def _leave(self, sb: Sandbox, on_exit: OnExit, keep_s: float) -> None:
        """What leaving an ``env.connect`` block does: ``on_exit``, unless the
        block already closed, suspended or cancelled the sandbox itself."""
        if sb._closed:
            sb.left = sb.left or "closed"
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
        """Session ``session``, suspended at its snapshot of ``generation``,
        resumed where it is; None if it isn't suspended at it through this
        environment object, or its keep has run out (a new session restores
        it then).

        With ``committing`` (that snapshot, its commit under way), a node that
        says it is being suspended raises :class:`_NotLetIn`, with nothing
        done, for :meth:`_resume_before_commit` to ask again.

        ``mounts`` (``volumes=``, checked) may name only paths the session
        mounts, each in its mode, as a restore elsewhere requires: anything
        else raises :class:`SandboxUsageError`, with nothing done.

        ``client`` is a connection to its node to ask through, the caller's
        to close; else one is made, and closed here.

        It stays recorded as suspended until its resume succeeds. A resume the
        node refuses for good (it is no longer suspended, or gone) or that
        fails leaves no session running: one still running is cancelled."""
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


#: How long a resume before a suspend's commit ends first waits to be asked
#: again, and at most: a node lets it in once the commit is pinned, within a
#: second or two of the pause.
_EARLY_RESUME_RETRY_S = (0.05, 0.5)


def _check_resumed_mounts(
    session: str, mounts: Optional[Mapping[str, Tuple[Any, MountMode]]], has: Mapping[str, MountMode]
) -> None:
    """Raises :class:`SandboxUsageError` unless every mount in ``mounts`` is
    one the suspended ``session`` has (``has``), in the same mode: a session
    continued from a snapshot mounts what it was taken with, and ``volumes=``
    may only name them again."""
    for path, (_, mode) in sorted((mounts or {}).items()):
        if path not in has:
            raise SandboxUsageError(
                f"sandbox session {session} was suspended without a volume at {path!r}: a session continued "
                f"from a snapshot mounts what it was taken with ({sorted(has) or 'none'}), and volumes= may "
                f"only name those again"
            )
        if has[path] != mode:
            raise SandboxUsageError(
                f"sandbox session {session} mounts {path!r} {has[path]!r}, and volumes= names it {mode!r}: a "
                f"session continued from a snapshot keeps each mount's mode"
            )


def _being_suspended(e: ConnectError) -> bool:
    """Whether a resume was refused because the session's suspend has not
    let it in yet (its commit not pinned, or on a node without early resume
    not ended): asked again, it may be. Not every UNAVAILABLE is: one that
    says the session runs again, its disk not thawed, is not."""
    return e.code == Code.UNAVAILABLE and "being suspended" in (e.message or "")


class _NotLetIn(Exception):
    """A resume the node refused as being suspended, with nothing done: its
    suspend's commit not pinned yet (or, on a node without early resume, not
    ended)."""


@dataclass
class _DeployedSandboxEnvironment:
    """A SandboxEnvironment has nothing to register or build: its sessions are
    created at runtime. Listing it in a task environment's ``depends_on`` is
    allowed, not needed."""

    env: SandboxEnvironment

    def get_name(self) -> str:
        return self.env.name

    def env_repr(self) -> List[Tuple[str, ...]]:
        return [("environment", self.env.name), ("type", "sandbox")]

    def table_repr(self) -> List[List[Tuple[str, ...]]]:
        return []

    def summary_repr(self) -> str:
        return f"Sandbox environment {self.env.name} (sessions start at runtime)"


async def _deploy_sandbox_env(context: DeploymentContext) -> _DeployedSandboxEnvironment:
    env = context.environment
    if not isinstance(env, SandboxEnvironment):
        raise TypeError(f"expected SandboxEnvironment, got {type(env)}")
    return _DeployedSandboxEnvironment(env)


register_deployer(SandboxEnvironment, _deploy_sandbox_env)


__all__ = ["Network", "SandboxEnvironment"]
