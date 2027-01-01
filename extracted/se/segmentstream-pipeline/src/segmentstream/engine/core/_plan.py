"""Planner: a graph and a selection to a step DAG, chunked per asset by its backfill policy."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import cached_property
from typing import Protocol

from segmentstream.engine.core._graph import Asset, Graph
from segmentstream.engine.core._retry import RetryPolicy

# A Vercel Workflow run allows 10,000 steps; the run workflow spends a few per engine step
# (start, finish, a retry sleep), so a plan is capped well below that and split otherwise.
MAX_STEPS_PER_RUN = 2_000


class PlanError(ValueError):
    """Why a plan could not be built; ``code`` is stable, ``message`` is for people."""

    def __init__(
        self, code: str, message: str, *, asset: str | None = None, keys: tuple[str, ...] = ()
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.asset = asset
        self.keys = keys


@dataclass(frozen=True, slots=True)
class Selection:
    """Executable assets to materialize, with an inclusive date range for daily ones."""

    assets: tuple[str, ...]
    start: date | None = None
    end: date | None = None
    checks: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.assets, tuple) or not all(isinstance(a, str) for a in self.assets):
            raise ValueError("assets must be a tuple of asset keys.")
        for value in (self.start, self.end):
            if value is not None and type(value) is not date:
                raise ValueError("start and end must be dates.")
        if (self.start is None) != (self.end is None):
            raise ValueError("start and end must be given together.")
        if self.start is not None and self.end is not None and self.end < self.start:
            raise ValueError("end must not be before start.")


class MaterializationIndex(Protocol):
    """What the warehouse already holds, for upstream assets the selection does not run."""

    def has_table(self, asset: str) -> bool: ...

    def has_partition(self, asset: str, key: str) -> bool: ...


@dataclass(frozen=True)
class DictIndex:
    """An in-memory index: unpartitioned tables, and partition keys per daily asset."""

    tables: frozenset[str] = frozenset()
    partitions: Mapping[str, frozenset[str]] = field(default_factory=dict)

    def has_table(self, asset: str) -> bool:
        return asset in self.tables or bool(self.partitions.get(asset))

    def has_partition(self, asset: str, key: str) -> bool:
        return key in self.partitions.get(asset, frozenset())


EMPTY_INDEX = DictIndex()


@dataclass(frozen=True, slots=True)
class PlanStep:
    """One asset for one chunk of partition keys, or one check of such a step."""

    id: str
    asset: str
    keys: tuple[str, ...] = ()
    check: str | None = None
    retry: RetryPolicy = RetryPolicy()
    pool: str | None = None

    def to_dict(self) -> dict[str, object]:
        value: dict[str, object] = {
            "id": self.id,
            "asset": self.asset,
            "keys": list(self.keys),
            "retry": self.retry.to_dict(),
        }
        if self.check is not None:
            value["check"] = self.check
        if self.pool is not None:
            value["pool"] = self.pool
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> PlanStep:
        keys = value.get("keys", [])
        check = value.get("check")
        pool = value.get("pool")
        retry = value.get("retry", {})
        if (
            not isinstance(keys, list)
            or not all(isinstance(key, str) for key in keys)
            or (check is not None and not isinstance(check, str))
            or (pool is not None and not isinstance(pool, str))
            or not isinstance(retry, Mapping)
        ):
            raise ValueError("Invalid plan step.")
        return cls(
            _string(value.get("id")),
            _string(value.get("asset")),
            tuple(keys),
            check,
            RetryPolicy.from_dict(retry),
            pool,
        )


@dataclass(frozen=True, slots=True, order=True)
class Edge:
    """Asset ``dst`` runs after every step of asset ``src`` succeeded.

    With ``allow_failure``, after every step of ``src`` ended in the run instead, however it
    ended: ``dst`` declared ``s.AllowFailure`` on ``src`` and reads what ``src`` last stored.
    """

    src: str
    dst: str
    allow_failure: bool = False

    def to_dict(self) -> dict[str, object]:
        # Written only when set, so every plan recorded before it reads the same.
        return {
            "src": self.src,
            "dst": self.dst,
            **({"allowFailure": True} if self.allow_failure else {}),
        }


@dataclass(frozen=True)
class Plan:
    """A DAG of assets whose nodes hold the steps of their partition chunks.

    ``steps`` are sorted by id; ``edges`` connect assets, sorted by ``(src, dst)``. Ordering is
    per asset: a step of ``dst`` is ready once every step of each upstream asset succeeded, or,
    over an edge that allows failure, ended in the run, so partitioning stays inside the node.
    A check step follows the chunk step it checks.
    """

    steps: tuple[PlanStep, ...]
    edges: tuple[Edge, ...]

    def step(self, step_id: str) -> PlanStep | None:
        return self._index.steps.get(step_id)

    def upstream(self, step_id: str) -> tuple[str, ...]:
        """Step ids that must succeed before ``step_id`` may start, sorted."""
        step = self.step(step_id)
        if step is None:
            return ()
        if step.check is not None:
            return (_step_id(step.asset, step.keys),)
        return self._index.upstream.get(step.asset, ())

    def tolerated(self, step_id: str) -> frozenset[str]:
        """Those of :meth:`upstream` whose failure ``step_id`` allows: it waits for them to end."""
        step = self.step(step_id)
        if step is None or step.check is not None:
            return frozenset()
        return self._index.tolerated.get(step.asset, frozenset())

    @property
    def tolerant(self) -> bool:
        """Whether any edge allows failure; a plan without one runs as every plan did before."""
        return bool(self._index.tolerated)

    def downstream(self, step_id: str) -> tuple[str, ...]:
        """Step ids that wait for ``step_id``, sorted."""
        step = self.step(step_id)
        if step is None or step.check is not None:
            return ()
        assets = self._index.downstream.get(step.asset, ())
        checks = self._index.checks.get((step.asset, step.keys), ())
        return tuple(sorted(assets + checks)) if assets and checks else assets or checks

    @cached_property
    def _index(self) -> _PlanIndex:
        """Lookups by step and asset, built once per plan: a run applies each event in time
        independent of the plan's size, and a step's neighbours in time linear in their number."""
        return _PlanIndex.of(self)

    def check(self) -> None:
        """Non-empty, unique step ids, edges between selected assets, sorted, acyclic."""
        if not self.steps:
            raise PlanError("empty_selection", "The plan has no steps.")
        ids = {step.id for step in self.steps}
        if len(ids) != len(self.steps):
            raise PlanError("malformed", "The plan repeats a step id.")
        sorted_steps = [step.id for step in self.steps] == sorted(ids)
        if not sorted_steps or list(self.edges) != sorted(set(self.edges)):
            raise PlanError("malformed", "The plan is not sorted.")
        if len({(edge.src, edge.dst) for edge in self.edges}) != len(self.edges):
            raise PlanError("malformed", "The plan repeats an edge.")
        assets = {step.asset for step in self.steps}
        for step in self.steps:
            if step.check is not None and _step_id(step.asset, step.keys) not in ids:
                raise PlanError("malformed", f"Check {step.id} has no step to check.")
        for edge in self.edges:
            if edge.src not in assets or edge.dst not in assets:
                raise PlanError(
                    "malformed", f"Edge {edge.src} -> {edge.dst} names an unknown asset."
                )
        stuck = _stuck(assets, self.edges)
        if stuck:
            raise PlanError("cycle", f"Dependency cycle among {', '.join(stuck)}.", keys=stuck)

    def to_dict(self) -> dict[str, object]:
        return {
            "steps": [step.to_dict() for step in self.steps],
            "edges": [edge.to_dict() for edge in self.edges],
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> Plan:
        """Reads a serialized plan; raises :class:`PlanError` (``malformed``) if it is not one."""
        try:
            steps = value.get("steps")
            edges = value.get("edges")
            if not isinstance(steps, list) or not isinstance(edges, list):
                raise ValueError("steps and edges must be lists.")
            plan = cls(
                tuple(PlanStep.from_dict(_mapping(step)) for step in steps),
                tuple(_edge(_mapping(edge)) for edge in edges),
            )
        except (TypeError, ValueError, AttributeError) as error:
            raise PlanError("malformed", f"The plan is malformed: {error}") from error
        plan.check()
        return plan


@dataclass(frozen=True, slots=True)
class _PlanIndex:
    #: Every step by its id.
    steps: Mapping[str, PlanStep]
    #: Per asset, the chunk steps of the assets it depends on, sorted.
    upstream: Mapping[str, tuple[str, ...]]
    #: Per asset, the chunk steps of the assets whose failure it allows; only assets with some.
    tolerated: Mapping[str, frozenset[str]]
    #: Per asset, the chunk steps of the assets that depend on it, sorted.
    downstream: Mapping[str, tuple[str, ...]]
    #: Per chunk, ``(asset, keys)``, the steps of its checks, sorted.
    checks: Mapping[tuple[str, tuple[str, ...]], tuple[str, ...]]

    @classmethod
    def of(cls, plan_: Plan) -> _PlanIndex:
        chunks: dict[str, list[str]] = {}
        checks: dict[tuple[str, tuple[str, ...]], list[str]] = {}
        for step in plan_.steps:
            if step.check is None:
                chunks.setdefault(step.asset, []).append(step.id)
            else:
                checks.setdefault((step.asset, step.keys), []).append(step.id)
        sources: dict[str, set[str]] = {}
        targets: dict[str, set[str]] = {}
        tolerated: dict[str, set[str]] = {}
        for edge in plan_.edges:
            sources.setdefault(edge.dst, set()).add(edge.src)
            targets.setdefault(edge.src, set()).add(edge.dst)
            if edge.allow_failure:
                tolerated.setdefault(edge.dst, set()).add(edge.src)

        def chunk_steps(assets: set[str]) -> tuple[str, ...]:
            return tuple(sorted(step for asset in assets for step in chunks.get(asset, ())))

        return cls(
            {step.id: step for step in plan_.steps},
            {asset: chunk_steps(assets) for asset, assets in sources.items()},
            {asset: frozenset(chunk_steps(assets)) for asset, assets in tolerated.items()},
            {asset: chunk_steps(assets) for asset, assets in targets.items()},
            {chunk: tuple(sorted(ids)) for chunk, ids in checks.items()},
        )


def _stuck(ids: set[str], edges: tuple[Edge, ...]) -> tuple[str, ...]:
    """Assets on or behind a cycle, sorted; empty when the edges are acyclic."""
    indegree = dict.fromkeys(ids, 0)
    for edge in edges:
        indegree[edge.dst] += 1
    queue = [step_id for step_id, count in indegree.items() if count == 0]
    while queue:
        current = queue.pop()
        for edge in edges:
            if edge.src == current:
                indegree[edge.dst] -= 1
                if indegree[edge.dst] == 0:
                    queue.append(edge.dst)
    return tuple(sorted(step_id for step_id, count in indegree.items() if count > 0))


def _edge(value: Mapping[str, object]) -> Edge:
    allow_failure = value.get("allowFailure", False)
    if type(allow_failure) is not bool:
        raise ValueError("allowFailure must be a boolean.")
    return Edge(_string(value.get("src")), _string(value.get("dst")), allow_failure)


def step_id(asset: str, keys: tuple[str, ...], check: str | None = None) -> str:
    """The id of the step for ``asset``'s chunk ``keys``, or of its check ``check``."""
    base = asset if check is None else f"{asset}:check:{check}"
    if not keys:
        return base
    return f"{base}@{keys[0]}" if len(keys) == 1 else f"{base}@{keys[0]}..{keys[-1]}"


_step_id = step_id


def plan(
    graph: Graph,
    selection: Selection,
    *,
    now: datetime,
    index: MaterializationIndex = EMPTY_INDEX,
    max_steps: int = MAX_STEPS_PER_RUN,
) -> Plan:
    """Builds the plan for ``selection`` at ``now``.

    Every selected asset must be executable; the daily ones must share one calendar grid and
    get the inclusive date range, chunked by each asset's backfill policy into the steps of
    the asset's node. Edges follow the graph's dependencies between selected assets: an asset
    runs after its upstream assets completed every chunk. An edge allows failure when the
    asset allows it of that upstream and either does not read its table or ``index`` shows what
    the asset reads of it, so that no step reads a table that was never built. Checks of
    selected assets follow their chunk's step. An unselected executable upstream is admitted
    only if ``index`` shows what the selected steps read. Deterministic: steps sorted by id.
    """
    graph.validate()
    assets = _selected(graph, selection)
    keys = _keys(assets, selection, now)
    steps = _steps(graph, assets, keys, selection.checks)
    if len(steps) > max_steps:
        raise PlanError(
            "too_large",
            f"The selection needs {len(steps)} steps; a run allows {max_steps}.",
            keys=(str(len(steps)),),
        )
    selected = {asset.key for asset in assets}
    edges: set[Edge] = set()
    for asset in assets:
        for dependency in asset.deps:
            upstream = graph.assets[dependency]
            if dependency in selected:
                edges.add(
                    Edge(dependency, asset.key, _tolerant(index, upstream, asset, keys[asset.key]))
                )
            elif upstream.executable:
                _require(index, upstream, asset, keys[asset.key])
    result = Plan(tuple(sorted(steps, key=lambda step: step.id)), tuple(sorted(edges)))
    result.check()
    return result


def upstream_reads(graph: Graph, selection: Selection) -> tuple[str, ...]:
    """The assets whose materializations planning ``selection`` consults, sorted.

    The unselected executable assets the selected ones depend on, which :func:`plan` admits
    only if the index shows what the selected steps read, and the selected ones whose failure
    a selected asset allows and whose table it reads, which an edge allows only if the index
    shows what it reads. The index is asked about nothing else. Keys the graph does not know are
    left to :func:`plan` to refuse.
    """
    selected = set(selection.assets)
    reads: set[str] = set()
    for key in selected:
        asset = graph.assets.get(key)
        if asset is None:
            continue
        for dependency in asset.deps:
            upstream = graph.assets.get(dependency)
            if upstream is None or not upstream.executable:
                continue
            tolerated = dependency in asset.allow_failure - asset.order_only
            if dependency not in selected or tolerated:
                reads.add(dependency)
    return tuple(sorted(reads))


def split(
    graph: Graph,
    selection: Selection,
    *,
    now: datetime,
    index: MaterializationIndex = EMPTY_INDEX,
    max_steps: int = MAX_STEPS_PER_RUN,
) -> tuple[Selection, ...]:
    """Divides ``selection``'s date range until every part plans within ``max_steps``.

    Returns ``(selection,)`` when it already fits. Raises the planner's error when a part
    cannot be planned, including ``too_large`` for a single day that does not fit.
    """
    try:
        plan(graph, selection, now=now, index=index, max_steps=max_steps)
    except PlanError as error:
        if error.code != "too_large" or selection.start is None or selection.end is None:
            raise
        if selection.start == selection.end:
            raise
        middle = selection.start + timedelta(days=(selection.end - selection.start).days // 2)
        first = Selection(selection.assets, selection.start, middle, selection.checks)
        second = Selection(
            selection.assets, middle + timedelta(days=1), selection.end, selection.checks
        )
        return split(graph, first, now=now, index=index, max_steps=max_steps) + split(
            graph, second, now=now, index=index, max_steps=max_steps
        )
    return (selection,)


def _selected(graph: Graph, selection: Selection) -> list[Asset]:
    if not selection.assets:
        raise PlanError("empty_selection", "Nothing is selected.")
    assets: list[Asset] = []
    for key in dict.fromkeys(selection.assets):
        asset = graph.assets.get(key)
        if asset is None:
            raise PlanError("unknown_asset", f"Unknown asset {key!r}.", asset=key)
        if not asset.executable:
            raise PlanError("not_executable", f"{key} cannot be materialized.", asset=key)
        assets.append(asset)
    grids = {asset.calendar.grid for asset in assets if asset.calendar is not None}
    if len(grids) > 1:
        raise PlanError(
            "incompatible_calendars",
            "The selection mixes daily calendars; select one calendar per run.",
            keys=tuple(asset.key for asset in assets if asset.calendar is not None),
        )
    return assets


def _keys(assets: list[Asset], selection: Selection, now: datetime) -> dict[str, tuple[str, ...]]:
    daily = [asset for asset in assets if asset.calendar is not None]
    if daily and (selection.start is None or selection.end is None):
        raise PlanError("range_required", "Daily assets need a date range.", asset=daily[0].key)
    if not daily and selection.start is not None:
        raise PlanError("range_not_applicable", "No selected asset is daily; drop the date range.")
    keys: dict[str, tuple[str, ...]] = {}
    for asset in assets:
        if asset.calendar is None or selection.start is None or selection.end is None:
            keys[asset.key] = ()
            continue
        keys[asset.key] = asset.calendar.keys(selection.start, selection.end, now)
        if not keys[asset.key]:
            raise PlanError(
                "no_partitions",
                f"{asset.key} has no partitions in {selection.start} to {selection.end}.",
                asset=asset.key,
            )
    return keys


def _steps(
    graph: Graph, assets: list[Asset], keys: Mapping[str, tuple[str, ...]], checks: bool
) -> list[PlanStep]:
    steps: list[PlanStep] = []
    for asset in assets:
        for chunk in _chunks(keys[asset.key], asset):
            steps.append(
                PlanStep(step_id(asset.key, chunk), asset.key, chunk, None, asset.retry, asset.pool)
            )
            if checks:
                for check in graph.checks_of(asset.key):
                    steps.append(
                        PlanStep(
                            step_id(asset.key, chunk, check.name),
                            asset.key,
                            chunk,
                            check.name,
                            asset.retry,
                            asset.pool,
                        )
                    )
    return steps


def _chunks(keys: tuple[str, ...], asset: Asset) -> list[tuple[str, ...]]:
    if not keys:
        return [()]
    size = asset.backfill.max_partitions
    if size is None:
        return [keys]
    return [keys[index : index + size] for index in range(0, len(keys), size)]


def _same_day(upstream: Asset, downstream: Asset) -> bool:
    return (
        upstream.calendar is not None
        and downstream.calendar is not None
        and upstream.key not in downstream.all_partition_deps
    )


def _unheld(
    index: MaterializationIndex, upstream: Asset, downstream: Asset, keys: tuple[str, ...]
) -> tuple[str, ...] | None:
    """What ``downstream``'s chunk ``keys`` read of ``upstream`` that ``index`` does not hold.

    The days missing from a same-day read, ``()`` for a table never materialized, and ``None``
    when the index holds everything read.
    """
    if _same_day(upstream, downstream):
        missing = tuple(key for key in keys if not index.has_partition(upstream.key, key))
        return missing or None
    return None if index.has_table(upstream.key) else ()


def _require(
    index: MaterializationIndex, upstream: Asset, downstream: Asset, keys: tuple[str, ...]
) -> None:
    missing = _unheld(index, upstream, downstream, keys)
    if missing:
        raise PlanError(
            "unselected_upstream",
            f"{downstream.key} reads {upstream.key}, which is not selected and has no "
            f"materialization for {', '.join(missing)}.",
            asset=downstream.key,
            keys=missing,
        )
    if missing is not None:
        raise PlanError(
            "unselected_upstream",
            f"{downstream.key} reads {upstream.key}, which is not selected and was never "
            "materialized.",
            asset=downstream.key,
        )


def _tolerant(
    index: MaterializationIndex, upstream: Asset, downstream: Asset, keys: tuple[str, ...]
) -> bool:
    """Whether ``downstream`` may run after ``upstream`` failed in this run.

    It must allow that failure, and, for a table it reads, the index must hold what it reads
    when the run is planned: a table that was never built is a hard dependency for the run.
    """
    if upstream.key not in downstream.allow_failure:
        return False
    return upstream.key in downstream.order_only or (
        _unheld(index, upstream, downstream, keys) is None
    )


def _mapping(value: object) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError("Expected an object.")
    return value


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected a string.")
    return value
