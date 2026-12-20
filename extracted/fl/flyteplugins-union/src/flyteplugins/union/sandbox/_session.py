"""A sandbox session: a child action of the running task, or, outside a task,
a sandbox of its own (``_remote_session``).

A session is a task of its runtime class's type (:data:`SESSION_TASK_TYPES`:
``firecracker`` or ``gvisor``) whose template names that runtime's worker kind,
so the scheduler sends it to a node of that runtime rather than starting a pod.
The worker boots a Firecracker microVM (or a gVisor sandbox) for it, with its
secrets and env, and publishes where it can be reached, which the session's
``wait`` returns as a ``flyte.extend.SessionAddress``.

Inside a task, starting one and waiting for that address is
``flyte.extend.new_session``'s job: the task's controller does it on the task's
own watch. Outside a task (an app, a script) there is no controller, and
``_remote_session`` does both through the platform's SandboxService. This
module builds the session's task, picks between the two, and resolves the
address to an endpoint.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Literal, Optional

import flyte
from flyte import Resources, SecretRequest
from flyte.extend import TaskTemplate
from flyte.models import NativeInterface, SerializationContext

from flyteplugins.union.errors import SandboxSessionError as SessionError
from flyteplugins.union.errors import SandboxUsageError

NetworkMode = Literal["none", "host", "allowlist"]

#: What a session runs in: a Firecracker microVM (a guest kernel of its own,
#: on nodes with nested virtualization), or a gVisor sandbox (a user-space
#: kernel, on any node).
RuntimeClass = Literal["microvm", "gvisor"]

#: The session task's type of each runtime class, which its task is named
#: after too: a sandbox node declares its runtime's, and the scheduler sends it
#: only sessions of that type.
SESSION_TASK_TYPES: Dict[str, str] = {"microvm": "firecracker", "gvisor": "gvisor"}

#: ``TaskTemplate.worker_kind`` of a gVisor session (``WORKER_KIND_GVISOR``):
#: the scheduler sends it only to a gVisor worker, as it sends a microVM
#: session (``WORKER_KIND_MICROVM``) only to a microVM one. By number, for a
#: flyteidl2 too old to name it.
WORKER_KIND_GVISOR = 4


def _flyteidl_names_gvisor() -> bool:
    """Whether the installed flyteidl2 has ``WORKER_KIND_GVISOR``, which flyte
    needs to serialize a task whose ``worker_kind`` is ``"gvisor"``."""
    from flyteidl2.core import tasks_pb2  # noqa: PLC0415

    return "WORKER_KIND_GVISOR" in tasks_pb2.WorkerKind.keys()


@dataclass(frozen=True)
class SessionSpec:
    """Everything a session's task carries."""

    max_duration: float = 3600.0
    network: NetworkMode = "none"
    #: ``network="allowlist"``: the domains and CIDRs sessions may reach.
    network_allow: tuple[str, ...] = ()
    #: The secrets the sandbox gets, as a task with them would.
    secrets: Optional[SecretRequest] = None
    env_vars: tuple[tuple[str, str], ...] = ()
    resources: Optional[Resources] = None
    queue: str = ""
    #: Labels of the run a session started outside a task is.
    labels: tuple[tuple[str, str], ...] = ()
    #: What the session runs in.
    runtime_class: RuntimeClass = "microvm"
    #: A node-local cache disk at ``/cache`` (microVMs only).
    mount_cache: bool = False


@dataclass(kw_only=True)
class SessionTask(TaskTemplate):
    """A session's task: run by a sandbox worker, which boots a Firecracker
    microVM for it (or starts a gVisor sandbox: its ``task_type`` and
    ``worker_kind`` are the session's runtime class's) and never retries it. Its env vars and resources go in a
    container, as a task's do, when it sets any; the rest of the session is
    the template's custom struct."""

    session: SessionSpec = field(default_factory=SessionSpec)
    #: What the session's disk starts as (``_volumes.disk_fields``): in the
    #: template's custom, so starting a session offloads no input.
    disk: Dict[str, Any] = field(default_factory=dict)
    task_type: str = field(default="", init=False)
    worker_kind: str = field(default="microvm", init=False, repr=False, compare=False)

    def __post_init__(self):
        super().__post_init__()
        spec = self.session
        self.task_type = SESSION_TASK_TYPES[spec.runtime_class]
        self.runs_in_container = bool(spec.env_vars or spec.resources is not None)
        # With an older flyteidl2 a gVisor session's kind is set on the wire
        # instead (_remote_session._wire_spec); inside a task, start refuses it.
        if spec.runtime_class == "gvisor" and _flyteidl_names_gvisor():
            self.worker_kind = "gvisor"

    def custom_config(self, sctx: SerializationContext) -> Dict[str, Any]:
        spec = self.session
        fields: Dict[str, Any] = {
            "backend": "agent",
            "hold_ms": float(int(spec.max_duration * 1000)),
            "publish_value": True,  # report the address on the RUNNING update
            "network": spec.network,
        }
        if spec.network_allow:
            fields["network_allow"] = list(spec.network_allow)
        if spec.mount_cache:
            fields["cache"] = True
        fields.update(self.disk)
        return fields


def session_task(
    spec: SessionSpec = SessionSpec(),
    *,
    env_name: str = "",
    disk: Optional[Dict[str, Any]] = None,
    display_name: str = "",
) -> SessionTask:
    """The task a session runs. ``env_name`` is the sandbox environment's
    (its task type when empty); ``display_name`` (the session's name) is what
    its action is shown as. The task's own name is its type, the same for
    every session of a runtime class."""
    task_type = SESSION_TASK_TYPES[spec.runtime_class]
    return SessionTask(
        name=task_type,
        short_name=display_name or task_type,
        interface=NativeInterface(inputs={}, outputs={}),
        # The microVM boots the node's base: no task image applies.
        image=None,
        secrets=spec.secrets,
        env_vars=dict(spec.env_vars) or None,
        resources=spec.resources,
        parent_env_name=env_name or task_type,
        session=spec,
        disk=dict(disk or {}),
    )


async def _still_running(grace: float = 0.0) -> Optional[str]:
    return None


@dataclass(frozen=True)
class SessionStartup:
    """Timing breakdown for starting and connecting to a sandbox, in seconds (``sb.startup``)."""

    #: Time spent submitting the sandbox request.
    submit: float
    #: Time from submission until the sandbox reported ready (scheduling and boot).
    ready: float
    #: Time spent establishing the initial health-check connection.
    connect: float = 0.0

    @property
    def total(self) -> float:
        """Total startup time in seconds (``submit + ready + connect``)."""
        return self.submit + self.ready + self.connect


#: The phases of a sandbox's run before a node has started it: no worker has
#: leased it yet (``ActionPhase`` names, lower case, as ``ConnectPhase.phase``).
UNPLACED_PHASES = frozenset({"", "unspecified", "queued", "waiting_for_resources"})


#: What ``env.connect`` is doing (:attr:`ConnectPhase.step`).
ConnectStep = Literal[
    "finding", "waiting", "restoring", "connecting", "resumed", "ending", "retrying", "deleted", "delete_failed"
]


@dataclass(frozen=True)
class ConnectPhase:
    """Progress event passed to the ``on_phase`` callback of :meth:`SandboxEnvironment.connect`.

    ``step`` is one of:

    - ``"finding"``: looking up the sandbox, or creating it if missing;
    - ``"waiting"``: waiting for the sandbox to start (check :attr:`placed` to
      distinguish queued from starting);
    - ``"restoring"``: starting a new run (``generation``) after the previous
      run ended;
    - ``"connecting"``: sandbox is ready; resuming if suspended and checking
      connectivity;
    - ``"resumed"``: resumed a suspended sandbox;
    - ``"ending"``: waiting for an expired suspended sandbox to finish ending
      before restoring it;
    - ``"retrying"``: sandbox did not answer (``message`` explains why) and is
      being retried;
    - ``"deleted"``: deleted a newly created sandbox after giving up
      (``message`` explains why); ``"delete_failed"`` if cleanup failed.
    """

    #: Current connection step.
    step: ConnectStep
    #: Name of the sandbox.
    sandbox: str
    #: Sandbox state (``"pending"``, ``"ready"``, or ``"ended"``), if known.
    state: str = ""
    #: Current run phase (for example ``"queued"``, ``"waiting_for_resources"``,
    #: ``"initializing"``, or ``"running"``), if known.
    phase: str = ""
    #: Run generation number (``0`` for the first run).
    generation: int = 0
    #: Queue used when this call created the sandbox (``""`` for the default
    #: queue), or ``None`` for a pre-existing sandbox.
    queue: Optional[str] = None
    #: Optional detail message for retries or cleanup failures.
    message: str = ""

    @property
    def placed(self) -> bool:
        """``True`` once the sandbox has been placed and started (it may still be booting)."""
        return self.phase not in UNPLACED_PHASES


#: ``proxy`` or ``direct`` forces how a session started outside a task is
#: reached; by default a caller in a Kubernetes cluster calls its address, and
#: any other goes through the data proxy (:class:`Route`).
ROUTE_ENV = "UNION_SANDBOX_ROUTE"


@dataclass(frozen=True)
class Route:
    """How a caller outside the cluster reaches a session: through the
    platform's data proxy, as the caller's own Union sign-in, rather than at
    its in-cluster address.

    The data proxy finds the session by its action (``run``/``action``),
    checks the caller may create executions in its project, and forwards to
    the node that hosts it, adding the session's token on the way: the caller
    never holds it. Needs a data proxy with the session API route.
    """

    #: The data proxy that serves the session: its cluster's dataplane, e.g.
    #: ``https://my-cluster.dp.example.union.ai``, as ``ClusterService.SelectCluster``
    #: names it, or the control plane, e.g. ``https://example.union.ai``.
    base: str
    project: str
    domain: str
    run: str
    action: str
    #: The Connect client arguments of the caller's sign-in for ``base``:
    #: ``connect_kwargs()`` of ``flyte``'s session config, or of one made for
    #: the dataplane from it. Its credentials and HTTP client
    #: are used; see :meth:`client_kwargs`.
    connect: Callable[[], Dict[str, Any]]

    def _action(self) -> str:
        return f"action/{self.project}/{self.domain}/{self.run}/{self.action}"

    @property
    def api(self) -> str:
        """Where the session's own API (commands, files, its disk) is served."""
        return f"{self.base}/dataplane/session/v1/generated_name/{self._action()}"

    def port(self, port: int, scheme: str = "http") -> str:
        """Where a server on ``port`` in the session is served (a WebSocket
        passes through). A client must send the caller's credentials."""
        base = self.base
        if scheme == "ws":
            base = "ws" + base[len("http") :]
        return f"{base}/dataplane/session/v1/generated_name/{port}/{self._action()}"

    def client_kwargs(self) -> Dict[str, Any]:
        """What a Connect client of the session's API is made with: the
        caller's credentials on each call, over flyte's connections, and none
        of flyte's retries (a call to a session is not always one to repeat)."""
        from flyteplugins.union.sandbox._signin import session_interceptors  # noqa: PLC0415

        kw = self.connect()
        return {
            "interceptors": session_interceptors(kw.get("interceptors", ())),
            "http_client": kw.get("http_client"),
        }


@dataclass(frozen=True)
class Ready:
    """A session that has reported where it can be reached."""

    name: str
    #: The session's ``flyte.extend.SessionAddress``.
    address: Any
    endpoint: str
    startup: SessionStartup
    #: Aborts the session, with why.
    stop: Callable[[str], Awaitable[None]]
    #: Why the session has ended, or None while it runs (see :func:`start`).
    ended: Callable[..., Awaitable[Optional[str]]] = _still_running
    #: Set when the caller is outside the cluster: ``endpoint`` is then the
    #: session's API through the data proxy, called as the caller's sign-in.
    route: Optional[Route] = None
    #: A sandbox reached by name (``env.connect``): which of its runs this is
    #: (0 for the first; a resume of one that ended starts the next)...
    generation: int = 0
    #: ...and how it was found: ``created``, ``attached`` (it was running),
    #: ``resumed`` (it was suspended) or ``restored`` (it had ended, and was
    #: started again from what it kept). Empty for any other session.
    connected: str = ""
    #: A sandbox reached by name: the committed volume its disk was created
    #: from, as its create recorded it (None for a new disk, or one that
    #: records none). Not changed by a resume.
    base_disk: Any = None
    #: A session started outside a task, as a sandbox of its own: removes that
    #: sandbox once its run has ended, so a session leaves nothing listed
    #: behind it (``flyte get sandbox``). None for any other session.
    forget: Optional[Callable[[], Awaitable[None]]] = None


#: How long a failed call waits for the session's end to arrive: the failure
#: (a refused connection) usually comes before the worker's report of why.
END_GRACE_SECONDS = 5.0


def endpoint(address: Any) -> Optional[str]:
    """The endpoint to call from inside the cluster: ``url`` when set, else
    ``http://{ip}:{port}{path}`` from its routing info. A caller outside the
    cluster goes through the data proxy instead (:class:`Route`)."""
    if address.url:
        return address.url
    routing = address.routing_info
    if routing is not None and routing.ip:
        return f"http://{routing.ip}:{routing.port or 80}{address.path}"
    return None


def _remote() -> Any:
    """``_remote_session``, which needs the SandboxService stubs' flyteidl2
    types (``ActionAddress``): imported only when a session starts outside a
    task, so sessions in tasks keep working on a flyte that predates them."""
    try:
        from flyteplugins.union.sandbox import _remote_session  # noqa: PLC0415
    except ImportError as e:
        raise SandboxUsageError(
            "a sandbox session outside a task (from an app or a script) needs a flyte release whose "
            f"flyteidl2 has ActionAddress ({e}); upgrade flyte, or open the session inside a task"
        ) from e
    return _remote_session


async def start(
    spec: SessionSpec = SessionSpec(),
    *,
    name: Optional[str] = None,
    ready_timeout: float = 120.0,
    env_name: str = "",
    disk: Optional[Dict[str, Any]] = None,
) -> Ready:
    """Starts a session and waits for its address: under the running task,
    as its child action, or, outside a task, as a sandbox of its own."""
    env_name = env_name or SESSION_TASK_TYPES[spec.runtime_class]
    tctx = flyte.ctx()
    if not tctx or tctx.task_action is None:
        return await _remote().start_remote(spec, name=name, ready_timeout=ready_timeout, env_name=env_name, disk=disk)
    try:
        from flyte.extend import new_session  # noqa: PLC0415  # ty: ignore[unresolved-import]
    except ImportError as e:
        raise SandboxUsageError("sandbox sessions need a flyte release with flyte.extend.new_session") from e
    if spec.runtime_class == "gvisor" and not _flyteidl_names_gvisor():
        raise SandboxUsageError(
            "a gVisor session inside a task needs a flyte release whose flyteidl2 has WORKER_KIND_GVISOR; "
            "upgrade flyte, use runtime_class='microvm', or open the session outside a task"
        )

    started = time.monotonic()
    sess = await new_session.aio(
        name or "sandbox",
        task=session_task(spec, env_name=env_name, disk=disk, display_name=name or ""),
        ready_timeout=ready_timeout,
        queue=spec.queue or None,
    )
    submitted = time.monotonic()
    try:
        address = await sess.wait.aio()
    except BaseException as e:
        # Submitted, so it may yet start: a session nobody will use is
        # aborted, whether its start failed or its caller stopped waiting.
        try:
            await asyncio.shield(sess.abort.aio("sandbox session did not become ready"))
        except BaseException:
            pass
        if isinstance(e, Exception):
            raise SessionError(f"sandbox session {sess.action_name} failed to start: {e}") from e
        raise
    addressed = time.monotonic()
    url = endpoint(address)
    if url is None:
        await sess.abort.aio("no reachable address")
        raise SessionError(f"sandbox session {sess.action_name} reported no reachable address: {address}")

    async def stop(reason: str = "sandbox session cancelled") -> None:
        await sess.abort.aio(reason)

    async def ended(grace: float = END_GRACE_SECONDS) -> Optional[str]:
        # While the session runs, wait() returns its address at once; once it
        # has ended, every wait() raises why. `grace`: how long to wait for an
        # end to arrive.
        deadline = time.monotonic() + grace
        while True:
            try:
                await sess.wait.aio()
            except Exception as e:
                why = "it was aborted" if type(e).__name__ == "ActionAbortedError" else str(e) or type(e).__name__
                if time.monotonic() - started >= spec.max_duration * 0.98:
                    why += (
                        f" (it reached max_duration={spec.max_duration:g}s, set on SandboxEnvironment"
                        f" {env_name!r}; raise it if the work needs longer)"
                    )
                return why
            if time.monotonic() >= deadline:
                return None
            await asyncio.sleep(0.25)

    return Ready(
        name=sess.action_name or "",
        address=address,
        endpoint=url,
        startup=SessionStartup(submit=submitted - started, ready=addressed - submitted),
        stop=stop,
        ended=ended,
    )
