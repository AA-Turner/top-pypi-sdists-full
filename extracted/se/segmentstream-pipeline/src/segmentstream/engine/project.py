"""The engine's view of a compiled project: declarations with their resolved graph.

``s.definitions`` attaches a :class:`Project` to the Dagster ``Definitions`` it returns, so the
engine can load a workspace's ``definitions.py`` and run its declarations without Dagster's
orchestration. :func:`load_project` imports that module; :meth:`Project.graph` is what the
planner takes.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

import dagster as dg

from segmentstream.authoring._declarations import (
    AssetDeclaration,
    CheckDeclaration,
    ExternalTable,
    JobDeclaration,
)
from segmentstream.authoring._options import (
    BatchBackfillPolicy,
    Engine,
    Partitioning,
    PerPartitionBackfillPolicy,
    SingleRunBackfillPolicy,
)
from segmentstream.authoring._schedules import ScheduleDeclaration
from segmentstream.engine.core import Asset, Backfill, Check, DailyCalendar, Graph, Job, RetryPolicy

if TYPE_CHECKING:
    from segmentstream.authoring._graph import Registry
    from segmentstream.warehouse._resource import WarehouseResource

PROJECT_ATTRIBUTE = "segmentstream_project"
# The managed runtime's default for assets without a policy: three retries, five seconds,
# exponential with jitter (pipeline-runtime's DEFAULT_RETRY_POLICY). The engine keeps it.
DEFAULT_RETRY = RetryPolicy(max_retries=3, base_seconds=5.0)
# The exponential cap when an asset declares a delay without a bound of its own.
DEFAULT_MAX_DELAY_SECONDS = 300.0


class ProjectError(RuntimeError):
    """A workspace project the engine cannot load."""


@dataclass(frozen=True)
class ProjectAsset:
    """One declared asset with the facts the planner and the step runner need."""

    key: str
    kind: str
    declaration: AssetDeclaration | ExternalTable
    deps: tuple[str, ...] = ()
    inputs: Mapping[str, str] = field(default_factory=dict)
    all_partition_inputs: frozenset[str] = frozenset()
    calendar: DailyCalendar | None = None
    backfill: Backfill = Backfill()
    retry: RetryPolicy = DEFAULT_RETRY
    pool: str | None = None
    #: The dependencies it runs after even when they failed in the run (``s.AllowFailure``).
    allow_failure: frozenset[str] = frozenset()

    @property
    def all_partition_deps(self) -> frozenset[str]:
        return frozenset(self.inputs[name] for name in self.all_partition_inputs)

    @property
    def order_only(self) -> frozenset[str]:
        """The dependencies it runs after without reading their table: its ``deps=``."""
        return frozenset(self.deps) - frozenset(self.inputs.values())


@dataclass(frozen=True)
class ProjectCheck:
    asset: str
    name: str
    declaration: CheckDeclaration
    inputs: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Project:
    """What ``s.definitions`` declared, keyed by asset key and job name."""

    engine: Engine
    assets: Mapping[str, ProjectAsset]
    checks: tuple[ProjectCheck, ...] = ()
    jobs: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    #: Per job, per asset key: the config the job declared for that asset's function.
    job_configs: Mapping[str, Mapping[str, object]] = field(default_factory=dict)
    schedules: tuple[ScheduleDeclaration, ...] = ()
    pool_limits: Mapping[str, int] = field(default_factory=dict)
    warehouse: WarehouseResource | None = None

    def graph(self) -> Graph:
        """The planner's graph; validated."""
        graph = Graph(
            {
                key: Asset(
                    key,
                    asset.kind,
                    asset.deps,
                    asset.all_partition_deps,
                    asset.calendar,
                    asset.backfill,
                    asset.retry,
                    asset.pool,
                    asset.allow_failure,
                    asset.order_only,
                )
                for key, asset in self.assets.items()
            },
            tuple(Check(check.asset, check.name) for check in self.checks),
            {name: Job(name, assets) for name, assets in self.jobs.items()},
            dict(self.pool_limits),
        )
        graph.validate()
        return graph


def build_project(
    *,
    engine: Engine,
    registry: Registry,
    checks: Sequence[CheckDeclaration | dg.AssetChecksDefinition],
    jobs: Sequence[JobDeclaration],
    schedules: Sequence[ScheduleDeclaration],
    pool_limits: Mapping[str, int],
    warehouse: WarehouseResource | None,
) -> Project:
    """Called by the compiler once the registry resolved; declarations only."""
    from segmentstream.authoring._jobs import job_selections

    assets: dict[str, ProjectAsset] = {}
    for key, node in sorted(registry.nodes.items()):
        registered = node.registered
        if isinstance(registered, AssetDeclaration):
            assets[key] = _asset(key, registered, node)
        elif isinstance(registered, ExternalTable):
            assets[key] = ProjectAsset(
                key, "external_table", registered, calendar=_calendar(registered.partitioning)
            )
    project_checks: list[ProjectCheck] = []
    for check in checks:
        if not isinstance(check, CheckDeclaration):
            continue
        asset = registry.reference(check.asset)
        if asset is None:
            continue
        inputs = {
            name: target
            for name, reference in check.inputs.items()
            if (target := registry.reference(reference)) is not None
        }
        project_checks.append(ProjectCheck(asset, check.name, check, inputs))
    configs: dict[str, dict[str, object]] = {}
    for declaration in jobs:
        for key, value in declaration.config.items():
            configs.setdefault(declaration.name, {})[key] = value
    return Project(
        engine,
        assets,
        tuple(project_checks),
        job_selections(jobs, registry),
        configs,
        tuple(schedules),
        dict(pool_limits),
        warehouse,
    )


def _asset(key: str, declaration: AssetDeclaration, node: Any) -> ProjectAsset:
    options = declaration.options
    choice = options.partitioning
    return ProjectAsset(
        key,
        declaration.concept,
        declaration,
        tuple(sorted(node.deps)),
        dict(node.inputs),
        frozenset(node.full_history_inputs),
        _calendar(choice),
        _backfill(choice, declaration.concept),
        _retry(options.retry_policy),
        options.pool,
        frozenset(node.allow_failure),
    )


def _calendar(choice: object) -> DailyCalendar | None:
    if not isinstance(choice, Partitioning.Daily):
        return None
    return DailyCalendar(
        date.fromisoformat(choice.start_date),
        None if choice.end_date is None else date.fromisoformat(choice.end_date),
        choice.timezone,
    )


def _backfill(choice: object, concept: str) -> Backfill:
    if not isinstance(choice, Partitioning.Daily):
        return Backfill(1)
    policy = choice.backfill_policy
    if policy is None:
        return Backfill(BatchBackfillPolicy().max_partitions_per_run if concept == "model" else 1)
    if isinstance(policy, SingleRunBackfillPolicy):
        return Backfill(None)
    if isinstance(policy, PerPartitionBackfillPolicy):
        return Backfill(1)
    return Backfill(policy.max_partitions_per_run)


def _retry(policy: dg.RetryPolicy | None) -> RetryPolicy:
    """Dagster's policy in the engine's terms; linear backoff is treated as exponential."""
    if policy is None:
        return DEFAULT_RETRY
    base = float(policy.delay or 0)
    bounded = policy.backoff is None
    return RetryPolicy(
        policy.max_retries,
        base,
        base if bounded else max(base, DEFAULT_MAX_DELAY_SECONDS),
        policy.jitter is not None,
    )


def load_project(
    directory: Path | str, *, module: str = "definitions", attribute: str = "defs"
) -> Project:
    """Imports ``<directory>/<module>.py`` and returns the project ``s.definitions`` attached.

    The directory is put first on ``sys.path`` so the workspace's own packages import, as the
    Dagster code location did. Raises :class:`ProjectError` when the module, the attribute or
    the project is missing, or when the declared engine is not the SegmentStream engine.
    """
    root = str(Path(directory).resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    importlib.invalidate_caches()
    try:
        loaded = importlib.import_module(module)
    except ImportError as error:
        raise ProjectError(f"Cannot import {module!r} from {root}: {error}") from error
    definitions = getattr(loaded, attribute, None)
    project = getattr(definitions, PROJECT_ATTRIBUTE, None)
    if not isinstance(project, Project):
        raise ProjectError(
            f"{module}.{attribute} is not the result of s.definitions (found "
            f"{type(definitions).__name__})."
        )
    if project.engine is not Engine.SegmentStream:
        raise ProjectError(
            "The project declares engine=s.Engine.Dagster; the SegmentStream engine runs only "
            "projects on the SegmentStream engine, which s.definitions uses when it declares no "
            "engine."
        )
    return project
