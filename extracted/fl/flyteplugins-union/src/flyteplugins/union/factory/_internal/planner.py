"""Planning: turn a request into an instance DAG.

An *instance* is one artifact at one set of partition values. The planner expands the
target selector, walks builds backwards through their input mappings, and
returns the instances in an order the driver can execute. It is pure: the only outside
knowledge it needs is which partitions of ``all(dim)`` sources exist, supplied by a
callable, so it is unit-testable with a fake registry.

Freshness is not decided here. Reuse is a task-cache hit at execution time. The plan
records, per instance, whether it is a source, and (when asked) whether a published
version already exists, which is what ``--plan`` prints.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence

from flyteplugins.union.factory._internal.graph import Graph
from flyteplugins.union.factory._internal.handle import ArtifactHandle, Query
from flyteplugins.union.factory._internal.partitions import (
    expand_selector,
    format_value,
    partition_key,
    product,
    window_values,
)

#: Given (artifact name, fixed dims) return the observed values of ``dim``.
ObservedValues = Callable[[str, Mapping[str, str], str], Sequence[str]]

#: A request value meaning "every partition the registry knows for this dimension".
EVERY = "*"


@dataclass
class Instance:
    artifact: str
    values: Dict[str, str]  # dim -> canonical value
    key: str
    source: bool = False
    edge: Optional[str] = None  # id of the build that makes it
    task: str = ""  # that build's task name
    slot: int = 0  # which of the task's outputs this artifact is
    #: param -> list of upstream instance ids (single-element for identity/select)
    inputs: Dict[str, List[str]] = field(default_factory=dict)
    is_list_input: Dict[str, bool] = field(default_factory=dict)
    #: filled during execution / plan_only probing
    state: str = "pending"  # source | pending | reused | built | failed | blocked | existing | missing
    reason: str = ""
    version: str = ""
    action: str = ""
    run: str = ""

    @property
    def id(self) -> str:
        return f"{self.artifact}[{self.key}]"

    def to_dict(self) -> Dict[str, object]:
        return {
            "artifact": self.artifact,
            "values": dict(self.values),
            "key": self.key,
            "source": self.source,
            "edge": self.edge or "",
            "task": self.task,
            "slot": self.slot,
            "inputs": {k: list(v) for k, v in self.inputs.items()},
            "state": self.state,
            "reason": self.reason,
            "version": self.version,
            "action": self.action,
            "run": self.run,
        }


@dataclass
class Plan:
    graph: Graph
    target: str
    selector: Dict[str, List[str]]
    instances: Dict[str, Instance]  # id -> instance
    order: List[str]  # node names, topological, restricted to nodes with instances

    def by_node(self, node: str) -> List[Instance]:
        return [i for i in self.instances.values() if i.artifact == node]

    def counts(self) -> Dict[str, Dict[str, int]]:
        out: Dict[str, Dict[str, int]] = {}
        for i in self.instances.values():
            out.setdefault(i.artifact, {})
            out[i.artifact][i.state] = out[i.artifact].get(i.state, 0) + 1
        return out

    def to_dict(self) -> Dict[str, object]:
        return {
            "target": self.target,
            "selector": {k: list(v) for k, v in self.selector.items()},
            "order": list(self.order),
            "counts": self.counts(),
            "instances": [self.instances[i].to_dict() for i in self._ordered_ids()],
        }

    def _ordered_ids(self) -> List[str]:
        rank = {n: i for i, n in enumerate(self.order)}
        return sorted(self.instances, key=lambda i: (rank.get(self.instances[i].artifact, 99), i))


def expand_target(handle: ArtifactHandle, partitions: Mapping[str, object]) -> Dict[str, List[str]]:
    """Per-dimension canonical values for the request. Every dimension must be selected."""
    missing = [d for d in handle.dims if d not in partitions]
    if missing:
        raise ValueError(f"{handle.name} needs a value or range for partition dimension(s) {missing}")
    extra = [d for d in partitions if d not in handle.partitions]
    if extra:
        raise ValueError(f"{handle.name} has no partition dimension(s) {extra}; declared: {handle.dims}")
    return {d: expand_selector(handle.partitions[d], partitions[d]) for d in handle.dims}


def upstream_values(
    consumer: ArtifactHandle,
    consumer_values: Mapping[str, str],
    query: Query,
    observed: ObservedValues,
    named: Optional[Mapping[str, List[str]]] = None,
    explain: Optional[Callable[[str, Mapping[str, str], str], str]] = None,
) -> List[Dict[str, str]]:
    """Apply a mapping: which upstream partitions does one consumer instance depend on.

    ``named`` holds values the request gave for dimensions the target does not have, such as
    ``region=us,eu`` when asking for a report keyed by date. They win over what the registry has.
    """
    up = query.handle
    named = named or {}

    def enumerate_dim(dim: str, fixed_now: Mapping[str, str]) -> List[str]:
        return list(named[dim]) if named.get(dim) else list(observed(up.name, fixed_now, dim))

    # Shared dimensions map by identity; pinned ones are fixed; others are enumerated.
    fixed: Dict[str, str] = {}
    for d in up.dims:
        if d in query.pinned:
            # Pinned at authoring, before the handle's types were known; canonicalise now.
            fixed[d] = format_value(up.partitions[d], query.pinned[d])
        elif d in consumer_values and d != query.dim:
            fixed[d] = consumer_values[d]
    per_dim: Dict[str, List[str]] = {d: [fixed[d]] for d in fixed}

    if query.kind == "window":
        assert query.dim is not None and query.window is not None
        if query.dim not in consumer_values:
            raise ValueError(
                f"window on {up.name}.{query.dim} needs the consumer {consumer.name} to share that dimension"
            )
        per_dim[query.dim] = window_values(up.partitions[query.dim], consumer_values[query.dim], query.window)
    elif query.kind == "all":
        assert query.dim is not None
        per_dim[query.dim] = enumerate_dim(query.dim, fixed)
        if not per_dim[query.dim]:
            why = explain(up.name, fixed, query.dim) if explain else ""
            raise ValueError(
                f"{consumer.name} reads every {query.dim!r} of {up.name}, but no {query.dim!r} is known"
                f"{_where(fixed)}. {why}"
                f"Name the values in the request, e.g. --partition {query.dim}=a,b."
            )

    # A dimension the consumer neither shares, pins, nor collapses is enumerated from the registry.
    for d in up.dims:
        if d in per_dim:
            continue
        vals = enumerate_dim(d, fixed)
        if not vals:
            raise ValueError(
                f"{consumer.name} depends on {up.name} but does not share dimension {d!r}, "
                f"and no partitions of {up.name} were observed to enumerate it"
            )
        per_dim[d] = vals
    return product({d: per_dim[d] for d in up.dims})


def _where(fixed: Mapping[str, str]) -> str:
    return " for " + ", ".join(f"{k}={v}" for k, v in fixed.items()) if fixed else ""


def split_request(graph: Graph, handle: ArtifactHandle, partitions: Mapping[str, object]):
    """Separate the target's own dimensions from values named for upstream-only dimensions."""
    own = {d: v for d, v in partitions.items() if d in handle.partitions}
    named: Dict[str, List[str]] = {}
    for d, v in partitions.items():
        if d in handle.partitions:
            continue
        carrier = next((n for n in graph.nodes.values() if d in n.partitions), None)
        if carrier is None:
            raise ValueError(
                f"{d!r} is not a partition dimension of {handle.name} or of anything in factory {graph.name}; "
                f"{handle.name} has {handle.dims}"
            )
        # ``*`` stays the enumerate signal; build_plan drops it so the registry decides the values.
        named[d] = [EVERY] if v == EVERY else expand_selector(carrier.partitions[d], v)
    return own, named


def resolve_every(
    graph: Graph,
    handle: ArtifactHandle,
    own: Mapping[str, object],
    observed: ObservedValues,
    explain: Callable[[str, Mapping[str, str], str], str],
) -> Dict[str, object]:
    """Replace ``*`` with the values the registry holds, found through the target's sources."""
    out: Dict[str, object] = {}
    # Only a dimension the request pins to exactly one value scopes the lookup. A range or a
    # list ("2026-08-08..2026-08-11", "us,eu") spans many partitions, so the values of the
    # starred dimension are taken across all of them.
    fixed: Dict[str, str] = {}
    for d, v in own.items():
        if v == EVERY:
            continue
        expanded = expand_selector(handle.partitions[d], v)
        if len(expanded) == 1:
            fixed[d] = expanded[0]
    for d, v in own.items():
        if v != EVERY:
            out[d] = v
            continue
        values = list(observed(handle.name, {k: x for k, x in fixed.items() if k != d}, d))
        if not values:
            raise ValueError(
                f"{handle.name}: nothing is known for {d!r}, so * cannot be expanded. * takes the values "
                f"the registry has for {d!r} among the other pinned dimensions, and failing that every value "
                f"{d!r} has ever had along the producer chain; it found none. "
                f"{explain(handle.name, {}, d)}Give values instead, e.g. --partition {d}=a,b."
            )
        out[d] = values
    return out


def source_explainer(graph: Graph) -> Callable[[str, Mapping[str, str], str], str]:
    """Say which source would have supplied a dimension's values, so the fix is obvious."""

    def explain(name: str, fixed: Mapping[str, str], dim: str, _seen: frozenset = frozenset()) -> str:
        if name in _seen:
            return ""
        node = graph.nodes.get(name)
        build = graph.producer_of(name)
        if node is not None and (node.source or build is None):
            return f"The source {name} has no partitions{_where(fixed)}; publish them first. "
        if build is None:
            return ""
        for q in build.artifact_inputs.values():
            up = q.handle
            if dim not in up.partitions or q.dim == dim or dim in q.pinned:
                continue
            up_fixed = {d: v for d, v in fixed.items() if d in up.partitions and d != dim}
            found = explain(up.name, up_fixed, dim, _seen | {name})
            if found:
                return found
        return ""

    return explain


def with_upstream_fallback(graph: Graph, observed: ObservedValues) -> ObservedValues:
    """Enumerate a dimension from the node and everything upstream of it.

    ``events.all("region")`` must see every region ``events`` can have, not only the ones built so
    far: ``events`` gets ``region`` by identity from ``raw_events``, so a region that ingestion
    added yesterday is known there before any ``events`` for it exists. This follows producer
    edges through identity-mapped inputs that share the dimension and unions what each node has.
    """

    def walk(name: str, fixed: Mapping[str, str], dim: str, _seen: frozenset = frozenset()) -> Sequence[str]:
        if name in _seen:
            return []
        # Ordered union: the node's own values first, then anything upstream adds.
        vals: Dict[str, None] = dict.fromkeys(observed(name, fixed, dim))
        edge = graph.producer_of(name)
        if edge is not None:
            for q in edge.artifact_inputs.values():
                up = q.handle
                if dim not in up.partitions or q.dim == dim or dim in q.pinned:
                    continue
                up_fixed = {d: v for d, v in fixed.items() if d in up.partitions and d != dim}
                vals.update(dict.fromkeys(walk(up.name, up_fixed, dim, _seen | {name})))
        return list(vals)

    def enumerate_dim(name: str, fixed: Mapping[str, str], dim: str) -> Sequence[str]:
        vals = list(walk(name, fixed, dim))
        if vals or not fixed:
            return vals
        # Nothing for these exact values of the other dimensions, which is the normal case
        # when planning a partition that has not been built yet: fall back to every value the
        # dimension has ever had, anywhere along the producer chain.
        return list(walk(name, {}, dim))

    return enumerate_dim


def build_plan(
    graph: Graph,
    target: str,
    partitions: Mapping[str, object],
    observed: ObservedValues,
    downstream: bool = False,
) -> Plan:
    """Expand the request and walk the graph backwards (and forwards with ``downstream``)."""
    if target not in graph.nodes:
        raise ValueError(f"{target} is not a node of factory {graph.name}; nodes: {list(graph.nodes)}")
    handle = graph.nodes[target]
    own, named = split_request(graph, handle, partitions)
    observed = with_upstream_fallback(graph, observed)
    explain = source_explainer(graph)
    own = resolve_every(graph, handle, own, observed, explain)
    named = {d: v for d, v in named.items() if v != [EVERY]}
    selector = expand_target(handle, own)
    instances: Dict[str, Instance] = {}

    def ensure(artifact: str, values: Mapping[str, str]) -> Instance:
        h = graph.nodes[artifact]
        vals = {d: values[d] for d in h.dims}
        key = partition_key(vals, h.dims)
        iid = f"{artifact}[{key}]"
        if iid in instances:
            return instances[iid]
        inst = Instance(artifact=artifact, values=vals, key=key, source=h.source)
        instances[iid] = inst
        edge = graph.producer_of(artifact)
        if h.source or edge is None:
            inst.state = "source"
            return inst
        inst.edge = edge.id
        inst.task = edge.task.name
        inst.slot = edge.slot_of(artifact)
        for param, q in edge.artifact_inputs.items():
            ups = upstream_values(h, vals, q, observed, named, explain)
            inst.inputs[param] = [ensure(q.handle.name, uv).id for uv in ups]
            inst.is_list_input[param] = q.is_list
        # One task call makes every named output, so the siblings are planned for the same partition.
        for sibling in edge.artifacts:
            if sibling != artifact:
                ensure(sibling, vals)
        return inst

    for values in product(selector):
        ensure(target, values)

    if downstream:
        _add_downstream(graph, target, selector, instances, ensure, observed)

    present = {i.artifact for i in instances.values()}
    order = [n for n in graph.topological_nodes() if n in present]
    return Plan(graph=graph, target=target, selector=selector, instances=instances, order=order)


def _add_downstream(graph: Graph, target: str, selector, instances, ensure, observed) -> None:
    """Forward walk: consumers whose instances overlap the target's partitions, by identity on shared dims."""
    frontier = [target]
    seen = set()
    while frontier:
        art = frontier.pop()
        if art in seen:
            continue
        seen.add(art)
        for edge in graph.consumers_of(art):
            down = graph.nodes[edge.id]
            shared = [d for d in down.dims if d in graph.nodes[art].dims]
            per_dim: Dict[str, List[str]] = {}
            for d in down.dims:
                if d in shared:
                    per_dim[d] = sorted({i.values[d] for i in instances.values() if i.artifact == art})
                else:
                    per_dim[d] = list(observed(down.name, {}, d)) or []
            if any(not v for v in per_dim.values()):
                continue
            for values in product({d: per_dim[d] for d in down.dims}):
                ensure(down.name, values)  # plans the build's other outputs too
            frontier.extend(edge.artifacts)


def upstream_ids(inst: Instance) -> Iterable[str]:
    for ids in inst.inputs.values():
        yield from ids
