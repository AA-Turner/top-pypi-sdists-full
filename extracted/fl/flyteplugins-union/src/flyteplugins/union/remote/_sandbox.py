"""Sandbox remote object: a sandbox session as the platform's SandboxService has it.

A sandbox is a session started outside a task (from an app, a script, a
laptop): the platform runs it as a run of its own, named after the sandbox.
This is the control plane's record of it: the run that is it now and that
run's phase, and, as it is watched, whether it is ready and the address its
worker reported. Running commands in it and
reading its files is ``flyteplugins.union.sandbox``, which starts and finds
its sessions through this object.

A sandbox is found again by its name: ``create`` of a name that exists
returns the existing one (``already_exists``), which is what lets a caller
that lost its connection get the same sandbox back. The platform is growing
sandboxes that outlive their run: each resume of one that ended starts it
again as its next run (a ``generation``), from what the last one kept.
``run`` and ``generation`` say which run a sandbox is on;
:meth:`Sandbox.resume` (``ResumeSandbox``) starts the next, and
:meth:`Sandbox.runs` (``ListSandboxRuns``) lists them. A control plane from
before these answers UNIMPLEMENTED, which is raised as
:class:`~flyteplugins.union.errors.SandboxNotSupported` (``runs`` falls back
to the current run), so a caller can tell "not yet" from a failure.

Whether a sandbox is ready, and where it is served, is what :meth:`Sandbox.watch`
says: its first answer is the sandbox as it is now, then each change. A
:meth:`Sandbox.get`, :meth:`Sandbox.listall` or :meth:`Sandbox.create` answer
is a plain read of the record, with no ``state`` and no ``address``: whether
it has ended is its run's phase (:attr:`Sandbox.is_ended`).

Every call here is ``syncify``-ed, so it runs on flyte's event loop whichever
loop awaits it (``Sandbox.get.aio(...)``), as every call made with flyte's
sign-in must: the sign-in's credential refresh is guarded by an
``asyncio.Lock``, which two loops cannot both wait for.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, AsyncIterator, List, Mapping, Optional

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte._initialize import ensure_client, get_client, get_init_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from flyteidl2.common import phase_pb2

from flyteplugins.union.errors import SandboxNotSupported, SandboxUsageError
from flyteplugins.union.internal.sandbox.v1 import sandbox_service_pb2 as pb
from flyteplugins.union.internal.sandbox.v1.sandbox_service_connect import SandboxServiceClient
from flyteplugins.union.remote._loop import call, stream

STATE_VALUES = ("pending", "ready", "ended")

#: The phases of a run that has ended.
TERMINAL_PHASES = frozenset(
    {
        phase_pb2.ACTION_PHASE_SUCCEEDED,
        phase_pb2.ACTION_PHASE_FAILED,
        phase_pb2.ACTION_PHASE_ABORTED,
        phase_pb2.ACTION_PHASE_TIMED_OUT,
    }
)


def has_ended(sandbox: pb.Sandbox) -> bool:
    """Whether ``sandbox``'s run has ended: as its state says it, where the
    answer carries one (a watch, a resume); else, for an answer that carries
    none (a get, a list, a create), as its run's phase says it."""
    if sandbox.state != pb.SANDBOX_STATE_UNSPECIFIED:
        return sandbox.state == pb.SANDBOX_STATE_ENDED
    return sandbox.phase in TERMINAL_PHASES


def state_of(sandbox: pb.Sandbox) -> str:
    """``pending``, ``ready`` or ``ended`` as a watch says it; ``ended`` for
    an answer without a state whose run has ended; else ``""`` (not known:
    only a watch says whether a sandbox is ready)."""
    if sandbox.state != pb.SANDBOX_STATE_UNSPECIFIED:
        return pb.SandboxState.Name(sandbox.state).removeprefix("SANDBOX_STATE_").lower()
    return "ended" if sandbox.phase in TERMINAL_PHASES else ""


def _client() -> SandboxServiceClient:
    """SandboxService, on the connection flyte was initialised with."""
    ensure_client()
    return SandboxServiceClient(**get_client().session_config.connect_kwargs())


def _unsupported(what: str) -> SandboxNotSupported:
    return SandboxNotSupported(
        f"the platform's SandboxService doesn't support {what} yet: this needs a control plane with sandbox resume"
    )


def _identifier(
    name: str, *, project: Optional[str] = None, domain: Optional[str] = None, org: Optional[str] = None
) -> pb.SandboxIdentifier:
    """A sandbox's identifier; what is not given is what flyte was initialised with."""
    if project is None or domain is None or org is None:
        cfg = get_init_config()
        project = cfg.project if project is None else project
        domain = cfg.domain if domain is None else domain
        org = (cfg.org or "") if org is None else org
    if not project or not domain:
        raise SandboxUsageError(
            "a sandbox session outside a task needs a project and a domain: initialise flyte with them "
            "(flyte.init(project=..., domain=...), or flyte.init_in_cluster in an app)"
        )
    return pb.SandboxIdentifier(org=org, project=project, domain=domain, name=name)


@dataclass(frozen=True)
class SandboxBaseDisk:
    """Base disk recorded when a sandbox was created.

    Holds the committed disk's ``uri`` (volume locator) and, if it was
    published as an artifact, its ``artifact`` name and ``artifact_version``.
    """

    #: Locator URI of the committed base disk.
    uri: str
    #: Artifact name if the base disk was loaded from an artifact, else empty.
    artifact: str = ""
    #: Artifact version if the base disk was loaded from an artifact, else empty.
    artifact_version: str = ""

    def describe(self) -> str:
        """Return ``"artifact:version"`` when published as an artifact, otherwise ``uri``."""
        if self.artifact and self.artifact_version:
            return f"{self.artifact}:{self.artifact_version}"
        return self.artifact or self.uri

    def to_pb(self) -> pb.SandboxBaseVolume:
        return pb.SandboxBaseVolume(uri=self.uri, artifact=self.artifact, artifact_version=self.artifact_version)


@dataclass
class Sandbox(ToJSONMixin):
    """Remote record for a standalone sandbox on Union.

    Use this class to inspect, watch, list, or delete sandboxes without
    connecting to them. To run commands and access files, use
    :mod:`flyteplugins.union.sandbox`.

    Example::

        from flyteplugins.union.remote import Sandbox

        sb = Sandbox.get("agent-7")
        print(sb.phase, sb.is_ended)

        sb = Sandbox.current("agent-7")
        print(sb.state, sb.is_ready)

        async for sb in Sandbox.watch.aio("agent-7"):
            if sb.is_ready:
                break

        Sandbox.delete("agent-7", reason="done")
    """

    pb2: pb.Sandbox
    #: ``True`` when :meth:`create` returned an existing sandbox without starting a new one.
    already_exists: bool = field(default=False, compare=False)
    #: ``True`` when :meth:`resume` started a new run for the sandbox.
    started: bool = field(default=False, compare=False)

    @property
    def name(self) -> str:
        """Sandbox name."""
        return self.pb2.id.name

    @property
    def project(self) -> str:
        """Project containing the sandbox."""
        return self.pb2.id.project

    @property
    def domain(self) -> str:
        """Domain containing the sandbox."""
        return self.pb2.id.domain

    @property
    def org(self) -> str:
        """Organization containing the sandbox."""
        return self.pb2.id.org

    @property
    def state(self) -> str:
        """Live state (``"pending"``, ``"ready"``, or ``"ended"``) from :meth:`watch` or :meth:`current`.

        Results from :meth:`get`, :meth:`listall`, or :meth:`create` return
        ``"ended"`` if the run has terminated, or ``""`` otherwise.
        """
        return state_of(self.pb2)

    @property
    def is_ready(self) -> bool:
        """``True`` if the sandbox is ready to accept connections (set by
        :meth:`watch` and :meth:`current` only)."""
        return self.pb2.state == pb.SANDBOX_STATE_READY

    @property
    def is_ended(self) -> bool:
        """``True`` if the sandbox's current run has ended (``succeeded``,
        ``failed``, ``aborted``, or ``timed_out``)."""
        return has_ended(self.pb2)

    @property
    def phase(self) -> str:
        """Current run phase (for example ``"queued"``, ``"running"``, ``"succeeded"``, or ``"aborted"``)."""
        return phase_pb2.ActionPhase.Name(self.pb2.phase).removeprefix("ACTION_PHASE_").lower()

    @property
    def address(self) -> Any:
        """Address of the running sandbox once ready (populated by :meth:`watch` and :meth:`current` only)."""
        return self.pb2.address

    @property
    def error(self) -> Optional[str]:
        """Error message if the sandbox run failed, else ``None``."""
        return self.pb2.error.message if self.pb2.HasField("error") else None

    @property
    def created_at(self) -> Optional[datetime]:
        """Timestamp when the sandbox was created, or ``None`` if unset."""
        return self.pb2.created_at.ToDatetime() if self.pb2.HasField("created_at") else None

    @property
    def run(self) -> str:
        """Name of the sandbox's current run."""
        return self.pb2.run or self.name

    @property
    def generation(self) -> int:
        """Run generation number: ``0`` for the first run, incrementing each time the sandbox is restored."""
        return int(self.pb2.generation)

    @property
    def resumable(self) -> bool:
        """``True`` if the sandbox can be started again on a new run after its current run ends."""
        return bool(self.pb2.resumable)

    @property
    def base_disk(self) -> Optional[SandboxBaseDisk]:
        """The :class:`SandboxBaseDisk` this sandbox was created from, or ``None`` if created on a fresh disk.

        Stays fixed across resumes; an existing sandbox is never switched to a
        different base disk.
        """
        if not self.pb2.HasField("base_volume") or not self.pb2.base_volume.uri:
            return None
        base = self.pb2.base_volume
        return SandboxBaseDisk(uri=base.uri, artifact=base.artifact, artifact_version=base.artifact_version)

    def __rich_repr__(self):
        yield "name", self.name
        yield "phase", self.phase
        yield "run", self.run
        yield "generation", self.generation
        yield "base", self.base_disk.describe() if self.base_disk else ""
        yield "created", self.created_at.isoformat(timespec="seconds") if self.created_at else ""

    @syncify
    @classmethod
    async def create(
        cls,
        name: str,
        task_spec: Any,
        *,
        queue: str = "",
        labels: Optional[Mapping[str, str]] = None,
        resumable: bool = False,
        base_disk: Optional[SandboxBaseDisk] = None,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> Sandbox:
        """Starts a sandbox named ``name`` (a run name: unique in its project
        and domain) that runs ``task_spec``, a session's task as the platform
        takes it. It is pending until its worker reports its address:
        :meth:`watch` it (the answer carries no state nor address).

        A sandbox of that name that exists already is returned as it is, with
        :attr:`already_exists` set: nothing is started, and ``task_spec`` is
        not used. ``resumable`` has the service keep the sandbox's disk when
        each of its runs ends, published as the artifact named after it, for
        :meth:`resume`: ``task_spec`` must then keep a disk that can be
        committed (not a scratch one) and name the artifact's type.
        ``base_disk`` is recorded with the sandbox as the disk it
        starts from (:attr:`base_disk`), for whoever finds it later to tell
        which base it is on; one that exists already keeps its own."""
        request = pb.CreateSandboxRequest(
            id=_identifier(name, project=project, domain=domain, org=org),
            task_spec=task_spec,
            queue=queue,
            labels=dict(labels or {}),
            resumable=resumable,
        )
        if base_disk is not None:
            request.base_volume.CopyFrom(base_disk.to_pb())
        response = await call(_client().create_sandbox(request))
        return cls(pb2=response.sandbox, already_exists=response.already_exists)

    @syncify
    @classmethod
    async def get(
        cls,
        name: str,
        *,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> Sandbox:
        """The sandbox named ``name``, as the platform records it now: its
        run, that run's phase (:attr:`is_ended`) and its error. Whether it is
        ready, and its address, are not part of it: :meth:`current` or
        :meth:`watch` say those."""
        request = pb.GetSandboxRequest(id=_identifier(name, project=project, domain=domain, org=org))
        response = await call(_client().get_sandbox(request))
        return cls(pb2=response.sandbox)

    @syncify
    @classmethod
    async def watch(
        cls,
        name: str,
        *,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> AsyncIterator[Sandbox]:
        """The sandbox named ``name`` each time it changes, from as it is now:
        its state (``pending``, ``ready``, ``ended``), its address while it is
        ready, and its run's phase. It may be watched before it is created: it
        is pending until it is. The watch ends once it has ended."""
        request = pb.WatchSandboxRequest(id=_identifier(name, project=project, domain=domain, org=org))
        async for response in stream(_client().watch_sandbox(request)):
            yield cls(pb2=response.sandbox)

    @syncify
    @classmethod
    async def current(
        cls,
        name: str,
        *,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> Sandbox:
        """The sandbox named ``name`` as it is now, with its state and, while
        it is ready, its address: a watch's first answer, the watch closed
        once it has given it. Pending for one not created (yet)."""
        request = pb.WatchSandboxRequest(id=_identifier(name, project=project, domain=domain, org=org))
        responses = _client().watch_sandbox(request)
        items = stream(responses)
        try:
            async for response in items:
                return cls(pb2=response.sandbox)
        finally:
            # The stream is closed here, not left to the garbage collector:
            # this is asked for again and again while a sandbox starts.
            await items.aclose()
            close = getattr(responses, "aclose", None)
            if close is not None:
                await close()
        raise ConnectError(Code.UNAVAILABLE, f"the watch of sandbox {name} ended without an answer")

    @syncify
    @classmethod
    async def delete(
        cls,
        name: str,
        *,
        reason: str = "",
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> None:
        """Ends the sandbox named ``name``: its run is aborted, with ``reason``."""
        request = pb.DeleteSandboxRequest(
            id=_identifier(name, project=project, domain=domain, org=org), reason=reason[:1024]
        )
        await call(_client().delete_sandbox(request))

    @syncify
    @classmethod
    async def listall(
        cls,
        *,
        limit: int = 100,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> AsyncIterator[Sandbox]:
        """The sandboxes of the project and domain, ``limit`` at most, a page
        of the service's at a time. As :meth:`get` has them: no state nor
        address."""
        sid = _identifier("", project=project, domain=domain, org=org)
        from flyteidl2.common import identifier_pb2, list_pb2  # noqa: PLC0415

        project_id = identifier_pb2.ProjectIdentifier(organization=sid.org, domain=sid.domain, name=sid.project)
        token, seen = "", 0
        while seen < limit:
            request = pb.ListSandboxesRequest(
                project_id=project_id, request=list_pb2.ListRequest(limit=min(limit - seen, 100), token=token)
            )
            response = await call(_client().list_sandboxes(request))
            for sandbox in response.sandboxes:
                yield cls(pb2=sandbox)
                seen += 1
                if seen >= limit:
                    return
            token = response.token
            if not token or not response.sandboxes:
                return

    @syncify
    @classmethod
    async def resume(
        cls,
        name: str,
        *,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> Sandbox:
        """Brings the sandbox named ``name`` back: one whose run has not ended
        is returned as it is (it may be suspended, which the session's own
        API resumes); one that ended, and was created ``resumable``, is
        started again as its next run (:attr:`generation`), from what its
        last run kept, with :attr:`started` set. :meth:`watch` it for its
        address.

        The service's errors are raised as they are: NOT_FOUND (never
        created), FAILED_PRECONDITION (deleted, not resumable, or its last
        run failed, was aborted or kept nothing) and UNAVAILABLE (its last
        run ended moments ago and its disk is not recorded yet: try again).
        A control plane without ``ResumeSandbox`` (UNIMPLEMENTED) raises
        :class:`~flyteplugins.union.errors.SandboxNotSupported`."""
        request = pb.ResumeSandboxRequest(id=_identifier(name, project=project, domain=domain, org=org))
        try:
            response = await call(_client().resume_sandbox(request))
        except ConnectError as e:
            if e.code == Code.UNIMPLEMENTED:
                raise _unsupported("restoring a sandbox whose run has ended (ResumeSandbox)") from e
            raise
        return cls(pb2=response.sandbox, started=response.started)

    @syncify
    @classmethod
    async def runs(
        cls,
        name: str,
        *,
        project: Optional[str] = None,
        domain: Optional[str] = None,
        org: Optional[str] = None,
    ) -> List[SandboxRun]:
        """Every run the sandbox named ``name`` has had, one per generation,
        oldest first (``ListSandboxRuns``). From a control plane without it
        (UNIMPLEMENTED), its current run alone, as :meth:`get` has it."""
        from flyteidl2.common import list_pb2  # noqa: PLC0415

        sid = _identifier(name, project=project, domain=domain, org=org)
        client = _client()
        runs: List[SandboxRun] = []
        token = ""
        try:
            while True:
                request = pb.ListSandboxRunsRequest(id=sid, request=list_pb2.ListRequest(limit=100, token=token))
                response = await call(client.list_sandbox_runs(request))
                runs.extend(SandboxRun._from_proto(r) for r in response.runs)
                token = response.token
                if not token or not response.runs:
                    return runs
        except ConnectError as e:
            if e.code != Code.UNIMPLEMENTED:
                raise
        current = await cls.get.aio(name, project=project, domain=domain, org=org)
        return [SandboxRun._current(current)]


#: What a run kept when it ended, by the service's ``SandboxKept``.
_KEPT = {pb.SANDBOX_KEPT_NOTHING: "nothing", pb.SANDBOX_KEPT_DISK: "disk", pb.SANDBOX_KEPT_MEMORY: "disk, memory"}


@dataclass(frozen=True)
class SandboxRun(ToJSONMixin):
    """One run of a sandbox: its first, or one a resume started."""

    #: The run's name.
    run: str
    #: Which of the sandbox's runs it is: 0 for the first.
    generation: int
    #: Its phase: ``running``, ``succeeded``, ``aborted``, ...
    phase: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    #: What it kept for a resume to start from: ``nothing``, ``disk``,
    #: ``disk, memory``, or empty while it runs or where the service doesn't say.
    kept: str = ""

    @classmethod
    def _from_proto(cls, r: Any) -> SandboxRun:
        def when(name: str) -> Optional[datetime]:
            return getattr(r, name).ToDatetime() if r.HasField(name) else None

        return cls(
            run=r.run.name,
            generation=int(r.generation),
            phase=phase_pb2.ActionPhase.Name(r.phase).removeprefix("ACTION_PHASE_").lower(),
            started_at=when("started_at"),
            ended_at=when("ended_at"),
            kept=_KEPT.get(r.kept, ""),
        )

    @classmethod
    def _current(cls, sandbox: Sandbox) -> SandboxRun:
        """The sandbox's current run, from the sandbox itself: what a service
        without ``ListSandboxRuns`` has to say about its runs."""
        return cls(
            run=sandbox.run,
            generation=sandbox.generation,
            phase=sandbox.phase,
            started_at=sandbox.created_at if sandbox.generation == 0 else None,
        )

    def to_dict(self) -> dict:
        return {
            "run": self.run,
            "generation": self.generation,
            "phase": self.phase,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "kept": self.kept,
        }

    def __rich_repr__(self):
        yield "generation", self.generation
        yield "run", self.run
        yield "phase", self.phase
        yield "started", self.started_at.isoformat(timespec="seconds") if self.started_at else ""
        yield "ended", self.ended_at.isoformat(timespec="seconds") if self.ended_at else ""
        yield "kept", self.kept
