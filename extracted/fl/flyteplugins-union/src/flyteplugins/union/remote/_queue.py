"""Queue remote object for Union queue management."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import AsyncIterator, Mapping

from flyte._initialize import ensure_client, get_client, get_init_config
from flyte._logging import logger as _logger
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from flyteidl2.common import list_pb2 as _flyteidl2_list_pb2
from flyteidl2.core import tasks_pb2 as _tasks_pb2

from flyteplugins.union.internal.cluster import accelerator_definition_pb2
from flyteplugins.union.internal.common.identifier_pb2 import ClusterPoolIdentifier, QueueIdentifier
from flyteplugins.union.internal.queue import queue_pb2
from flyteplugins.union.internal.queue.queue_connect import QueueServiceClient
from flyteplugins.union.remote._authorship import AuthorshipMixin
from flyteplugins.union.utils._queue import (
    ACCELERATOR_OTHER,
    PRIORITY_VALUES,
    SCHEDULING_UNSPECIFIED,
    SCHEDULING_VALUES,
    STATUS_VALUES,
    canonical_accelerator,
    format_accelerator_selector,
    format_max_accelerators,
    format_max_resources,
    normalize_resource_name,
    parse_accelerator_selector,
)

# Kubernetes quantity grammar (k8s.io/apimachinery resource.ParseQuantity):
# a signed decimal number with an optional binary-SI (Ki..Ei), decimal-SI
# (n u m k M G T P E) or decimal-exponent (e/E<int>) suffix. Whitespace, NaN
# and infinity are not quantities.
_QUANTITY_RE = re.compile(r"^[+-]?(\d+|\d*\.\d+|\d+\.\d*)([eE][+-]?\d+|[KMGTPE]i|[numkMGTPE])?$")


def _validate_priority(value: str) -> str:
    v = value.lower()
    if v not in PRIORITY_VALUES:
        raise ValueError(f"Invalid priority '{value}'. Must be one of: {', '.join(PRIORITY_VALUES)}")
    return v


def _to_priority_enum(value: str) -> queue_pb2.Priority:
    return queue_pb2.Priority.Value(f"PRIORITY_{value.upper()}")


def _from_priority_enum(value: int) -> str:
    return queue_pb2.Priority.Name(value).removeprefix("PRIORITY_").lower()


# QueueSpec.fairness is required on the wire (not 0), but it is not a setting:
# the leasor applies it only to a queue with no scheduling policy. Every queue
# created here has one (QueueSpec.scheduling orders it by enqueue time); the
# default queue and cluster co-named queues are created by the server with
# none, and keep the server's ROUND_ROBIN. New queues are created with this
# value; Queue.update keeps whatever a queue already carries.
_CREATE_FAIRNESS = queue_pb2.FAIRNESS_ALGORITHM_ROUND_ROBIN


def _validate_scheduling(value: str) -> str:
    v = value.lower()
    if v not in SCHEDULING_VALUES:
        raise ValueError(f"Invalid scheduling '{value}'. Must be one of: {', '.join(SCHEDULING_VALUES)}")
    return v


def _to_scheduling_enum(value: str) -> queue_pb2.SchedulingAlgorithm:
    return queue_pb2.SchedulingAlgorithm.Value(f"SCHEDULING_ALGORITHM_{value.upper()}")


def _from_scheduling_enum(value: int) -> str:
    """UNSPECIFIED is a distinct policy in the leasor, not strict_fifo; say so."""
    if value == queue_pb2.SCHEDULING_ALGORITHM_UNSPECIFIED:
        return SCHEDULING_UNSPECIFIED
    return queue_pb2.SchedulingAlgorithm.Name(value).removeprefix("SCHEDULING_ALGORITHM_").lower()


def _validate_state(value: str) -> str:
    v = value.lower()
    if v not in STATUS_VALUES:
        raise ValueError(f"Invalid state '{value}'. Must be one of: {', '.join(STATUS_VALUES)}")
    return v


def _validate_quantity(name: str, value: object) -> str:
    """Check ``value`` is a non-negative Kubernetes quantity and return it as a string."""
    text = str(value)
    m = _QUANTITY_RE.match(text)
    if m is None:
        raise ValueError(
            f"Invalid max_resources {name}: '{text}' is not a Kubernetes quantity (examples: 8, 0.5, 100m, 512Gi, 2Ti)"
        )
    # Like resource.Quantity.Sign(): "-0" is zero, not negative.
    if text.startswith("-") and Decimal(m.group(1)) != 0:
        raise ValueError(f"Invalid max_resources {name}: quantity must not be negative, got '{text}'")
    return text


def max_resources_to_entries(max_resources: Mapping[str, object]) -> list[_tasks_pb2.Resources.ResourceEntry]:
    """Validate a ``{name: quantity}`` mapping and build the proto entries for ``QueueSpec.max_resources``.

    Mirrors the server's rules so a bad cap fails here instead of on the wire:
    names must be one of ``MAX_RESOURCE_NAMES`` (case-insensitive), quantities
    must be non-negative Kubernetes quantities, and no name may appear twice
    (``gpu`` and ``GPU`` are the same name). Only the dimensions named are
    emitted — a dimension that is absent stays *unlimited*, which is not the
    same as an explicit ``0`` (a hard cap forbidding every request on it).
    """
    entries: list[_tasks_pb2.Resources.ResourceEntry] = []
    seen: set[str] = set()
    for raw_name, raw_value in max_resources.items():
        name = normalize_resource_name(raw_name)
        if name in seen:
            raise ValueError(f"Invalid max_resources: '{name}' is named more than once")
        seen.add(name)
        entries.append(
            _tasks_pb2.Resources.ResourceEntry(
                name=_tasks_pb2.Resources.ResourceName.Value(name.upper()),
                value=_validate_quantity(name, raw_value),
            )
        )
    return entries


def entries_to_max_resources(entries) -> dict[str, str]:
    """Inverse of ``max_resources_to_entries``: proto entries to a ``{name: quantity}`` dict."""
    return {_tasks_pb2.Resources.ResourceName.Name(e.name).lower(): e.value for e in entries}


def format_accelerator_request(acc: _tasks_pb2.GPUAccelerator) -> str:
    """Spelling of an in-flight accelerator as the pods asked for it (QueueMetrics.
    in_flight_accelerators): the same as a selector's."""
    return format_accelerator_selector(acc)


def _validate_count(selector: str, value: object) -> int:
    try:
        n = int(str(value))
    except ValueError:
        raise ValueError(f"Invalid max_accelerators {selector}: '{value}' is not a whole number of devices") from None
    if n <= 0:
        raise ValueError(f"Invalid max_accelerators {selector}: count must be a positive number of devices, got {n}")
    return n


def max_accelerators_to_entries(
    max_accelerators: Mapping[str, object],
) -> list[accelerator_definition_pb2.AcceleratorCapacity]:
    """Validate a ``{selector: count}`` mapping and build the ``QueueSpec.max_accelerators`` entries.

    Mirrors the server's rules: every selector must parse, counts are whole
    positive device counts, and two selectors that resolve to the same
    accelerator (``T4`` and ``nvidia-t4``) are an error.
    """
    entries: list[accelerator_definition_pb2.AcceleratorCapacity] = []
    seen: dict[str, str] = {}
    for raw_selector, raw_count in max_accelerators.items():
        acc = parse_accelerator_selector(raw_selector)
        canonical = format_accelerator_selector(acc)
        if canonical in seen:
            raise ValueError(
                f"Invalid max_accelerators: '{raw_selector}' and '{seen[canonical]}' "
                f"name the same accelerator ({canonical})"
            )
        seen[canonical] = str(raw_selector)
        entries.append(
            accelerator_definition_pb2.AcceleratorCapacity(accelerator=acc, count=_validate_count(canonical, raw_count))
        )
    return entries


def entries_to_max_accelerators(entries) -> dict[str, int]:
    """Inverse of ``max_accelerators_to_entries``: entries to ``{canonical selector: count}``."""
    return {format_accelerator_selector(e.accelerator): e.count for e in entries}


def _device_key(device: str) -> str:
    """A device compared by the canonical name it stands for: a request the
    pods made as ``nvidia-tesla-t4`` is the cap's ``nvidia-t4``."""
    return canonical_accelerator(device) or device.lower()


def _selector_covers(cap: _tasks_pb2.GPUAccelerator, request: _tasks_pb2.GPUAccelerator) -> bool:
    """The leasor's rule (AcceleratorSelector.Covers): a cap covers a request of
    the same class and the same device, and the same partition where the cap
    names one. A class-only cap (no device) therefore covers only GPUs requested
    without a device, never a request that names one."""
    if cap.device_class != request.device_class:
        return False
    if not cap.device or not request.device:
        if cap.device or request.device:
            return False
    elif _device_key(cap.device) != _device_key(request.device):
        return False
    cap_partition = cap.partition_size if cap.HasField("partition_size") else ""
    req_partition = request.partition_size if request.HasField("partition_size") else ""
    return not cap_partition or cap_partition == req_partition


def charge_accelerators(
    in_flight: list[accelerator_definition_pb2.AcceleratorCapacity],
    caps: list[accelerator_definition_pb2.AcceleratorCapacity],
) -> dict[str, int]:
    """What the in-flight split charges against each cap, plus ``other`` (devices
    no cap covers). Keys are canonical selectors; zero entries are omitted.
    Mirrors the leasor's queue_in_flight_accelerators gauge: a GPU requested
    without a device is in the split under the class with no device and is
    charged to the class-only cap only; when the scheduler assigned it a device
    it is also in the split under that device, and is charged to that device's
    cap too. ``in_flight_resources`` carries no gpu entry."""
    out: dict[str, int] = {}
    for used in in_flight:
        if used.count <= 0 or not used.HasField("accelerator"):
            continue
        covered = False
        for cap in caps:
            if _selector_covers(cap.accelerator, used.accelerator):
                key = format_accelerator_selector(cap.accelerator)
                out[key] = out.get(key, 0) + used.count
                covered = True
        if not covered:
            # As the leasor's InFlightSeries: a GPU requested without a device
            # that no cap covers is reported under its class (nvidia_gpu), not
            # `other`, which is for devices no cap covers. It may also be in the
            # split under a device the scheduler assigned it.
            key = ACCELERATOR_OTHER
            if not used.accelerator.device and not used.accelerator.partition_size:
                key = format_accelerator_selector(used.accelerator)
            out[key] = out.get(key, 0) + used.count
    return out


def _to_state_enum(value: str) -> queue_pb2.QueueState:
    return queue_pb2.QueueState.Value(f"QUEUE_STATE_{value.upper()}")


def _from_state_enum(value: int) -> str:
    return queue_pb2.QueueState.Name(value).removeprefix("QUEUE_STATE_").lower()


def _format_timestamp(ts) -> str:
    if not ts.seconds and not ts.nanos:
        return ""
    return ts.ToDatetime().isoformat()


def _client() -> QueueServiceClient:
    ensure_client()
    client = get_client()
    return QueueServiceClient(**client.session_config.connect_kwargs())


def _resolve_org(org: str | None) -> str:
    if org:
        return org
    try:
        return get_init_config().org or ""
    except Exception:
        return ""


def _identifier(name: str, *, org: str | None, domain: str, project: str) -> QueueIdentifier:
    return QueueIdentifier(organization=_resolve_org(org), domain=domain, project=project, name=name)


def _watch_request(name: str, queue: queue_pb2.Queue) -> queue_pb2.WatchQueueMetricsRequest:
    # ClusterPoolIdentifier.name has min_len=1 server-side validation; fail with
    # a clear message instead of an opaque validation error.
    pool_name = queue.spec.cluster_pool_name
    if not pool_name:
        raise ValueError(f"Queue '{name}' has no cluster pool assigned; cannot watch metrics.")
    return queue_pb2.WatchQueueMetricsRequest(
        pool_id=ClusterPoolIdentifier(organization=queue.id.organization, name=pool_name),
        queue_names=[name],
    )


# ---------------------------------------------------------------------------
# Queue dataclass
# ---------------------------------------------------------------------------


@dataclass
class Queue(AuthorshipMixin, ToJSONMixin):
    """Represents a Union scheduling queue.

    Example:
        from flyteplugins.union.remote import Queue

        q = Queue.create("my-queue", run_concurrency=100, action_concurrency=1000)

        for q in Queue.listall():
            print(q.name, q.status)

        Queue.drain("my-queue")
    """

    pb2: queue_pb2.Queue

    # -- Identity --------------------------------------------------------

    @property
    def name(self) -> str:
        return self.pb2.id.name

    @property
    def organization(self) -> str:
        return self.pb2.id.organization

    @property
    def domain(self) -> str:
        return self.pb2.id.domain

    @property
    def project(self) -> str:
        return self.pb2.id.project

    # -- Spec ------------------------------------------------------------

    @property
    def run_concurrency(self) -> int:
        return self.pb2.spec.run_concurrency

    @property
    def action_concurrency(self) -> int:
        return self.pb2.spec.action_concurrency

    @property
    def depth(self) -> int:
        return self.pb2.spec.depth

    @property
    def priority(self) -> str:
        return _from_priority_enum(self.pb2.spec.priority)

    @property
    def clusters(self) -> list[str]:
        return list(self.pb2.spec.clusters)

    @property
    def cluster_pool(self) -> str:
        return self.pb2.spec.cluster_pool_name

    @property
    def max_resources(self) -> dict[str, str]:
        """Resource cap on the queue's dispatched, not-yet-completed actions, as ``{name: quantity}``.

        Only the dimensions the cap names are present; an absent dimension is
        unlimited. An empty dict means the queue has no cap at all.
        """
        return entries_to_max_resources(self.pb2.spec.max_resources)

    @property
    def max_accelerators(self) -> dict[str, int]:
        """Per-accelerator caps on the queue's in-flight GPU devices, as ``{selector: count}``.

        Selectors are ``class[/device[/partition]]`` with the device by its
        canonical name (``nvidia_gpu/nvidia-t4``,
        ``nvidia_gpu/nvidia-a100/1g.5gb``); a cap stored under an older
        spelling reads back as its canonical name. ``nvidia_gpu`` alone is the
        cap on GPUs requested without a device. An empty dict means no
        accelerator cap; GPUs are capped only here.
        """
        return entries_to_max_accelerators(self.pb2.spec.max_accelerators)

    @property
    def scheduling(self) -> str:
        """How the queue orders and admits its actions.

        Both policies visit actions in enqueue order; they differ when the head
        of the queue does not fit. ``strict_fifo`` holds the line behind it;
        ``greedy_capacity`` skips it and keeps packing. ``unspecified`` means the
        queue has no policy: the server creates the default queue and a
        cluster's co-named queue that way, and the leasor then orders the queue
        by project round-robin and skips an action that does not fit. Setting
        ``strict_fifo`` or ``greedy_capacity`` on such a queue changes its order.
        """
        return _from_scheduling_enum(self.pb2.spec.scheduling)

    # -- Status ----------------------------------------------------------

    @property
    def status(self) -> str:
        return _from_state_enum(self.pb2.status.state)

    @property
    def cluster_managed(self) -> bool:
        """True for the queue a cluster owns — the co-named one created with it.

        Such a queue's clusters and cluster pool belong to the cluster and cannot
        be changed through ``Queue.update``; move the cluster with
        ``Cluster.update`` instead. Everything else stays editable.
        """
        return self.pb2.status.cluster_managed

    @property
    def state_generation(self) -> int:
        """Server-owned counter of queue *state* changes (spec updates don't touch it).

        State-changing requests carry the generation the caller observed, so a
        delayed request cannot apply to a state the caller never saw. Starts at
        1 on creation; queues created before the counter existed read 0 until
        their first transition.
        """
        return self.pb2.status.state_generation

    @property
    def created_at(self) -> str:
        return _format_timestamp(self.pb2.created_at)

    @property
    def updated_at(self) -> str:
        return _format_timestamp(self.pb2.updated_at)

    @property
    def deleted_at(self) -> str:
        """When the queue was soft-deleted, or "" if it is live."""
        return _format_timestamp(self.pb2.deleted_at)

    @property
    def is_deleted(self) -> bool:
        return self.pb2.HasField("deleted_at")

    # -- Display ---------------------------------------------------------

    def to_dict(self) -> dict:
        d = {
            "name": self.name,
            "status": self.status,
            "priority": self.priority,
            "run_concurrency": self.run_concurrency,
            "action_concurrency": self.action_concurrency,
            "depth": self.depth,
            "clusters": self.clusters,
            # Always present: {} says "no cap" explicitly, which matters because
            # an absent dimension is unlimited rather than zero.
            "max_resources": self.max_resources,
            "max_accelerators": self.max_accelerators,
            "scheduling": self.scheduling,
        }
        if self.cluster_pool:
            d["cluster_pool"] = self.cluster_pool
        # Only shown when set: it is the exception, and an unmanaged queue saying
        # so on every line is noise.
        if self.cluster_managed:
            d["cluster_managed"] = True
        if self.project:
            d["project"] = self.project
        if self.domain:
            d["domain"] = self.domain
        if self.created_at:
            d["created_at"] = self.created_at
        if self.updated_at:
            d["updated_at"] = self.updated_at
        if self.is_deleted:
            d["deleted_at"] = self.deleted_at
        # Only when readable: objects written before authorship was recorded
        # carry none, and an unenriched (subject-only) identity is never shown.
        if self.created_by:
            d["created_by"] = self.created_by
        if self.updated_by:
            d["updated_by"] = self.updated_by
        return d

    def __rich_repr__(self):
        yield "name", self.name
        yield "status", self.status
        yield "priority", self.priority
        yield "run_concurrency", self.run_concurrency
        yield "action_concurrency", self.action_concurrency
        yield "depth", self.depth
        yield "clusters", ", ".join(self.clusters)
        # Always yielded, blank when uncapped — same header reason as cluster_managed.
        yield "max_resources", format_max_resources(self.max_resources)
        yield "max_accelerators", format_max_accelerators(self.max_accelerators)
        yield "scheduling", self.scheduling
        if self.cluster_pool:
            yield "cluster_pool", self.cluster_pool
        # Always yielded, blank when false: the table takes its headers from the
        # first row alone (flyte.cli._common), so a key the first queue does not
        # carry gets no column header at all.
        yield "cluster_managed", True if self.cluster_managed else ""
        if self.project:
            yield "project", self.project
        if self.domain:
            yield "domain", self.domain
        if self.is_deleted:
            yield "deleted_at", self.deleted_at

    # -- CRUD operations -------------------------------------------------

    @syncify
    @classmethod
    async def create(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
        run_concurrency: int,
        action_concurrency: int,
        depth: int = 10000,
        priority: str = "medium",
        clusters: list[str] | None = None,
        cluster_pool: str | None = None,
        max_resources: Mapping[str, object] | None = None,
        max_accelerators: Mapping[str, object] | None = None,
        scheduling: str = "strict_fifo",
    ) -> Queue:
        """Create a new queue.

        ``cluster_pool`` is optional: when unset, the server places the queue in
        the pool named ``default``. Use ``Queue.update`` to move the queue to a
        different pool later — that requires the queue to be drained first.

        ``clusters`` defaults to ``["*"]``, routing to every cluster in the
        assigned pool; the wildcard cannot be mixed with explicit cluster names.

        ``max_resources`` caps the summed resource request of the queue's
        dispatched, not-yet-completed actions, as ``{name: quantity}`` — e.g.
        ``{"cpu": "64", "memory": "512Gi"}``. Names are ``cpu``, ``memory`` and
        ``ephemeral_storage``; values are Kubernetes quantities. A dimension not
        named is unlimited (``0`` is a hard cap, not "unset"); ``None`` or ``{}``
        means no cap. GPUs are not capped here — see ``max_accelerators``.

        ``max_accelerators`` caps the in-flight GPU devices per accelerator type,
        as ``{selector: count}`` — e.g. ``{"H100": 10, "A100/1g.5gb": 1, "nvidia_gpu": 8}``.
        A selector is a task-style device shorthand (``T4``), optionally with a
        partition, or a canonical ``class/device[/partition]``; a type not named
        is unlimited; counts are positive. ``nvidia_gpu`` (or ``gpu``) alone caps
        the GPUs requested without a device: it does not limit requests that
        name one. When a default GPU type is set in Settings, untyped requests
        count as that type instead; when the scheduler assigns an untyped GPU a
        device, it counts against that device's cap too. A class alone is
        accepted for NVIDIA only. ``None`` or ``{}`` means no accelerator cap.
        Enforced with the same ``scheduling`` rule as ``max_resources``.

        ``scheduling`` is what the resource gate does when the action at the head
        of the queue does not fit the remaining capacity: ``strict_fifo`` (the
        default, and what an unset field means) holds the line behind it, while
        ``greedy_capacity`` skips it and keeps packing what does fit.

        A taken name is rejected as already existing — an existing queue, a
        soft-deleted one, or a cluster's co-named implicit queue (see
        ``Cluster.create``). Temporarily, only organization-scoped queues can
        be created: the server rejects an id carrying ``project`` or ``domain``.
        """
        _validate_priority(priority)
        _validate_scheduling(scheduling)
        spec = queue_pb2.QueueSpec(
            run_concurrency=run_concurrency,
            action_concurrency=action_concurrency,
            depth=depth,
            priority=_to_priority_enum(priority),
            fairness=_CREATE_FAIRNESS,
            clusters=clusters if clusters is not None else ["*"],
            cluster_pool_name=cluster_pool or "",
            max_resources=max_resources_to_entries(max_resources or {}),
            max_accelerators=max_accelerators_to_entries(max_accelerators or {}),
            scheduling=_to_scheduling_enum(scheduling),
        )
        request = queue_pb2.CreateQueueRequest(
            id=_identifier(name, org=org, domain=domain, project=project),
            spec=spec,
            state=queue_pb2.QUEUE_STATE_ACTIVE,
        )
        response = await _client().create_queue(request)
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def get(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> Queue:
        """Get a queue by name.

        Soft-deleted queues are returned too, carrying ``deleted_at``, so a
        deleted queue's details stay reachable.
        """
        request = queue_pb2.GetQueueRequest(
            id=_identifier(name, org=org, domain=domain, project=project),
        )
        response = await _client().get_queue(request)
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def update(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
        run_concurrency: int | None = None,
        action_concurrency: int | None = None,
        depth: int | None = None,
        priority: str | None = None,
        clusters: list[str] | None = None,
        cluster_pool: str | None = None,
        max_resources: Mapping[str, object] | None = None,
        max_accelerators: Mapping[str, object] | None = None,
        scheduling: str | None = None,
    ) -> Queue:
        """Update a queue's configuration. Unset fields are read from the current spec.

        ``max_resources`` follows the same rule: ``None`` leaves the current cap
        exactly as it is (an unrelated edit never drops it), a ``{name: quantity}``
        mapping replaces it wholesale, and an empty ``{}`` removes it — the queue
        becomes unlimited again. See ``Queue.create`` for the accepted names and
        values. ``max_accelerators`` follows the same three-way rule (``None``
        keeps, a mapping replaces, ``{}`` clears), independently of
        ``max_resources``. ``scheduling`` behaves like every other field:
        ``None`` keeps the queue's current policy.

        The server requires an explicit cluster pool on every UpdateQueue call and
        rejects requests without one, so the queue's current pool is resent when
        ``cluster_pool`` is not given.

        Passing a different ``cluster_pool`` moves the queue: the target pool must
        already exist, the queue's ``clusters`` must be members of it, and the queue
        must be in the ``drained`` state (see ``Queue.drain``) — the server rejects
        the move otherwise.

        A cluster's co-named implicit queue is the exception: its ``clusters`` and
        ``cluster_pool`` are managed by that cluster and any request changing
        either is rejected — move the cluster with ``Cluster.update`` instead. Its
        other fields (concurrency, depth, priority, caps, scheduling) stay editable.

        A soft-deleted queue cannot be updated at all — undelete it first.
        """
        if priority is not None:
            _validate_priority(priority)
        if scheduling is not None:
            _validate_scheduling(scheduling)
        # Validated before the read so a bad cap fails without a round trip.
        entries = max_resources_to_entries(max_resources) if max_resources is not None else None
        acc_entries = max_accelerators_to_entries(max_accelerators) if max_accelerators is not None else None

        identifier = _identifier(name, org=org, domain=domain, project=project)
        client = _client()
        current = (await client.get_queue(queue_pb2.GetQueueRequest(id=identifier))).queue
        spec = queue_pb2.QueueSpec()
        spec.CopyFrom(current.spec)

        if run_concurrency is not None:
            spec.run_concurrency = run_concurrency
        if action_concurrency is not None:
            spec.action_concurrency = action_concurrency
        if depth is not None:
            spec.depth = depth
        if priority is not None:
            spec.priority = _to_priority_enum(priority)
        if clusters is not None:
            spec.ClearField("clusters")
            spec.clusters.extend(clusters)
        if cluster_pool is not None:
            spec.cluster_pool_name = cluster_pool
        if scheduling is not None:
            spec.scheduling = _to_scheduling_enum(scheduling)
        if entries is not None:
            # A replacement, not a merge: the caller's mapping is the whole cap,
            # so an empty one clears it. CopyFrom above already kept the current
            # cap for the None case.
            spec.ClearField("max_resources")
            spec.max_resources.extend(entries)
        if acc_entries is not None:
            spec.ClearField("max_accelerators")
            spec.max_accelerators.extend(acc_entries)
        if not spec.cluster_pool_name:
            raise ValueError(
                f"Queue '{name}' has no cluster pool set and UpdateQueue requires an explicit one; "
                "pass cluster_pool to select the pool the queue should live in."
            )

        response = await client.update_queue(queue_pb2.UpdateQueueRequest(id=identifier, spec=spec))
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def drain(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> Queue:
        """Begin draining a queue — stops new submissions, lets in-flight work complete.

        Any live queue can be drained, including one referenced as
        ``run.default_queue`` in settings at any scope: a draining or drained
        queue still resolves, and runs that land on a queue that is not
        accepting work are rejected at creation with an actionable error. Only
        deleting such a queue is refused (see ``Queue.delete``). A ``deleting``
        or ``deleted`` queue cannot be drained. Use ``Queue.watch`` to follow
        the drain to completion.
        """
        identifier = _identifier(name, org=org, domain=domain, project=project)
        client = _client()
        current = (await client.get_queue(queue_pb2.GetQueueRequest(id=identifier))).queue
        request = queue_pb2.UpdateQueueStateRequest(
            id=identifier,
            state=queue_pb2.QUEUE_STATE_DRAINING,
            expected_state_generation=current.status.state_generation,
        )
        response = await client.update_queue_state(request)
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def activate(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> Queue:
        """Re-activate a draining or drained queue.

        A ``deleting`` or ``deleted`` queue cannot be activated, and activating
        a cluster-managed queue is rejected while its cluster is ``draining``
        or ``drained`` — the queue follows its cluster.
        """
        identifier = _identifier(name, org=org, domain=domain, project=project)
        client = _client()
        current = (await client.get_queue(queue_pb2.GetQueueRequest(id=identifier))).queue
        request = queue_pb2.UpdateQueueStateRequest(
            id=identifier,
            state=queue_pb2.QUEUE_STATE_ACTIVE,
            expected_state_generation=current.status.state_generation,
        )
        response = await client.update_queue_state(request)
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def delete(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> Queue:
        """Request deletion of a queue. What it does depends on the queue's state:

        - ``drained``: the system has already confirmed the queue holds no
          work, so it is soft-deleted right away and comes back ``deleted``;
        - ``draining``: the queue may still hold work, so it comes back
          ``deleting`` — it stays listed, and the system moves it to
          ``deleted`` once its remaining state is cleaned up. Deletion cannot
          be cancelled; a ``deleted`` queue can be brought back with
          ``Queue.undelete``;
        - ``active``: rejected — a queue that is accepting work must first be
          drained (see ``Queue.drain``), so deleting a serving queue always
          takes two deliberate calls;
        - ``deleting`` or ``deleted``: rejected, the deletion is already under
          way or done.

        A deleted queue disappears from ``Queue.listall`` and is no longer
        scheduled on — ``Queue.get`` still returns it, carrying ``deleted_at`` —
        but it keeps its name reserved: ``Queue.create`` with the same name is
        rejected until the queue is undeleted. Use ``Queue.listall(deleted=True)``
        to find deleted queues and ``Queue.undelete`` to restore one.

        A queue referenced as ``run.default_queue`` in settings at any scope
        cannot be deleted until those settings are updated or unset. The
        reserved ``default`` queue is no exception: it can be drained and
        deleted like any other queue, but while it is deleted, runs that name
        no queue (and have no ``run.default_queue`` setting) are rejected at
        creation.

        Returns the queue as the request left it (``deleted`` or ``deleting``).
        """
        identifier = _identifier(name, org=org, domain=domain, project=project)
        client = _client()
        current = (await client.get_queue(queue_pb2.GetQueueRequest(id=identifier))).queue
        request = queue_pb2.DeleteQueueRequest(
            id=identifier,
            expected_state_generation=current.status.state_generation,
        )
        response = await client.delete_queue(request)
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def undelete(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> Queue:
        """Restore a soft-deleted queue with the spec it had when it was deleted.

        The queue always comes back in the ``drained`` state, whatever state
        its deletion started from — call ``Queue.activate`` to make it accept
        work again. A ``deleting`` queue cannot be undeleted: its deletion has
        to finish first. Undeleting a queue that is not deleted is rejected by
        the server.

        Every cluster the queue routes to must be live and in the queue's pool,
        and the pool itself must be live — a restored queue must never point at
        something that is gone. A cluster's co-named queue therefore cannot be
        undeleted while its cluster is deleted: undelete the *cluster* instead,
        which brings the queue back with it (see ``Cluster.undelete``). While
        the cluster is live, it undeletes like any other queue.
        """
        request = queue_pb2.UndeleteQueueRequest(
            id=_identifier(name, org=org, domain=domain, project=project),
        )
        response = await _client().undelete_queue(request)
        return cls(pb2=response.queue)

    @syncify
    @classmethod
    async def listall(
        cls,
        *,
        org: str | None = None,
        limit: int = 100,
        deleted: bool = False,
        state: str | None = None,
    ) -> AsyncIterator[Queue]:
        """List queues in the organization.

        With ``deleted=True`` the server returns *only* soft-deleted queues (it
        filters on the ``deleted_at`` marker, which live queues never carry) —
        that is how a deleted queue is discovered before ``Queue.undelete``.

        ``state`` ("active", "draining", "drained", "deleting" or "deleted")
        narrows the listing to queues in that state, server-side. A ``deleting``
        queue is still live and listed like any other; a ``deleted`` one shows
        up only under ``deleted=True``.
        """
        client = _client()
        org = _resolve_org(org)
        # Live queues carry no deleted_at, so EXISTS selects exactly the deleted
        # ones; omitting the filter entirely is the server's live-only default.
        filters = []
        if deleted:
            filters.append(_flyteidl2_list_pb2.Filter(function=_flyteidl2_list_pb2.Filter.EXISTS, field="deleted_at"))
        if state is not None:
            # The server filters on the denormalized `state` column, whose values
            # are the QueueState enum names.
            filters.append(
                _flyteidl2_list_pb2.Filter(
                    function=_flyteidl2_list_pb2.Filter.EQUAL,
                    field="state",
                    values=[queue_pb2.QueueState.Name(_to_state_enum(_validate_state(state)))],
                )
            )
        token: str | None = None
        i = 0
        while True:
            request = queue_pb2.ListQueuesRequest(
                organization=org,
                request=_flyteidl2_list_pb2.ListRequest(limit=min(100, limit), token=token, filters=filters),
            )
            response = await client.list_queues(request)
            for q in response.queues:
                i += 1
                if i > limit:
                    return
                yield cls(pb2=q)
            token = response.token
            if not token:
                break

    @syncify
    @classmethod
    async def details(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> dict:
        """Get a single point-in-time metrics snapshot for a queue.

        Reads the first message from the WatchQueueMetrics stream. For continuous
        updates, use ``Queue.watch``. Works for a queue in any state, drained
        included.
        """
        identifier = _identifier(name, org=org, domain=domain, project=project)
        client = _client()
        queue = (await client.get_queue(queue_pb2.GetQueueRequest(id=identifier))).queue
        async for resp in client.watch_queue_metrics(_watch_request(name, queue)):
            for m in resp.metrics:
                if m.id.name == name:
                    return _metrics_dict(m, queue)
            _logger.warning(f"No metrics reported yet for queue '{name}' (it may still be syncing); showing zeros")
            break
        return _metrics_dict(queue_pb2.QueueMetrics(id=identifier), queue)

    @syncify
    @classmethod
    async def watch(
        cls,
        name: str,
        *,
        org: str | None = None,
        domain: str = "",
        project: str = "",
    ) -> AsyncIterator[dict]:
        """Stream real-time queue metrics via gRPC server streaming.

        Yields dicts shaped for the CLI watch UI: the queue's caps merged with
        each ``QueueMetrics`` snapshot pushed by the server. The server controls
        the cadence of updates. Works for a queue in any state — watch a
        draining queue to see its in-flight runs and actions reach zero, and a
        drained one to confirm it is idle before deleting or moving it.
        """
        identifier = _identifier(name, org=org, domain=domain, project=project)
        client = _client()
        queue = (await client.get_queue(queue_pb2.GetQueueRequest(id=identifier))).queue
        async for resp in client.watch_queue_metrics(_watch_request(name, queue)):
            if not resp.metrics:
                _logger.warning(f"No metrics reported yet for queue '{name}' (it may still be syncing)")
            for m in resp.metrics:
                if m.id.name == name:
                    yield _metrics_dict(m, queue)

    @syncify
    @classmethod
    async def watch_pool(
        cls,
        *,
        org: str | None = None,
        pools: list[str] | None = None,
    ) -> AsyncIterator[list[dict]]:
        """Stream metrics for every live queue of the given pools (all pools when unset).

        Yields the latest snapshot of all watched queues whenever any stream
        reports. Pools are discovered from the queue listing; each pool is one
        server stream, merged here.
        """
        org_name = _resolve_org(org)
        if not pools:
            pools = sorted({q.spec.cluster_pool_name for q in await _list_all(org_name) if q.spec.cluster_pool_name})
        if not pools:
            raise ValueError("No queues with a cluster pool found to watch.")
        client = _client()
        latest: dict[str, dict] = {}
        updates: asyncio.Queue = asyncio.Queue()

        async def pump(pool: str):
            req = queue_pb2.WatchQueueMetricsRequest(pool_id=ClusterPoolIdentifier(organization=org_name, name=pool))
            try:
                async for resp in client.watch_queue_metrics(req):
                    for m in resp.metrics:
                        d = _metrics_dict(m)
                        d["pool"] = pool
                        latest[f"{pool}/{d['name']}"] = d
                    await updates.put(pool)
            except Exception as e:  # one pool failing must not end the others
                _logger.warning(f"watch of pool '{pool}' ended: {e}")
            finally:
                await updates.put(None)  # this stream is over, whichever way it ended

        tasks = [asyncio.create_task(pump(p)) for p in pools]
        alive = len(tasks)
        try:
            while alive:
                signal = await updates.get()
                if signal is None:
                    alive -= 1
                    continue
                yield sorted(latest.values(), key=lambda d: (d["pool"], d["name"]))
        finally:
            for t in tasks:
                t.cancel()


async def _list_all(org_name: str) -> list:
    client = _client()
    out, token = [], ""
    while True:
        resp = await client.list_queues(
            queue_pb2.ListQueuesRequest(
                organization=org_name, request=_flyteidl2_list_pb2.ListRequest(limit=100, token=token)
            )
        )
        out.extend(resp.queues)
        token = resp.token
        if not token:
            return out


def _metrics_scheduling(metrics: queue_pb2.QueueMetrics, spec: queue_pb2.QueueSpec | None) -> str:
    """The policy the scheduler reports, else the spec's, else "" (unknown)."""
    if metrics.scheduling:
        return _from_scheduling_enum(metrics.scheduling)
    if spec is not None:
        return _from_scheduling_enum(spec.scheduling)
    return ""


def _metrics_dict(metrics: queue_pb2.QueueMetrics, queue: queue_pb2.Queue | None = None) -> dict:
    """Shape a QueueMetrics (+ its Queue spec when known) into the dict the CLI watch UI expects.

    The resource view comes from the metrics themselves — the scheduler reports the
    cap it applies, the in-flight demand and the head-of-line state — so a pool-wide
    watch needs no per-queue GetQueue. The concurrency limits still come from the
    spec, and read as 0 when it was not fetched.
    """
    spec = queue.spec if queue is not None else None
    head_since = None
    if metrics.HasField("head_blocked_since"):
        head_since = metrics.head_blocked_since.seconds + metrics.head_blocked_since.nanos / 1e9
    return {
        "organization": metrics.id.organization or (queue.id.organization if queue else ""),
        "name": metrics.id.name or (queue.id.name if queue else ""),
        "runs_in_flight": metrics.runs_in_flight,
        "run_concurrency": spec.run_concurrency if spec else 0,
        "actions_in_flight": metrics.actions_in_flight,
        "action_concurrency": spec.action_concurrency if spec else 0,
        "current_depth": metrics.current_depth,
        "depth": spec.depth if spec else 0,
        "observed_at": metrics.observed_at.seconds + metrics.observed_at.nanos / 1e9,
        "in_flight_resources": entries_to_max_resources(metrics.in_flight_resources),
        "max_resources": entries_to_max_resources(metrics.max_resources),
        # The queue's GPU demand by accelerator as the pods asked for it (there
        # is no gpu entry in in_flight_resources), and what that split charges
        # against each of the queue's accelerator caps (plus other), next to
        # the caps the leasor applies.
        "in_flight_accelerators": {
            format_accelerator_request(a.accelerator): a.count
            for a in metrics.in_flight_accelerators
            if a.HasField("accelerator")
        },
        "accelerator_charges": charge_accelerators(
            list(metrics.in_flight_accelerators), list(metrics.max_accelerators)
        ),
        "max_accelerators": entries_to_max_accelerators(metrics.max_accelerators),
        # UNSPECIFIED here means "the server did not report a policy", not
        # "strict_fifo". Reporting a value the server never sent made the
        # watch panel contradict the queue it was watching: a greedy_capacity
        # queue read back as strict_fifo. When the metrics carry no policy,
        # the spec's is used, read the way Queue.scheduling reads it (unset
        # there is a real policy, "unspecified"), so Queue.details and
        # Queue.get agree. Only without a spec (the pool dashboard) is it "".
        "scheduling": _metrics_scheduling(metrics, spec),
        # Whether the policy above came from the scheduler. When it did not, a
        # caller holding a fresher spec than the one passed here (the CLI
        # watch re-fetches the queue on each update) should read the policy
        # from that spec instead.
        "scheduling_reported": bool(metrics.scheduling),
        "head_blocked": metrics.head_blocked,
        "head_blocked_since": head_since,
    }
