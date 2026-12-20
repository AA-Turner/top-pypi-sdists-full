"""SandboxPool remote object: the nodes that run an organization's sandboxes in a cluster pool.

A sandbox pool is the nodes of one runtime (microVM or gVisor) in one cluster pool, with the template
every session disk on them is copied from (an artifact :func:`create_sandbox_template` publishes), how
many sessions a node runs at once and how many nodes it may grow to. ``replicas`` keeps that many nodes
warm with nothing queued, so a session starts without waiting for one.

The sandbox service stores pools with an upsert; ``create`` and ``update`` list them first to refuse an
existing or a missing one. A pool's warm-node status comes from the pool service, best-effort.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, AsyncIterator

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte._initialize import ensure_client, get_client, get_init_config
from flyte._logging import logger as _logger
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from flyteidl2.core import tasks_pb2
from google.protobuf.json_format import MessageToDict

from flyteplugins.union.internal.sandbox.v1 import sandbox_service_pb2 as sb
from flyteplugins.union.internal.sandbox.v1.sandbox_service_connect import SandboxServiceClient
from flyteplugins.union.internal.workflow.v2 import pool_service_pb2 as pb
from flyteplugins.union.internal.workflow.v2.pool_service_connect import PoolServiceClient
from flyteplugins.union.utils._sandbox_pool import DEFAULT_RUNTIME, RUNTIMES

if TYPE_CHECKING:
    import flyte
    from flyte.remote import Run

_KINDS: dict[str, tasks_pb2.WorkerKind] = {
    "microvm": tasks_pb2.WORKER_KIND_MICROVM,
    "gvisor": tasks_pb2.WORKER_KIND_GVISOR,
}
_RUNTIMES_BY_KIND = {kind: runtime for runtime, kind in _KINDS.items()}


class SandboxPoolExistsError(ValueError):
    """``SandboxPool.create``: the cluster pool already has a sandbox pool of that runtime."""


class SandboxPoolNotFoundError(LookupError):
    """``SandboxPool.get``, ``update`` or ``delete``: the cluster pool has no sandbox pool of that runtime."""


def _kind(runtime: str) -> tasks_pb2.WorkerKind:
    try:
        return _KINDS[runtime.lower()]
    except KeyError:
        raise ValueError(f"Invalid runtime {runtime!r}. Must be one of: {', '.join(RUNTIMES)}") from None


def _org() -> str:
    ensure_client()
    org = get_init_config().org
    if not org:
        raise ValueError("no org configured: set org in the flyte config")
    return org


def _sandbox_service() -> SandboxServiceClient:
    return SandboxServiceClient(**get_client().session_config.connect_kwargs())


def _pool_service() -> PoolServiceClient:
    return PoolServiceClient(**get_client().session_config.connect_kwargs())


def template_ref(template: str, *, project: str | None = None, domain: str | None = None) -> sb.SandboxPoolTemplate:
    """``name`` (its latest version) or ``name:version``, in ``project`` and ``domain`` (default: Flyte's)."""
    name, _, version = template.strip().partition(":")
    if not name:
        raise ValueError(f"{template!r} names no template: give name or name:version")
    cfg = get_init_config()
    project = project or cfg.project
    domain = domain or cfg.domain
    if not project or not domain:
        raise ValueError("the template's project and domain are needed: set them in the flyte config or pass them")
    return sb.SandboxPoolTemplate(project=project, domain=domain, name=name, version=version)


def _check(concurrency: int | None, max_replicas: int | None, replicas: int | None) -> None:
    # 0 for concurrency or max_replicas is the platform's default.
    for field, value in (("concurrency", concurrency), ("max_replicas", max_replicas), ("replicas", replicas)):
        if value is not None and value < 0:
            raise ValueError(f"{field} must be 0 or more, got {value}")
    if replicas is not None and max_replicas and replicas > max_replicas:
        raise ValueError(f"replicas ({replicas}) can't be more than max_replicas ({max_replicas})")


async def _pools(org: str) -> list[sb.SandboxPoolInfo]:
    return list((await _sandbox_service().list_sandbox_pools(sb.ListSandboxPoolsRequest(organization=org))).pools)


async def _find(org: str, cluster_pool: str, runtime: str) -> sb.SandboxPoolInfo | None:
    kind = _kind(runtime)
    return next((p for p in await _pools(org) if p.cluster_pool == cluster_pool and p.runtime == kind), None)


async def _prewarms(org: str) -> dict[tuple[str, int], pb.PoolPrewarm]:
    """The org's sandbox prewarms by (cluster pool, runtime). Best-effort: empty, with a warning, if they
    can't be read, so a pool that was set is never reported as failed, and get and list still work."""
    try:
        response = await _pool_service().list_pool_prewarms(pb.ListPoolPrewarmsRequest(organization=org))
    except ConnectError as e:
        _logger.warning(f"Sandbox pools' warm-node status is unavailable: {e.code.name}: {e.message}")
        return {}
    return {(p.cluster_pool, p.pool.sandbox.runtime): p for p in response.prewarms if p.pool.HasField("sandbox")}


def _missing(cluster_pool: str, runtime: str) -> SandboxPoolNotFoundError:
    return SandboxPoolNotFoundError(f"cluster pool '{cluster_pool}' has no {runtime.lower()} sandbox pool")


def reason_text(shortfall: pb.PoolShortfall) -> str:
    """``waiting for node: 3 (Unschedulable)``: one reason a sandbox pool has fewer warm nodes running."""
    try:
        name = pb.PoolShortfallReason.Name(shortfall.reason).removeprefix("POOL_SHORTFALL_REASON_")
    except ValueError:
        name = f"reason {shortfall.reason}"
    text = f"{name.lower().replace('_', ' ')}: {shortfall.replicas}"
    return f"{text} ({shortfall.code})" if shortfall.code else text


@dataclass
class SandboxPool(ToJSONMixin):
    """The nodes of one runtime that run the organization's sandboxes in one cluster pool.

    Managing sandbox pools needs Union admin access to the organization.
    """

    pb2: sb.SandboxPoolInfo
    #: The pool's warm nodes and their status, if any are kept warm and the status could be read.
    prewarm: pb.PoolPrewarm | None = None

    @property
    def organization(self) -> str:
        return self.pb2.organization

    @property
    def cluster_pool(self) -> str:
        return self.pb2.cluster_pool

    @property
    def runtime(self) -> str:
        kind = self.pb2.runtime
        return _RUNTIMES_BY_KIND.get(kind, str(kind))

    @property
    def template_volume(self) -> str:
        """The name of the volume the pool's session disks are copied from (not the artifact's name)."""
        try:
            return json.loads(self.pb2.template).get("name") or ""
        except (ValueError, AttributeError):
            return ""

    @property
    def concurrency(self) -> int:
        """Sessions one node runs at once; 0 for the default."""
        return self.pb2.concurrency

    @property
    def max_replicas(self) -> int:
        """The most nodes the pool runs; 0 for the default."""
        return self.pb2.max_replicas

    @property
    def updated_at(self) -> datetime | None:
        ts = self.pb2.updated_at
        return ts.ToDatetime() if ts.seconds or ts.nanos else None

    @property
    def replicas(self) -> int:
        """Nodes kept warm with nothing queued."""
        return self.prewarm.replicas if self.prewarm is not None else 0

    @property
    def running(self) -> int:
        return self.prewarm.status.running if self.prewarm is not None else 0

    @property
    def starting(self) -> int:
        return self.prewarm.status.starting if self.prewarm is not None else 0

    @property
    def reasons(self) -> list[pb.PoolShortfall]:
        """Why fewer than ``replicas`` warm nodes are running; empty when they all are."""
        return list(self.prewarm.status.reasons) if self.prewarm is not None else []

    def to_dict(self) -> dict:
        d = super().to_dict()
        if self.prewarm is not None:
            d["prewarm"] = MessageToDict(self.prewarm)
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    def __rich_repr__(self):
        yield "cluster pool", self.cluster_pool
        yield "runtime", self.runtime
        yield "template volume", self.template_volume or "—"
        yield "concurrency", self.concurrency or "default"
        yield "max replicas", self.max_replicas or "default"
        yield "replicas", self.replicas
        yield "running", self.running
        yield "starting", self.starting
        yield "reasons", "; ".join(reason_text(r) for r in self.reasons) or "—"

    @classmethod
    async def _upsert(
        cls,
        org: str,
        cluster_pool: str,
        runtime: str,
        template: sb.SandboxPoolTemplate | None,
        concurrency: int,
        max_replicas: int,
        replicas: int | None,
    ) -> SandboxPool:
        request = sb.CreateSandboxPoolRequest(
            organization=org,
            cluster_pool=cluster_pool,
            runtime=_kind(runtime),
            template=template,
            concurrency=concurrency,
            max_replicas=max_replicas,
        )
        if replicas is not None:
            request.replicas = replicas
        pool = (await _sandbox_service().create_sandbox_pool(request)).pool
        prewarm = (await _prewarms(org)).get((pool.cluster_pool, pool.runtime))
        return cls(pb2=pool, prewarm=prewarm)

    @syncify
    @classmethod
    async def create(
        cls,
        cluster_pool: str,
        *,
        template: str,
        runtime: str = DEFAULT_RUNTIME,
        concurrency: int | None = None,
        max_replicas: int | None = None,
        replicas: int | None = None,
        project: str | None = None,
        domain: str | None = None,
    ) -> SandboxPool:
        """Run the organization's ``runtime`` sandboxes in ``cluster_pool``.

        Args:
            cluster_pool: The cluster pool whose clusters run the pool's nodes. It needs an active queue.
            template: The template session disks are copied from, ``name`` (its latest version) or
                ``name:version``: an artifact :func:`create_sandbox_template` published.
            runtime: ``microvm`` (default) or ``gvisor``.
            concurrency: Sessions one node runs at once. Default: the platform's.
            max_replicas: The most nodes the pool runs. Default: the platform's.
            replicas: Nodes to keep warm with nothing queued. Default: none.
            project: The template's project. Default: the one Flyte was initialized with.
            domain: The template's domain. Default: the one Flyte was initialized with.

        Raises:
            SandboxPoolExistsError: The cluster pool already has a sandbox pool of this runtime; change
                it with :meth:`update`.
        """
        _check(concurrency, max_replicas, replicas)
        org = _org()
        ref = template_ref(template, project=project, domain=domain)
        if await _find(org, cluster_pool, runtime) is not None:
            raise SandboxPoolExistsError(f"cluster pool '{cluster_pool}' already has a {runtime.lower()} sandbox pool")
        return await cls._upsert(org, cluster_pool, runtime, ref, concurrency or 0, max_replicas or 0, replicas)

    @syncify
    @classmethod
    async def update(
        cls,
        cluster_pool: str,
        *,
        template: str | None = None,
        runtime: str = DEFAULT_RUNTIME,
        concurrency: int | None = None,
        max_replicas: int | None = None,
        replicas: int | None = None,
        project: str | None = None,
        domain: str | None = None,
    ) -> SandboxPool:
        """Change a sandbox pool. ``concurrency``, ``max_replicas`` and ``replicas`` not passed keep their
        current values (``replicas=0`` keeps no nodes warm).

        ``template`` moves the pool to a template (``name`` for its latest version); without it the pool
        keeps its template. Either way the pool's nodes move to the platform's current node version.

        Raises:
            SandboxPoolNotFoundError: The cluster pool has no sandbox pool of this runtime.
        """
        _check(concurrency, max_replicas, replicas)
        org = _org()
        ref = template_ref(template, project=project, domain=domain) if template else None
        current = await _find(org, cluster_pool, runtime)
        if current is None:
            raise _missing(cluster_pool, runtime)
        # max_replicas=0 is the platform's default, which only the server knows: not checked here.
        cap = current.max_replicas if max_replicas is None else max_replicas
        if replicas is not None and cap and replicas > cap:
            raise ValueError(f"replicas ({replicas}) can't be more than the pool's max_replicas ({cap})")
        # Not passed: the current values, so an update never resets a customized pool (which rolls its nodes).
        return await cls._upsert(
            org,
            cluster_pool,
            runtime,
            ref,
            current.concurrency if concurrency is None else concurrency,
            current.max_replicas if max_replicas is None else max_replicas,
            replicas,
        )

    @syncify
    @classmethod
    async def get(cls, cluster_pool: str, *, runtime: str = DEFAULT_RUNTIME) -> SandboxPool:
        """The sandbox pool of ``runtime`` in ``cluster_pool``.

        Raises:
            SandboxPoolNotFoundError: The cluster pool has no sandbox pool of this runtime.
        """
        org = _org()
        pool = await _find(org, cluster_pool, runtime)
        if pool is None:
            raise _missing(cluster_pool, runtime)
        return cls(pb2=pool, prewarm=(await _prewarms(org)).get((pool.cluster_pool, pool.runtime)))

    @syncify
    @classmethod
    async def listall(cls, *, runtime: str | None = None) -> AsyncIterator[SandboxPool]:
        """The organization's sandbox pools, only those of ``runtime`` if given."""
        kind = _kind(runtime) if runtime else None
        org = _org()
        pools = [p for p in await _pools(org) if kind is None or p.runtime == kind]
        prewarms = await _prewarms(org) if pools else {}
        for pool in pools:
            yield cls(pb2=pool, prewarm=prewarms.get((pool.cluster_pool, pool.runtime)))

    @syncify
    @classmethod
    async def delete(cls, cluster_pool: str, *, runtime: str = DEFAULT_RUNTIME) -> None:
        """Delete the sandbox pool of ``runtime`` in ``cluster_pool``: its nodes drain once idle.

        Raises:
            SandboxPoolNotFoundError: The cluster pool has no sandbox pool of this runtime.
        """
        org = _org()
        if await _find(org, cluster_pool, runtime) is None:
            raise _missing(cluster_pool, runtime)
        request = sb.DeleteSandboxPoolRequest(organization=org, cluster_pool=cluster_pool, runtime=_kind(runtime))
        try:
            await _sandbox_service().delete_sandbox_pool(request)
        except ConnectError as e:
            if e.code == Code.NOT_FOUND:
                raise _missing(cluster_pool, runtime) from e
            raise


def _template_task(image: str | flyte.Image | None):
    """The template task, on ``image`` if given; else on a build of this checkout when this is not a release."""
    from flyteplugins.union.remote import _sandbox_template as t

    if image is None and not t.is_release(t._plugin_version()):
        from flyteplugins.union.io import with_local_flyteplugins

        image = with_local_flyteplugins(t.default_image())
    if image is None:
        return t.make_sandbox_template
    env = t.env.clone_with(name=t.env.name, image=image)
    return env.task(cache=t.make_sandbox_template.cache)(t.make_sandbox_template.func)


@syncify
async def start_sandbox_template(
    cluster_pool: str,
    *,
    project: str | None = None,
    domain: str | None = None,
    image: str | flyte.Image | None = None,
    queue: str | None = None,
    force: bool = False,
) -> Run:
    """Start the run that makes ``cluster_pool``'s template; :func:`create_sandbox_template` waits for it."""
    import flyte

    from flyteplugins.union.remote import _sandbox_template as t

    if not cluster_pool:
        raise ValueError("a cluster pool is needed")
    ensure_client()
    cfg = get_init_config()
    queue = await _queue_in(cluster_pool, queue, project or cfg.project or "", domain or cfg.domain or "")
    task = _template_task(image)
    version = f"{t._plugin_version() or 'local'}-v{t.TEMPLATE_FORMAT_VERSION}".replace("+", "-")
    # Cached per project and domain: the template is an artifact of the project it was made in.
    runner = flyte.with_runcontext(
        project=project,
        domain=domain,
        copy_style="none",
        version=version,
        cache_lookup_scope="project-domain",
        # Make it again rather than return the cached one, e.g. after the artifact was deleted.
        overwrite_cache=force,
        # The run's storage, and so the template's, is its cluster's: run it in the cluster pool.
        queue=queue,
    )
    # The task is found in its container by its module, named from the root directory: the directory
    # holding the flyteplugins package names it flyteplugins.union..., as installed, from a checkout too.
    with _root_dir(t.package_root()):
        return await runner.run.aio(task, cluster_pool=cluster_pool)


async def _queue_in(cluster_pool: str, queue: str | None, project: str, domain: str) -> str:
    """``queue`` if it is in ``cluster_pool``, else an active queue there the project and domain can use."""
    from flyteplugins.union.remote._queue import Queue

    def usable(q: Queue) -> bool:
        return q.cluster_pool == cluster_pool and q.project in ("", project) and q.domain in ("", domain)

    queues = [q async for q in Queue.listall.aio(state="active", limit=1000)]
    if queue:
        # Projects may each have a queue of the same name: any usable one will do.
        if not any(q.name == queue and usable(q) for q in queues):
            raise ValueError(f"queue '{queue}' is not an active queue of cluster pool '{cluster_pool}'")
        return queue
    # The project's own queues first, then the org's.
    candidates = sorted((q for q in queues if usable(q)), key=lambda q: (q.project == "", q.domain == "", q.name))
    if not candidates:
        raise ValueError(f"cluster pool '{cluster_pool}' has no active queue for {project}/{domain}: create one")
    return candidates[0].name


@contextlib.contextmanager
def _root_dir(root: Path):
    """Flyte's configuration with ``root_dir`` = ``root``, for this context only."""
    try:
        from flyte._initialize import init_config_context
    except ImportError:  # an older flyte: tasks are named from its root directory, as it is
        yield
        return
    with init_config_context(get_init_config().replace(root_dir=root)):
        yield


def _transient(e: Exception) -> bool:
    """An error reading a finished run's outputs that a moment fixes: they are not recorded yet."""
    if isinstance(e, ConnectError):
        return e.code in (Code.NOT_FOUND, Code.UNAVAILABLE, Code.DEADLINE_EXCEEDED)
    return isinstance(e, RuntimeError) and "not in a terminal state" in str(e)


@syncify
async def run_output(run: Run) -> str:
    """The template reference a finished template run returned. Outputs can lag the phase a moment."""
    for attempt in range(10):
        try:
            return str((await run.outputs.aio())[0])
        except Exception as e:
            if attempt == 9 or not _transient(e):
                raise
            await asyncio.sleep(1.5)
    raise AssertionError("unreachable")


class SandboxTemplateMissingError(LookupError):
    """The template run returned a cached template whose artifact no longer exists: make it with ``force``."""


@syncify
async def check_published(ref: str, *, project: str | None = None, domain: str | None = None) -> None:
    """Raise :class:`SandboxTemplateMissingError` if the artifact ``ref`` (``name:version``) is not found.

    A cached template run returns the reference it published once, even if the artifact was deleted
    since. Only a definite not-found fails: any other error reading it is logged and passed over.
    """
    from flyte.remote import Artifact

    name, _, version = ref.partition(":")
    try:
        await Artifact.get.aio(name, version=version or "latest", project=project, domain=domain)
    except ConnectError as e:
        if e.code != Code.NOT_FOUND:
            _logger.warning(f"Could not check sandbox template {ref}: {e.code.name}: {e.message}")
            return
        raise SandboxTemplateMissingError(
            f"sandbox template {ref} was returned from the cache but its artifact no longer exists: "
            "make it again with force (flyte create sandbox-template --force)"
        ) from e


@syncify
async def create_sandbox_template(
    cluster_pool: str,
    *,
    project: str | None = None,
    domain: str | None = None,
    image: str | flyte.Image | None = None,
    queue: str | None = None,
    force: bool = False,
) -> str:
    """Make the template a sandbox pool in ``cluster_pool`` copies session disks from, and publish it.

    Runs a task in ``project`` and ``domain`` (default: Flyte's) that makes an empty disk in the run's
    storage and publishes it as the artifact ``sandbox-template-<cluster_pool>``. The task is cached, so
    asking again returns the template already made. Pass the returned reference, or the artifact's name,
    as a sandbox pool's ``template``. ``image`` replaces the task's container image (it needs FUSE,
    ``mkfs.ext4`` and this plugin). The task runs in the cluster pool, on ``queue`` if given (one of the
    pool's), else on an active queue of the pool the project and domain can use.

    ``force`` makes a new template instead of returning the cached one. A cached template whose artifact
    was deleted raises :class:`SandboxTemplateMissingError`; one whose data was removed from storage (by a
    bucket lifecycle rule, say) is not noticed. ``force=True`` rebuilds it in either case.

    Returns:
        The template's artifact, ``name:version``.
    """
    run = await start_sandbox_template.aio(
        cluster_pool, project=project, domain=domain, image=image, queue=queue, force=force
    )
    await run.wait.aio(quiet=True)
    if run.phase not in ("succeeded", "recovered"):
        raise RuntimeError(f"run {run.name}, which makes the sandbox template, ended {run.phase}: {run.url}")
    ref = await run_output.aio(run)
    await check_published.aio(ref, project=project, domain=domain)
    return ref
