"""The engine's view of a deployment: assets, checks, jobs and pool limits."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from segmentstream.engine.core._calendar import DailyCalendar
from segmentstream.engine.core._retry import RetryPolicy

MAX_ASSETS = 1_000
EXECUTABLE_KINDS = frozenset({"ingestion", "model", "destination"})
_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:/[A-Za-z_][A-Za-z0-9_]*){0,5}$")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class GraphError(ValueError):
    """A graph that the engine cannot run; ``code`` is stable, ``message`` is for people."""

    def __init__(self, code: str, message: str, *, asset: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.asset = asset


@dataclass(frozen=True, slots=True)
class Backfill:
    """How many partition keys one step takes: ``None`` means the whole requested range."""

    max_partitions: int | None = 1

    def __post_init__(self) -> None:
        if self.max_partitions is not None and (
            type(self.max_partitions) is not int or self.max_partitions < 1
        ):
            raise ValueError("max_partitions must be a positive integer or None.")

    def to_dict(self) -> dict[str, object]:
        if self.max_partitions is None:
            return {"type": "singleRun"}
        return {"type": "multiRun", "maxPartitionsPerRun": self.max_partitions}

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> Backfill:
        kind = value.get("type")
        if kind == "singleRun":
            return cls(None)
        if kind == "multiRun":
            size = value.get("maxPartitionsPerRun", 1)
            if type(size) is not int:
                raise ValueError("Invalid backfill policy.")
            return cls(size)
        raise ValueError("Invalid backfill policy.")


@dataclass(frozen=True, slots=True)
class Asset:
    """One asset: what it depends on, how it is partitioned, chunked and retried.

    ``allow_failure`` holds the dependencies it runs after even when they failed in the run
    (``s.AllowFailure``), and ``order_only`` the dependencies it runs after without reading
    their table (an entry of ``deps=``); both are subsets of ``deps``.
    """

    key: str
    kind: str
    deps: tuple[str, ...] = ()
    all_partition_deps: frozenset[str] = frozenset()
    calendar: DailyCalendar | None = None
    backfill: Backfill = Backfill()
    retry: RetryPolicy = RetryPolicy()
    pool: str | None = None
    allow_failure: frozenset[str] = frozenset()
    order_only: frozenset[str] = frozenset()

    @property
    def executable(self) -> bool:
        return self.kind in EXECUTABLE_KINDS


@dataclass(frozen=True, slots=True)
class Check:
    """An asset check; it runs after its asset's step and gates nothing."""

    asset: str
    name: str


@dataclass(frozen=True, slots=True)
class Job:
    """A named selection of executable assets, already expanded by the SDK."""

    name: str
    assets: tuple[str, ...]


@dataclass(frozen=True)
class Graph:
    """Assets keyed by asset key, checks, jobs keyed by name, and pool limits."""

    assets: Mapping[str, Asset]
    checks: tuple[Check, ...] = ()
    jobs: Mapping[str, Job] = field(default_factory=dict)
    pool_limits: Mapping[str, int] = field(default_factory=dict)

    def validate(self) -> None:
        """Raises :class:`GraphError` for the first problem found."""
        if len(self.assets) > MAX_ASSETS:
            raise GraphError(
                "too_many_assets", f"{len(self.assets)} assets, the limit is {MAX_ASSETS}."
            )
        for key, asset in self.assets.items():
            self._validate_asset(key, asset)
        seen: set[tuple[str, str]] = set()
        for check in self.checks:
            self._validate_check(check, seen)
        for name, job in self.jobs.items():
            self._validate_job(name, job)
        for pool, limit in self.pool_limits.items():
            if not isinstance(pool, str) or type(limit) is not int or limit < 1:
                raise GraphError(
                    "invalid_pool_limit", f"Pool limit of {pool!r} must be a positive integer."
                )
        self._validate_cycles()

    def upstream(self, keys: Iterable[str]) -> set[str]:
        """``keys`` plus their transitive dependencies, executable ones only."""
        result = set(keys)
        pending = list(result)
        while pending:
            for dependency in self.assets[pending.pop()].deps:
                if dependency not in result:
                    result.add(dependency)
                    pending.append(dependency)
        return {key for key in result if self.assets[key].executable}

    def checks_of(self, asset: str) -> tuple[Check, ...]:
        return tuple(check for check in self.checks if check.asset == asset)

    def _validate_asset(self, key: str, asset: Asset) -> None:
        if not isinstance(key, str) or _KEY.fullmatch(key) is None or asset.key != key:
            raise GraphError("invalid_key", f"Asset key {key!r} is not a valid key.", asset=key)
        if not isinstance(asset.kind, str):
            raise GraphError("invalid_kind", "Asset kind must be a string.", asset=key)
        self._validate_dependencies(key, asset)
        if asset.pool is not None and (
            not isinstance(asset.pool, str) or _NAME.fullmatch(asset.pool) is None
        ):
            raise GraphError("invalid_pool", f"{key} names an invalid pool.", asset=key)
        for dependency in asset.deps:
            self._validate_edge(self.assets[dependency], asset)

    def _validate_dependencies(self, key: str, asset: Asset) -> None:
        for dependency in asset.deps:
            if dependency not in self.assets:
                raise GraphError(
                    "unknown_dependency",
                    f"{key} depends on unknown asset {dependency!r}.",
                    asset=key,
                )
            if dependency == key:
                raise GraphError("dependency_cycle", f"{key} depends on itself.", asset=key)
        for dependency in asset.all_partition_deps:
            if dependency not in asset.deps:
                raise GraphError(
                    "unknown_dependency",
                    f"{key} reads all partitions of {dependency!r}, which is not a dependency.",
                    asset=key,
                )
        for dependency in sorted(asset.allow_failure | asset.order_only):
            if dependency not in asset.deps:
                raise GraphError(
                    "unknown_dependency",
                    f"{key} qualifies {dependency!r}, which is not a dependency.",
                    asset=key,
                )

    def _validate_edge(self, upstream: Asset, downstream: Asset) -> None:
        if upstream.calendar is None or upstream.key in downstream.all_partition_deps:
            return
        if downstream.calendar is None:
            raise GraphError(
                "all_partitions_required",
                f"Unpartitioned {downstream.key} reads daily {upstream.key}; declare it an "
                "all-partitions input.",
                asset=downstream.key,
            )
        if upstream.calendar.grid != downstream.calendar.grid:
            raise GraphError(
                "incompatible_partitioning",
                f"{downstream.key} and {upstream.key} use different daily calendars.",
                asset=downstream.key,
            )
        if not upstream.calendar.covers(downstream.calendar):
            raise GraphError(
                "incompatible_partitioning",
                f"{upstream.key} does not cover every day of {downstream.key}.",
                asset=downstream.key,
            )

    def _validate_check(self, check: Check, seen: set[tuple[str, str]]) -> None:
        if check.asset not in self.assets or not self.assets[check.asset].executable:
            raise GraphError(
                "unknown_asset", f"Check {check.name!r} targets unknown asset {check.asset!r}."
            )
        if not isinstance(check.name, str) or _NAME.fullmatch(check.name) is None:
            raise GraphError(
                "invalid_check", f"Check name {check.name!r} is invalid.", asset=check.asset
            )
        if (check.asset, check.name) in seen:
            raise GraphError(
                "duplicate_check", f"Check {check.name!r} of {check.asset} is declared twice."
            )
        seen.add((check.asset, check.name))

    def _validate_job(self, name: str, job: Job) -> None:
        if not isinstance(name, str) or _NAME.fullmatch(name) is None or job.name != name:
            raise GraphError("invalid_job", f"Job name {name!r} is invalid.")
        if not job.assets:
            raise GraphError("invalid_job", f"Job {name!r} selects no assets.")
        for key in job.assets:
            if key not in self.assets or not self.assets[key].executable:
                raise GraphError(
                    "invalid_job", f"Job {name!r} selects {key!r}, which is not executable."
                )

    def _validate_cycles(self) -> None:
        state: dict[str, int] = {}
        for root in sorted(self.assets):
            stack = [(root, iter(sorted(self.assets[root].deps)))]
            state.setdefault(root, 1)
            while stack:
                key, deps = stack[-1]
                dependency = next(deps, None)
                if dependency is None:
                    state[key] = 2
                    stack.pop()
                    continue
                if state.get(dependency) == 1:
                    raise GraphError(
                        "dependency_cycle",
                        f"Dependency cycle through {dependency}.",
                        asset=dependency,
                    )
                if dependency not in state:
                    state[dependency] = 1
                    stack.append((dependency, iter(sorted(self.assets[dependency].deps))))


_ALLOW_FAILURE_VERSION = 15
_SEGMENTSTREAM_ENGINE = "segmentstream"


def graph_from_manifest(
    manifest: Mapping[str, object], *, retry_policies: Mapping[str, RetryPolicy] | None = None
) -> Graph:
    """Builds and validates a graph from a pipeline manifest (version 12 or later).

    The manifest carries no retry policies; ``retry_policies`` supplies them by asset key and
    the default applies elsewhere. From version 15, and only on the SegmentStream engine, it
    names the dependencies whose failure an asset allows, but not which of them it reads, so
    each is taken as read; an earlier version's are ignored, and another engine's are refused.
    Raises :class:`GraphError` for anything malformed.
    """
    try:
        return _graph(manifest, retry_policies or {})
    except GraphError:
        raise
    except (TypeError, ValueError, KeyError, AttributeError) as error:
        raise GraphError("invalid_manifest", f"Manifest is malformed: {error}") from error


def _graph(manifest: Mapping[str, object], retry_policies: Mapping[str, RetryPolicy]) -> Graph:
    version = manifest.get("version")
    if type(version) is not int or version < 12:
        raise GraphError("invalid_manifest", "Manifest version 12 or later is required.")
    # The field exists from version 15; only the SegmentStream engine can honor it.
    tolerates = version >= _ALLOW_FAILURE_VERSION
    tolerant_engine = manifest.get("engine") == _SEGMENTSTREAM_ENGINE
    assets: dict[str, Asset] = {}
    for entry in _items(manifest.get("assets", [])):
        asset = _asset(entry, retry_policies, tolerates=tolerates)
        if asset.allow_failure and not tolerant_engine:
            raise GraphError(
                "invalid_manifest",
                f"{asset.key} allows a dependency's failure, which only the SegmentStream "
                f"engine runs.",
                asset=asset.key,
            )
        if asset.key in assets:
            raise GraphError(
                "duplicate_key", f"Asset {asset.key!r} appears twice.", asset=asset.key
            )
        assets[asset.key] = asset
    checks = tuple(
        Check(_string(entry.get("assetKey")), _string(entry.get("name")))
        for entry in _items(manifest.get("assetChecks", []))
    )
    jobs: dict[str, Job] = {}
    for entry in _items(manifest.get("jobs", [])):
        name = _string(entry.get("name"))
        if name in jobs:
            raise GraphError("duplicate_key", f"Job {name!r} appears twice.")
        jobs[name] = Job(name, tuple(_string(key) for key in _list(entry.get("assetKeys"))))
    limits = manifest.get("poolLimits")
    if limits is None:
        limits = {}
    if not isinstance(limits, Mapping):
        raise ValueError("poolLimits must be an object.")
    graph = Graph(assets, checks, jobs, {str(pool): limit for pool, limit in limits.items()})
    graph.validate()
    return graph


def _asset(
    entry: Mapping[str, object], retry_policies: Mapping[str, RetryPolicy], *, tolerates: bool
) -> Asset:
    key = _string(entry.get("key"))
    partitioning = entry.get("partitioning")
    if not isinstance(partitioning, Mapping):
        raise ValueError(f"{key}: partitioning must be an object.")
    calendar = (
        DailyCalendar.from_dict(partitioning) if partitioning.get("type") == "daily" else None
    )
    if calendar is None and partitioning.get("type") != "unpartitioned":
        raise ValueError(f"{key}: unknown partitioning type.")
    policy = entry.get("backfillPolicy")
    backfill = Backfill.from_dict(policy) if isinstance(policy, Mapping) else Backfill()
    pool = entry.get("pool")
    if pool is not None and not isinstance(pool, str):
        raise ValueError(f"{key}: pool must be a string.")
    all_partitions = frozenset(
        _string(dep) for dep in _list(entry.get("allPartitionDependencies", []))
    )
    allow_failure = (
        frozenset(_string(dep) for dep in _list(entry.get("allowFailureDependencies", [])))
        if tolerates
        else frozenset()
    )
    return Asset(
        key,
        _string(entry.get("kind")),
        tuple(_string(dep) for dep in _list(entry.get("dependencies", []))),
        all_partitions,
        calendar,
        backfill,
        retry_policies.get(key, RetryPolicy()),
        pool,
        allow_failure,
    )


def _items(value: object) -> list[Mapping[str, object]]:
    items = _list(value)
    for item in items:
        if not isinstance(item, Mapping):
            raise ValueError("Expected an object.")
    return items  # type: ignore[return-value]


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("Expected a list.")
    return value


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected a string.")
    return value
