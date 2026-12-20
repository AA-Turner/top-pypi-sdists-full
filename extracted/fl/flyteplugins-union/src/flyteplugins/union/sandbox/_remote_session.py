"""A sandbox session started outside a task: from an app or a script.

Inside a task a session is a child action of the task, and the task's own
controller starts it and waits for its address (``_session.start``). An app
has no task and no controller, so its sessions go through the platform's
``SandboxService`` instead, as :class:`flyteplugins.union.remote.Sandbox`:
``Sandbox.create`` starts the session as a run of its own, named after the
sandbox, and ``Sandbox.watch`` delivers its address as soon as its worker
reports it. Only a watch says whether a sandbox is ready, and where: a
``Sandbox.get`` (or a create's answer) is a plain read of its record, which
says whether its run has ended by that run's phase. Any process that knows the sandbox's name
can then reach it (:func:`connect_remote` with ``create=False``): another replica of the app, or the app
after a restart.

A sandbox can also be reached by a name its caller chooses
(:func:`connect_remote`): the first connect creates it, and every later one,
from this process or another, gets the same sandbox back, resumed if it was
suspended. That is what lets an agent that disconnects carry on where it was.

Both paths end in the same :class:`~flyteplugins.union.sandbox._session.Ready`,
so everything above them (``Sandbox``, its files and commands) is unchanged.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import os
import re
import time
import uuid
import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, Optional, Set, Tuple

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte.remote._client.auth._session import create_session_config
from flyte.syncify import syncify
from flyteidl2.common import phase_pb2

from flyteplugins.union.errors import SandboxNotFound, SandboxNotSupported, SandboxUsageError
from flyteplugins.union.errors import SandboxSessionError as SessionError
from flyteplugins.union.internal.sandbox.v1 import sandbox_service_pb2 as pb
from flyteplugins.union.io._sandbox_volume import SandboxVolume
from flyteplugins.union.remote import _sandbox as remote
from flyteplugins.union.remote._cluster_aware_support import _host, _org
from flyteplugins.union.remote._loop import call
from flyteplugins.union.sandbox import _session
from flyteplugins.union.sandbox._session import (
    END_GRACE_SECONDS,
    ROUTE_ENV,
    UNPLACED_PHASES,
    ConnectPhase,
    ConnectStep,
    Ready,
    Route,
    SessionSpec,
    SessionStartup,
)

logger = logging.getLogger(__name__)

#: Told each state of a sandbox that is waited for, as it is heard of.
_Seen = Optional[Callable[[pb.Sandbox], None]]
#: What a connect tells its caller's ``on_phase``.
OnPhase = Optional[Callable[[ConnectPhase], None]]


def base_of(disk: Optional[Dict[str, Any]]) -> Optional[remote.SandboxBaseDisk]:
    """The committed volume a session's disk is forked from (its ``disk``
    fields), as its sandbox's create records it; None for a new or scratch
    disk, or a volume that names no published version."""
    if not disk or disk.get("disk") not in ("fork", "snapshot") or not disk.get("disk_volume"):
        return None
    volume = SandboxVolume.model_validate_json(disk["disk_volume"])
    if not volume.locator:
        return None
    artifact = volume.last_published_artifact_name or (volume.artifact.name if volume.artifact else "")
    version = volume.published_artifact_version or volume.last_published_artifact_version or ""
    return remote.SandboxBaseDisk(uri=volume.locator, artifact=artifact or "", artifact_version=version)


def tell(on_phase: OnPhase, event: ConnectPhase) -> None:
    """``on_phase(event)``: a caller's progress display never breaks a connect,
    nor the cleanup of a failed one."""
    if on_phase is None:
        return
    try:
        on_phase(event)
    except Exception:
        logger.debug("on_phase(%s) failed", event, exc_info=True)


#: How long the watch for a session's address may say nothing before the
#: session is asked for again (a new watch's first answer: the session as it
#: is now), and how often after that. A stream can go quiet without ending (a
#: proxy between holds it open with nothing behind it), and a session that is
#: ready must not wait on one that has.
ASK_AFTER_SECONDS = 3.0
ASK_EVERY_SECONDS = 2.0
ASK_SECONDS = 10.0

#: A sandbox is backed by a run named after it, so its name has a run name's limit.
MAX_NAME_LENGTH = 30
_SUFFIX_LENGTH = 8

#: A name a sandbox is connected to by: a run name (at most 30 characters,
#: no '/' or ':'), which is also the name its disk is published as, so an
#: artifact's characters.
_CONNECT_NAME = re.compile(r"[A-Za-z0-9._-]{1,%d}" % MAX_NAME_LENGTH)

#: How long a connect waits between tries of a sandbox it can't reach, at
#: first and at most.
RETRY_SECONDS = 0.25
RETRY_MAX_SECONDS = 3.0

#: How long, at a time, a connect waits for a sandbox to end once it has
#: found it closing (a suspended one whose keep ran out refuses calls until
#: it has ended), and once its session could not be found (it may be ending,
#: or not known to its node yet).
CLOSING_WAIT_SECONDS = 10.0
GONE_WAIT_SECONDS = 2.0

#: Codes a connect retries the service's calls on: the call did not get an answer.
_TRANSIENT = frozenset({Code.UNAVAILABLE, Code.DEADLINE_EXCEEDED, Code.UNKNOWN})


@dataclass(frozen=True)
class _RoutingInfo:
    """``flyte.extend.SessionRoutingInfo``, for a flyte that predates it."""

    ip: Optional[str] = None
    port: Optional[int] = None
    name: Optional[str] = None
    namespace: Optional[str] = None
    cluster: Optional[str] = None


@dataclass(frozen=True)
class _Address:
    """``flyte.extend.SessionAddress``, for a flyte that predates it."""

    url: Optional[str] = None
    path: str = ""
    routing_info: Optional[_RoutingInfo] = None


def _address(address: Any) -> Any:
    """The sandbox's ``ActionAddress`` as the ``SessionAddress`` a session in a
    task has: the whole of it (url, path, pod and cluster), so the caller can
    reach the pod directly or through a proxy, wherever it runs."""
    try:
        from flyte.extend import SessionAddress  # noqa: PLC0415  # ty: ignore[unresolved-import]

        return SessionAddress._from_proto(address)
    except ImportError:
        routing = None
        if address.HasField("pod") or address.cluster:
            pod = address.pod
            routing = _RoutingInfo(
                ip=pod.ip or None,
                port=pod.port or None,
                name=pod.name or None,
                namespace=pod.namespace or None,
                cluster=address.cluster or None,
            )
        return _Address(url=address.url or None, path=address.path, routing_info=routing)


def sandbox_name(name: Optional[str]) -> str:
    """A new sandbox's name: what the session is for, made a valid run name,
    plus a random suffix, so two sessions for the same thing never collide."""
    prefix = re.sub(r"[^a-z0-9]+", "-", (name or "sandbox").lower()).strip("-") or "sandbox"
    prefix = prefix[: MAX_NAME_LENGTH - _SUFFIX_LENGTH - 1].rstrip("-")
    return f"{prefix}-{uuid.uuid4().hex[:_SUFFIX_LENGTH]}"


def check_connect_name(name: Any) -> str:
    """``name``, if a sandbox can be connected to by it: it is used as it is,
    as the sandbox's run's name and its disk's artifact's."""
    if not isinstance(name, str) or not _CONNECT_NAME.fullmatch(name):
        raise SandboxUsageError(
            f"a sandbox is connected to by a name of 1 to {MAX_NAME_LENGTH} letters, digits, '.', '_' and '-' "
            f"(it names the sandbox's run, so no '/' or ':', and its published disk); got {name!r}"
        )
    return name


def _outside_cluster() -> bool:
    """Whether this process can't reach a session's in-cluster address."""
    forced = os.environ.get(ROUTE_ENV, "").strip().lower()
    if forced in ("proxy", "direct"):
        return forced == "proxy"
    return not os.environ.get("KUBERNETES_SERVICE_HOST")


class _RefusedByCluster(Exception):
    """SelectCluster refused to answer by cluster (PERMISSION_DENIED)."""


#: SelectCluster's answer, or the sign-in made for it: a dataplane's base URL
#: and the Connect client arguments for it. None is the control plane.
_Found = Optional[Tuple[str, Callable[[], Dict[str, Any]]]]


class _SessionService:
    """Finds the dataplane that serves a sandbox session, as this plugin's other
    cluster-routed services find theirs (``remote._metrics``,
    ``remote._cluster_aware_support``): ``ClusterService.SelectCluster``, then
    a sign-in for the host it names, made as the caller's own with tokens from
    the control plane. A host that is the control plane's own, compared by
    host rather than by whole URL, is the control plane.

    It keeps the answer for each ``(org, cluster)``, the orgs whose callers
    were refused an answer by cluster, and one sign-in per dataplane host,
    for as long as the flyte client it was made for (a grant added later is
    used once flyte is initialised again). Concurrent lookups of one cluster share one
    SelectCluster, and concurrent sign-ins for one host share one: all of it
    runs on flyte's event loop, so no lock is needed. A failure is kept by
    none of them.
    """

    def __init__(self, cluster_service: Any, session_config: Any):
        self._cluster_service = cluster_service
        self._session_config = session_config
        self._host = _host(session_config.endpoint)
        # (org, cluster) -> its dataplane, or None for the control plane.
        self._clusters: Dict[Tuple[str, str], _Found] = {}
        # dataplane host -> its base URL and the sign-in made for it.
        self._dataplanes: Dict[str, Tuple[str, Callable[[], Dict[str, Any]]]] = {}
        # Orgs whose callers SelectCluster refused to answer by cluster.
        self._refused: Set[str] = set()
        self._asking: Dict[Tuple[str, str], "asyncio.Future[_Found]"] = {}
        self._signing_in: Dict[str, "asyncio.Future[Tuple[str, Callable[[], Dict[str, Any]]]]"] = {}

    @property
    def _workload_token(self) -> bool:
        return (self._session_config.auth_kwargs or {}).get("auth_type") == "WorkloadToken"

    async def find(self, org: str, cluster: str, attempt: Callable[[], Any]) -> _Found:
        """The dataplane that serves a session, or None for the control plane.

        A caller signed in with a workload token goes to the control plane
        without asking: a dataplane's ingress accepts OAuth tokens only. A
        session on a named ``cluster`` is asked for by it, once per ``(org,
        cluster)``. Asking by cluster takes a grant on the whole org, so an
        org refused it, and an address that names no cluster, asks by the
        run's root attempt (``attempt()``), which takes one on its project.
        That answer is never kept: a wrong pick is mended on the next
        connect, since the wrong cluster's gateway can't resolve the session.
        """
        if self._workload_token:
            return None
        if cluster and org not in self._refused:
            key = (org, cluster)
            if key in self._clusters:
                return self._clusters[key]
            try:
                return await _shared(self._asking, key, lambda: self._by_cluster(key))
            except _RefusedByCluster:
                logger.debug("SelectCluster by cluster refused in org %r; asking by the run's root attempt", org)
        return await self._dataplane(await self._select(action_attempt_id=attempt()))

    async def _by_cluster(self, key: Tuple[str, str]) -> _Found:
        from flyteidl2.common import identifier_pb2  # noqa: PLC0415

        org, cluster = key
        try:
            endpoint = await self._select(cluster_id=identifier_pb2.ClusterIdentifier(organization=org, name=cluster))
        except _RefusedByCluster:
            self._refused.add(org)
            raise
        found = await self._dataplane(endpoint)
        self._clusters[key] = found
        return found

    async def _select(self, **resource: Any) -> str:
        """The endpoint SelectCluster names for ``resource``; "" for the
        control plane, which is also what serves an older control plane's
        callers (INVALID_ARGUMENT, UNIMPLEMENTED). Asking by cluster raises
        :class:`_RefusedByCluster` when it is refused; any other failure is a
        ``RuntimeError``."""
        from flyteidl2.cluster import payload_pb2 as cluster_pb  # noqa: PLC0415

        request = cluster_pb.SelectClusterRequest(
            operation=cluster_pb.SelectClusterRequest.Operation.OPERATION_SANDBOX_SESSION, **resource
        )
        try:
            return (await call(self._cluster_service.select_cluster(request))).cluster_endpoint
        except ConnectError as e:
            if e.code in (Code.INVALID_ARGUMENT, Code.UNIMPLEMENTED):
                logger.debug("SelectCluster failed (%s); using the control plane", e.code)
                return ""
            if e.code == Code.PERMISSION_DENIED and "cluster_id" in resource:
                raise _RefusedByCluster from e
            raise RuntimeError(f"SelectCluster failed for OPERATION_SANDBOX_SESSION: {e}") from e
        except Exception as e:
            raise RuntimeError(f"SelectCluster failed for OPERATION_SANDBOX_SESSION: {e}") from e

    async def _dataplane(self, endpoint: str) -> _Found:
        """The base URL of ``endpoint`` and a sign-in for it, made once per
        host; None for no endpoint, or the control plane's own host."""
        host = _host(endpoint) if endpoint else ""
        if not host or host == self._host:
            return None
        found = self._dataplanes.get(host)
        if found is not None:
            return found
        return await _shared(self._signing_in, host, lambda: self._sign_in(host, endpoint))

    async def _sign_in(self, host: str, endpoint: str) -> Tuple[str, Callable[[], Dict[str, Any]]]:
        # The caller's own auth type, not create_session_config's default (a
        # browser login), with tokens from the control plane.
        config = self._session_config
        try:
            signed_in = await create_session_config(
                endpoint,
                config.api_key,
                insecure=config.insecure,
                insecure_skip_verify=config.insecure_skip_verify,
                auth_endpoint=config.endpoint,
                **dict(config.auth_kwargs or {}),
            )
        except Exception as e:
            raise RuntimeError(f"Failed to create session for cluster endpoint '{endpoint}': {e}") from e
        connect_kwargs = signed_in.connect_kwargs()
        found = (str(connect_kwargs["address"]).rstrip("/"), lambda: dict(connect_kwargs))
        self._dataplanes[host] = found
        return found


async def _shared(pending: Dict[Any, "asyncio.Future[Any]"], key: Any, make: Callable[[], Awaitable[Any]]) -> Any:
    """``make()``'s answer, shared by every caller that asks for ``key`` while
    it is being made. Its entry in ``pending`` is gone once it is made, so a
    failure is raised to each of them and the next caller makes it again. A
    caller that stops waiting leaves it to the others."""

    async def run() -> Any:
        try:
            return await make()
        finally:
            del pending[key]

    task = pending.get(key)
    if task is None:
        task = asyncio.ensure_future(run())
        # Read, so a failure nobody waits for any more is not logged as unread.
        task.add_done_callback(lambda t: t.cancelled() or t.exception())
        pending[key] = task
    return await asyncio.shield(task)


#: Per flyte client, its session service. Weak, so a re-initialised flyte
#: starts afresh.
_services: "weakref.WeakKeyDictionary[Any, _SessionService]" = weakref.WeakKeyDictionary()


def _session_service(client: Any) -> _SessionService:
    """Flyte ``client``'s session service."""
    service = _services.get(client)
    if service is None:
        service = _SessionService(client.cluster_service, client.session_config)
        _services[client] = service
    return service


@syncify
async def _select_dataplane(client: Any, sid: pb.SandboxIdentifier, run: str, cluster: str, org: str) -> _Found:
    """The base URL of the dataplane that serves the session of ``run``, and
    the Connect client arguments of a sign-in for it, as
    ``ClusterService.SelectCluster`` names it to flyte ``client``; None for
    the control plane (see :class:`_SessionService`). On flyte's event loop,
    as every call made with its sign-in is (see ``remote._loop``): a
    session's ``cluster`` is asked for by it, and one with none by its run's
    root attempt (action ``a0``, attempt 1).
    """
    from flyteidl2.common import identifier_pb2  # noqa: PLC0415

    org = org or _org(_host(client.session_config.endpoint))

    def root_attempt() -> Any:
        run_id = identifier_pb2.RunIdentifier(org=org, project=sid.project, domain=sid.domain, name=run)
        return identifier_pb2.ActionAttemptIdentifier(
            action_id=identifier_pb2.ActionIdentifier(run=run_id, name="a0"), attempt=1
        )

    return await _session_service(client).find(org, cluster, root_attempt)


async def _route(sid: pb.SandboxIdentifier, sandbox: Optional[pb.Sandbox] = None) -> Route:
    """The data proxy route to sandbox ``sid``: the root action of the run
    that is the sandbox now, which is what SandboxService runs it as. That
    run is the sandbox's own name until a resume starts another
    (``sandbox.run``), so each run's host is looked up.

    The host is the dataplane ``ClusterService.SelectCluster`` names for the
    session, or the control plane when it names none or the control plane's
    own host; the control plane is reached at the address flyte is signed in
    to, path included, with that sign-in. A caller signed in with a workload
    token, which only the control plane accepts, goes to the control plane
    without asking.
    """
    from flyte._initialize import get_client  # noqa: PLC0415

    client = get_client()
    session = client.session_config
    run = (sandbox.run if sandbox is not None else "") or sid.name
    cluster = sandbox.address.cluster if sandbox is not None else ""
    # The org as the platform answered it: the one flyte was initialised
    # with may be unset.
    org = (sandbox.id.org if sandbox is not None else "") or sid.org
    found = await _select_dataplane.aio(client, sid, run, cluster, org)
    base, connect = found or (str(session.connect_kwargs()["address"]).rstrip("/"), session.connect_kwargs)
    return Route(
        base=base,
        project=sid.project,
        domain=sid.domain,
        run=run,
        action="a0",
        connect=connect,
    )


def _identifier(name: str) -> pb.SandboxIdentifier:
    """The sandbox named ``name`` in the project and domain flyte was initialised with."""
    return remote._identifier(name)


def _where(sid: pb.SandboxIdentifier) -> Dict[str, str]:
    """``sid``'s project, domain and org, as ``remote.Sandbox``'s calls take them."""
    return {"project": sid.project, "domain": sid.domain, "org": sid.org}


def _root_dir() -> Path:
    from flyte._initialize import get_init_config  # noqa: PLC0415

    return get_init_config().root_dir or Path.cwd()


def _wire_spec(task: Any, sid: pb.SandboxIdentifier) -> Any:
    """The session's task as the platform takes it, serialized as a task run
    from a script is: there is no parent task whose bundle or image it shares."""
    from flyte._internal.runtime.task_serde import translate_task_to_wire  # noqa: PLC0415
    from flyte.models import SerializationContext  # noqa: PLC0415

    sctx = SerializationContext(
        project=sid.project,
        domain=sid.domain,
        org=sid.org or None,
        version="sandbox",
        root_dir=_root_dir(),
    )
    spec = translate_task_to_wire(task, sctx)
    # A gVisor session goes only to a gVisor worker. Set by number: an older
    # flyteidl2 has no name for the kind, so flyte could not write it.
    if task.session.runtime_class == "gvisor":
        spec.task_template.worker_kind = _session.WORKER_KIND_GVISOR
    return spec


def _why_ended(sandbox: pb.Sandbox) -> str:
    if sandbox.phase == phase_pb2.ACTION_PHASE_ABORTED:
        return "it was aborted"
    phase = phase_pb2.ActionPhase.Name(sandbox.phase).removeprefix("ACTION_PHASE_").lower().replace("_", " ")
    message = sandbox.error.message if sandbox.HasField("error") else ""
    return f"it {phase}: {message}" if message else f"it {phase}"


def _phase(sandbox: pb.Sandbox) -> str:
    """The phase of the sandbox's run, as ``remote.Sandbox.phase`` has it: ``queued``, ``running``, ..."""
    return phase_pb2.ActionPhase.Name(sandbox.phase).removeprefix("ACTION_PHASE_").lower()


def _state(sandbox: pb.Sandbox) -> str:
    """``pending``, ``ready`` or ``ended``, where known (``remote.Sandbox.state``)."""
    return remote.state_of(sandbox)


def _ended(sandbox: pb.Sandbox) -> bool:
    """Whether the sandbox's run has ended: as a watch says, or by its run's phase."""
    return remote.has_ended(sandbox)


def _is_ready(sandbox: pb.Sandbox) -> bool:
    """Whether a watch said the sandbox is reachable (a get never says so)."""
    return sandbox.state == pb.SANDBOX_STATE_READY


def _waiting(sandbox: Optional[pb.Sandbox]) -> bool:
    """Whether ``sandbox`` is not ready, as far as is known, and has not ended."""
    return sandbox is not None and not _is_ready(sandbox) and not _ended(sandbox)


def _unplaced(sandbox: Optional[pb.Sandbox]) -> bool:
    """Whether ``sandbox`` is waited for with its run not started by any node yet."""
    return sandbox is not None and _waiting(sandbox) and _phase(sandbox) in UNPLACED_PHASES


def _queue_text(queue: Optional[str]) -> str:
    if queue is None:
        return "its queue"
    return f"queue {queue!r}" if queue else "the default queue"


def _ended_before_ready(sid: pb.SandboxIdentifier, sandbox: pb.Sandbox) -> SessionError:
    return SessionError(f"sandbox session {sid.name} ended before it was ready: {_why_ended(sandbox)}")


async def _first_ready(sid: pb.SandboxIdentifier, *, settle: bool = False, seen: _Seen = None) -> pb.Sandbox:
    """Watches the sandbox until it is reachable: the watch's first answer is
    the sandbox as it is now, so one that is ready already is returned at
    once. The watch may be opened before the sandbox is created: it reports
    it pending until it is. A watch the service closes (UNAVAILABLE) is opened
    again. ``settle``: one that ends is returned too, rather than raised.
    ``seen`` is told the sandbox each time the watch reports it."""
    delay = RETRY_SECONDS
    while True:
        try:
            async for watched in remote.Sandbox.watch.aio(sid.name, **_where(sid)):
                delay = RETRY_SECONDS
                sandbox = watched.pb2
                if seen is not None:
                    seen(sandbox)
                if _is_ready(sandbox):
                    return sandbox
                if _ended(sandbox):
                    if settle:
                        return sandbox
                    raise _ended_before_ready(sid, sandbox)
        except ConnectError as e:
            if e.code != Code.UNAVAILABLE:
                raise
            logger.debug("sandbox %s: the watch closed (%s); opening it again", sid.name, e.message)
            await asyncio.sleep(delay)
            delay = min(delay * 2, RETRY_MAX_SECONDS)
            continue
        raise SessionError(f"sandbox session {sid.name}: the watch for its address ended before it was ready")


async def _bounded_ask(awaitable: Any) -> Any:
    """``awaitable``'s answer, if it comes within :data:`ASK_SECONDS`; None if
    it doesn't, or is an error."""
    ask = asyncio.ensure_future(awaitable)
    done, _ = await asyncio.wait({ask}, timeout=ASK_SECONDS)
    if not done:
        ask.cancel()
        return None
    try:
        return ask.result().pb2
    except ConnectError:
        return None


async def _asked(sid: pb.SandboxIdentifier) -> Optional[pb.Sandbox]:
    """The sandbox's record as it is now (a get: its run and phase, with no
    state nor address), if it can be had within :data:`ASK_SECONDS`. None
    when it can't, or when it is not created yet. For whether it has ended."""
    return await _bounded_ask(remote.Sandbox.get.aio(sid.name, **_where(sid)))


async def _watched_now(sid: pb.SandboxIdentifier) -> Optional[pb.Sandbox]:
    """The sandbox as it is now, with its state and, while it is ready, its
    address (a new watch's first answer), if it can be had within
    :data:`ASK_SECONDS`. None when it can't. For whether it is ready."""
    return await _bounded_ask(remote.Sandbox.current.aio(sid.name, **_where(sid)))


async def _until_ready(
    sid: pb.SandboxIdentifier,
    watch: "asyncio.Future[pb.Sandbox]",
    timeout: float,
    *,
    settle: bool = False,
    seen: _Seen = None,
) -> pb.Sandbox:
    """The sandbox once it is reachable, within ``timeout``
    (``asyncio.TimeoutError`` past it): as ``watch`` reports it, or, while the
    watch says nothing, as a new watch's first answer says it is now. Never
    waits on the watch to end: a stream that has gone quiet may not.
    ``settle``: one that has ended is returned too, rather than raised.
    ``seen`` is told the sandbox each time it is asked for (a watch only
    reports changes, so a sandbox that stays queued is heard of this way)."""
    deadline = time.monotonic() + timeout
    ask_at = time.monotonic() + ASK_AFTER_SECONDS
    while True:
        now = time.monotonic()
        done, _ = await asyncio.wait({watch}, timeout=max(min(deadline, ask_at) - now, 0.0))
        if done:
            return watch.result()
        if time.monotonic() >= deadline:
            raise asyncio.TimeoutError
        sandbox = await _watched_now(sid)
        if sandbox is not None:
            if seen is not None:
                seen(sandbox)
            if _is_ready(sandbox):
                return sandbox
            if _ended(sandbox):
                if settle:
                    return sandbox
                raise _ended_before_ready(sid, sandbox)
        ask_at = time.monotonic() + ASK_EVERY_SECONDS


async def _ready(sid: pb.SandboxIdentifier, sandbox: pb.Sandbox, startup: SessionStartup, spec: SessionSpec) -> Ready:
    """The session of ``sandbox``, as a watch reported it ready: only a
    watch's answer carries its address."""
    address = _address(sandbox.address)
    url = _session.endpoint(address)
    started = time.monotonic()
    generation = int(sandbox.generation)

    async def stop(reason: str = "sandbox session cancelled") -> None:
        await remote.Sandbox.delete.aio(sid.name, reason=reason, **_where(sid))

    async def forget() -> None:
        # Its run has ended: the delete aborts nothing, and only takes the
        # sandbox off the list. A session is never resumed by name, so it
        # has nothing there to keep (what it published is an artifact).
        await remote.Sandbox.delete.aio(sid.name, reason="sandbox session closed", **_where(sid))

    async def ended(grace: float = END_GRACE_SECONDS) -> Optional[str]:
        # None while it runs. `grace`: how long to wait for an end to arrive,
        # since a failed call usually comes before the worker's report of why.
        # Asked for with a get: whether its run has ended is its phase.
        deadline = time.monotonic() + grace
        while True:
            try:
                current = (await remote.Sandbox.get.aio(sid.name, **_where(sid))).pb2
            except ConnectError as e:
                if e.code == Code.NOT_FOUND:
                    return "it no longer exists"
                current = None  # unknown: not taken for an end
            if current is not None and int(current.generation) != generation:
                # The sandbox is on another run now: the one this session was
                # has ended, and a resume started the next.
                return f"it ended, and the sandbox was started again (generation {current.generation})"
            if current is not None and _ended(current):
                why = _why_ended(current)
                if time.monotonic() - started >= spec.max_duration * 0.98:
                    why += f" (it reached max_duration={spec.max_duration:g}s; raise it if the work needs longer)"
                return why
            if time.monotonic() >= deadline:
                return None
            await asyncio.sleep(0.25)

    if _outside_cluster():
        route = await _route(sid, sandbox)
        return Ready(
            name=sid.name,
            address=address,
            endpoint=route.api,
            # Looking its host up is part of connecting to it.
            startup=dataclasses.replace(startup, connect=time.monotonic() - started),
            stop=stop,
            ended=ended,
            route=route,
            generation=generation,
            base_disk=remote.Sandbox(pb2=sandbox).base_disk,
            forget=forget,
        )
    if url is None:
        raise SessionError(f"sandbox session {sid.name} reported no reachable address: {address}")
    return Ready(
        name=sid.name,
        address=address,
        endpoint=url,
        startup=startup,
        stop=stop,
        ended=ended,
        generation=generation,
        base_disk=remote.Sandbox(pb2=sandbox).base_disk,
        forget=forget,
    )


async def start_remote(
    spec: SessionSpec = SessionSpec(),
    *,
    name: Optional[str] = None,
    ready_timeout: float = 120.0,
    env_name: str = "",
    disk: Optional[Dict[str, Any]] = None,
) -> Ready:
    """Starts a sandbox through SandboxService and waits for its address.

    The watch for the address is opened alongside the create, not after it,
    so the address is not held up by the create's round trip: the platform
    enqueues the session before it has finished recording its run.

    ``ready_timeout`` bounds the whole of it, the create included: a call or
    a stream that never answers fails the start, and never holds it. The
    lookup of a ready session's dataplane (:func:`_route`) is not bounded by it.
    """
    sid = _identifier(sandbox_name(name))
    task = _session.session_task(spec, env_name=env_name, disk=disk, display_name=name or "")
    task_spec = _wire_spec(task, sid)

    started = time.monotonic()
    watch = asyncio.ensure_future(_first_ready(sid))
    submitted = started
    created = False
    try:
        create = asyncio.ensure_future(
            remote.Sandbox.create.aio(
                sid.name,
                task_spec,
                queue=spec.queue,
                labels=dict(spec.labels),
                base_disk=base_of(disk),
                **_where(sid),
            )
        )
        done, _ = await asyncio.wait({create}, timeout=ready_timeout)
        if not done:
            create.cancel()
            raise asyncio.TimeoutError
        create.result()
        created = True
        submitted = time.monotonic()
        sandbox = await _until_ready(sid, watch, max(ready_timeout - (submitted - started), 0.001))
        watch.cancel()  # it may still be open, if the sandbox said so itself
        addressed = time.monotonic()
        return await _ready(
            sid,
            sandbox,
            # The address can arrive before the create returns; it is never
            # counted as arriving before it was asked for.
            SessionStartup(submit=submitted - started, ready=max(addressed - submitted, 0.0)),
            spec,
        )
    except BaseException as e:
        watch.cancel()
        # Created (or possibly created: the create's answer was lost), so it
        # may yet start: a session nobody will use is deleted, whether its
        # start failed or its caller stopped waiting.
        if created or not isinstance(e, ConnectError) or e.code not in (Code.INVALID_ARGUMENT, Code.PERMISSION_DENIED):
            # Not waited for past ASK_SECONDS: this is already a failure's way out.
            delete = asyncio.ensure_future(
                remote.Sandbox.delete.aio(sid.name, reason="sandbox session did not become ready", **_where(sid))
            )
            delete.add_done_callback(lambda d: d.cancelled() or d.exception())
            try:
                await asyncio.shield(asyncio.wait({delete}, timeout=ASK_SECONDS))
            except BaseException:
                pass
        if isinstance(e, asyncio.TimeoutError):
            raise SessionError(f"sandbox session {sid.name} was not ready within {ready_timeout:g}s") from e
        if isinstance(e, SessionError) or not isinstance(e, Exception):
            raise
        raise SessionError(f"sandbox session {sid.name} failed to start: {e}") from e


# --- Reaching a sandbox by a name its caller chose ---------------------------------------------


async def _bounded(awaitable: Any, timeout: float) -> Any:
    """``awaitable``, failed with ``asyncio.TimeoutError`` past ``timeout``."""
    return await asyncio.wait_for(awaitable, timeout=max(timeout, 0.001))


async def _find(
    sid: pb.SandboxIdentifier,
    task_spec: Any,
    spec: SessionSpec,
    timeout: float,
    base_disk: Optional[remote.SandboxBaseDisk] = None,
) -> Tuple[pb.Sandbox, bool, bool]:
    """The sandbox named ``sid``: (it, whether this call created it, whether
    this call started it again after its run had ended).

    With ``task_spec`` it is created if there is none: the service returns
    the existing one rather than a second (``already_exists``), so a create
    is also how an existing sandbox is found, in one call. Without, it must
    exist. One whose run has ended is resumed (``ResumeSandbox``): its next
    run starts from what the last kept. One that can't be (deleted, not
    resumable, its last run failed or kept nothing; or a control plane
    without resume) raises a clear :class:`SessionError`. An UNAVAILABLE
    resume (its last run ended moments ago, its disk not recorded yet) is
    raised as it is, for the caller's loop to try again."""
    if task_spec is not None:
        got = await _bounded(
            remote.Sandbox.create.aio(
                sid.name,
                task_spec,
                queue=spec.queue,
                labels=dict(spec.labels),
                resumable=True,
                base_disk=base_disk,
                **_where(sid),
            ),
            timeout,
        )
        if not got.already_exists:
            return got.pb2, True, False
    else:
        try:
            got = await _bounded(remote.Sandbox.get.aio(sid.name, **_where(sid)), timeout)
        except ConnectError as e:
            if e.code == Code.NOT_FOUND:
                raise SandboxNotFound(f"no sandbox session named {sid.name!r} in {sid.project}/{sid.domain}") from e
            raise
    if not got.is_ended:
        return got.pb2, False, False
    if task_spec is None:
        # Attaching only connects: starting a sandbox again is a connect's.
        raise SessionError(f"sandbox session {sid.name} has ended: {_why_ended(got.pb2)}")
    try:
        resumed = await _bounded(remote.Sandbox.resume.aio(sid.name, **_where(sid)), timeout)
    except SandboxNotSupported as e:
        raise SessionError(
            f"sandbox {sid.name} has ended ({_why_ended(got.pb2)}), and this platform can't start a sandbox "
            f"again once its run has ended yet: connect to another name to start a new sandbox"
        ) from e
    except ConnectError as e:
        if e.code in (Code.FAILED_PRECONDITION, Code.NOT_FOUND):
            raise SessionError(
                f"sandbox {sid.name} has ended ({_why_ended(got.pb2)}), and can't be started again: {e.message}. "
                f"Connect to another name to start a new sandbox"
            ) from e
        raise
    if resumed.is_ended:
        raise SessionError(f"sandbox {sid.name} has ended ({_why_ended(resumed.pb2)}), and can't be started again")
    return resumed.pb2, False, resumed.started


async def _until_ended(sid: pb.SandboxIdentifier, timeout: float) -> bool:
    """Waits up to ``timeout`` for the sandbox to end; whether it has. Asked
    for (a get, whose run's phase says it), not watched: this is a short wait
    between tries."""
    deadline = time.monotonic() + timeout
    while True:
        current = await _asked(sid)
        if current is not None and _ended(current):
            return True
        if time.monotonic() >= deadline:
            return False
        await asyncio.sleep(min(ASK_EVERY_SECONDS, max(deadline - time.monotonic(), 0.0)))


async def _resume_or_probe(ready: Ready, timeout: float) -> Tuple[str, str]:
    """Resumes the session if it is suspended, else checks it answers: (what
    it is, what it said). What it is: ``resumed``; ``running`` (it was not
    suspended, and answers); ``closing`` (it refuses calls as suspended: its
    keep ran out and it is ending); ``gone`` (its node, or the data proxy,
    has no such session: it is ending, or not known there yet); or
    ``unreachable`` (no answer).

    One try of each call, with no retries of the client's own: the caller's
    loop decides what to do next, within its deadline. Nothing here stops the
    session, whatever it answers: it may be someone else's to keep."""
    from flyteplugins.union.sandbox._client import SandboxClient, unreached  # noqa: PLC0415

    auth = {"auth": ready.route.client_kwargs()} if ready.route is not None else {}
    client = SandboxClient(ready.endpoint, **auth)
    deadline = time.monotonic() + timeout

    def what(e: BaseException) -> Optional[Tuple[str, str]]:
        message = getattr(e, "message", "") or str(e)
        if isinstance(e, ConnectError):
            if e.code == Code.PERMISSION_DENIED and "suspend" in message.lower():
                return "closing", message
            if e.code in (Code.NOT_FOUND, Code.UNIMPLEMENTED):
                return "gone", message
        if isinstance(e, asyncio.TimeoutError) or unreached(e):
            return "unreachable", message or type(e).__name__
        return None

    try:
        try:
            await _bounded(client.resume_session(), deadline - time.monotonic())
            return "resumed", ""
        except Exception as e:
            # Not suspended (FAILED_PRECONDITION; also a suspended one whose
            # keep ran out), or a node without ResumeSession, or a route the
            # node has no session for (a bare 404 reads as UNIMPLEMENTED):
            # whether it runs is what its health says.
            if not (isinstance(e, ConnectError) and e.code in (Code.FAILED_PRECONDITION, Code.UNIMPLEMENTED)):
                found = what(e)
                if found is None:
                    raise
                return found
        try:
            await _bounded(client.health(), deadline - time.monotonic())
            return "running", ""
        except Exception as e:
            found = what(e)
            if found is None:
                raise
            return found
    finally:
        await client.close()


async def connect_remote(
    name: str,
    spec: SessionSpec = SessionSpec(),
    *,
    ready_timeout: float = 120.0,
    env_name: str = "",
    disk: Optional[Dict[str, Any]] = None,
    create: bool = True,
    on_phase: OnPhase = None,
) -> Ready:
    """The sandbox named ``name``, exactly: created if there is none, waited
    for if it is starting, resumed if it is suspended, and found as it is if
    it runs. The returned ``Ready`` says which (``connected``), and which of
    the sandbox's runs it is (``generation``).

    A sandbox that exists is used as it is, whatever ``spec`` and ``disk``
    say: they are only for creating one. ``create=False`` never creates (and
    never starts one that ended again): what ``env.connect(name, create=False)``
    is.

    It is a loop, bounded by ``ready_timeout`` as a whole but for the lookup
    of a ready session's dataplane (:func:`_route`), which is not bounded by
    it and whose time comes out of it::

        find (create, or get)  ──  wait until ready or ended  ──  resume, or check it answers
          ▲                                                        │
          └─── it ended, is closing, or did not answer ────────────┘

    A sandbox found ended is started again as its next run where the
    platform can do that (``ResumeSandbox``), and raises a clear
    :class:`SessionError` where it can't yet. One that refuses calls as
    suspended after its keep ran out is ending: it is waited for to end, and
    found again. Nothing in the loop stops or deletes a sandbox, but one this
    call created and leaves unused, on a failure or a cancel: never one that
    existed, nor one whose create's answer was lost (it may be another
    caller's by then).

    ``on_phase`` is told what the connect is doing as it changes
    (:class:`ConnectPhase`): finding the sandbox, waiting for a node to start
    it, starting it again, connecting, and the deletion of one this call
    created and gave up on. A timeout says whether the sandbox was ever
    placed on a node.
    """
    check_connect_name(name)
    sid = _identifier(name)
    task_spec = None
    base = None
    if create:
        task = _session.session_task(spec, env_name=env_name, disk=disk, display_name=name)
        task_spec = _wire_spec(task, sid)
        base = base_of(disk)

    started = time.monotonic()
    deadline = started + ready_timeout
    # Sticky: a later find's create answers already_exists for the sandbox
    # this call created.
    created = False
    restored = False
    last = ""
    delay = RETRY_SECONDS
    # The sandbox as last heard of, and what on_phase was last told of it.
    latest: Optional[pb.Sandbox] = None
    told: Optional[Tuple[str, str, str, int]] = None

    def say(step: ConnectStep, sandbox: Optional[pb.Sandbox] = None, message: str = "") -> None:
        nonlocal told
        sandbox = sandbox if sandbox is not None else latest
        state, phase = (_state(sandbox), _phase(sandbox)) if sandbox is not None else ("", "")
        generation = int(sandbox.generation) if sandbox is not None else 0
        key = (step, state, phase, generation)
        if key == told and not message:
            return
        told = key
        queue = spec.queue if created else None
        tell(
            on_phase,
            ConnectPhase(step, name, state=state, phase=phase, generation=generation, queue=queue, message=message),
        )

    def seen(sandbox: pb.Sandbox) -> None:
        # Told what a watch or a resume says (with a state), and what a find
        # says (a create's or a get's answer: no state, so never "waiting"
        # for a sandbox that may well be ready; the watch says which).
        nonlocal latest
        latest = sandbox
        if sandbox.state == pb.SANDBOX_STATE_PENDING:
            say("waiting", sandbox)

    async def pause() -> None:
        nonlocal delay
        await asyncio.sleep(min(delay, max(deadline - time.monotonic(), 0.0)))
        delay = min(delay * 2, RETRY_MAX_SECONDS)

    try:
        while True:
            if time.monotonic() >= deadline:
                raise asyncio.TimeoutError
            say("finding")
            try:
                sandbox, made, revived = await _find(sid, task_spec, spec, deadline - time.monotonic(), base)
            except ConnectError as e:
                if e.code not in _TRANSIENT:
                    raise
                last = f"the sandbox service did not answer: {e.message}"
                await pause()
                continue
            created, restored = created or made, restored or revived
            if revived:
                say("restoring", sandbox)
            seen(sandbox)
            submitted = time.monotonic()
            # Whatever the find said, the watch says whether it is ready, and
            # where: its first answer is the sandbox as it is now.
            watch = asyncio.ensure_future(_first_ready(sid, settle=True, seen=seen))
            try:
                sandbox = await _until_ready(sid, watch, deadline - time.monotonic(), settle=True, seen=seen)
            finally:
                watch.cancel()
            latest = sandbox
            if _ended(sandbox):
                if made or revived:
                    # The run this call started ended before it was ready:
                    # starting it again would end the same way.
                    raise _ended_before_ready(sid, sandbox)
                # It ended between being found and being ready (its keep ran
                # out, it was deleted): found again, it is started again, or
                # says it can't be.
                last = f"it ended: {_why_ended(sandbox)}"
                continue
            ready = await _ready(
                sid,
                sandbox,
                SessionStartup(submit=submitted - started, ready=max(time.monotonic() - submitted, 0.0)),
                spec,
            )
            say("connecting", sandbox)
            state, said = await _resume_or_probe(ready, deadline - time.monotonic())
            if state in ("resumed", "running"):
                if restored:
                    how = "restored"
                elif created:
                    how = "created"
                else:
                    how = "resumed" if state == "resumed" else "attached"
                if state == "resumed":
                    say("resumed", sandbox)
                return dataclasses.replace(ready, connected=how)
            last = f"its session is {state}: {said}" if said else f"its session is {state}"
            logger.debug("sandbox %s: %s; trying again", sid.name, last)
            if state == "closing":
                say("ending", sandbox, message=said)
                await _until_ended(sid, min(CLOSING_WAIT_SECONDS, max(deadline - time.monotonic(), 0.0)))
            elif state == "gone":
                say("retrying", sandbox, message=last)
                await _until_ended(sid, min(GONE_WAIT_SECONDS, max(deadline - time.monotonic(), 0.0)))
            else:
                say("retrying", sandbox, message=last)
                await pause()
    except BaseException as e:
        timed_out = isinstance(e, asyncio.TimeoutError)
        unplaced = _unplaced(latest)
        if timed_out and unplaced:
            why = f"it was never placed on a node within {ready_timeout:g}s"
        elif timed_out:
            why = f"it was not ready within {ready_timeout:g}s"
        elif isinstance(e, (asyncio.CancelledError, KeyboardInterrupt)):
            why = "the connect was cancelled"
        else:
            why = f"the connect failed: {e}"
        if created:
            # This call's own sandbox, which nobody will use: deleted, not
            # waited for past ASK_SECONDS, as a failed start's is.
            delete = asyncio.ensure_future(
                remote.Sandbox.delete.aio(sid.name, reason="sandbox session did not become ready", **_where(sid))
            )
            delete.add_done_callback(lambda d: d.cancelled() or d.exception())
            try:
                await asyncio.shield(asyncio.wait({delete}, timeout=ASK_SECONDS))
            except BaseException:
                pass
            if delete.done() and not delete.cancelled() and delete.exception() is None:
                say("deleted", message=why)
            else:
                failed = delete.exception() if delete.done() and not delete.cancelled() else None
                say("delete_failed", message=f"{why}; deleting it failed: {failed or 'no answer'}")
        if timed_out:
            if unplaced and latest is not None:
                queue = _queue_text(spec.queue if created else None)
                raise SessionError(
                    f"sandbox session {name} was not ready within {ready_timeout:g}s: it was never placed on a "
                    f"node (it stayed {_phase(latest).replace('_', ' ')} on {queue}, and no node picked it up; "
                    f"is there capacity for it?)"
                ) from e
            # Pending as a watch (or a resume) said it: a find's answer
            # carries no state, and says nothing of whether it reported.
            if latest is not None and latest.state == pb.SANDBOX_STATE_PENDING:
                raise SessionError(
                    f"sandbox session {name} was not ready within {ready_timeout:g}s: it was placed on a node "
                    f"({_phase(latest).replace('_', ' ')}) but did not report its address"
                ) from e
            why = f" (last: {last})" if last else ""
            raise SessionError(f"sandbox session {name} was not ready within {ready_timeout:g}s{why}") from e
        if isinstance(e, SessionError) or not isinstance(e, Exception):
            raise
        raise SessionError(f"sandbox session {name} could not be connected to: {e}") from e
