"""Compile the resolved authoring graph into the existing native runtime contract."""

from collections.abc import Mapping, Sequence
from typing import Any

import dagster as dg

from segmentstream._runtime_requirements import runtime_requirements
from segmentstream.authoring._declarations import (
    AUTHORING_METADATA_KEY,
    ENGINE_METADATA_KEY,
    POOL_LIMITS_METADATA_KEY,
    AssetDeclaration,
    CheckDeclaration,
    ExternalTable,
    JobDeclaration,
    require_pool_name,
    thaw_metadata,
)
from segmentstream.authoring._errors import AuthoringError, AuthoringIssue, invalid
from segmentstream.authoring._execution import dagster_compute
from segmentstream.authoring._graph import AssetNode, RegisteredAsset, Registry
from segmentstream.authoring._jobs import compile_jobs
from segmentstream.authoring._metadata import authoring_metadata
from segmentstream.authoring._options import Engine, Partitioning
from segmentstream.authoring._schedules import ScheduleDeclaration
from segmentstream.warehouse import (
    WAREHOUSE_IO_MANAGER_KEY,
    WarehouseResource,
    external_table_asset,
    warehouse_asset_metadata,
    warehouse_resources,
)
from segmentstream.warehouse._partitions import STORAGE_PARTITION_COLUMN

_REMOVED_ARGUMENT = object()


def definitions(
    *,
    assets: Sequence[RegisteredAsset],
    semantic_models: object = _REMOVED_ARGUMENT,
    checks: Sequence[CheckDeclaration | dg.AssetChecksDefinition] = (),
    jobs: Sequence[JobDeclaration] = (),
    schedules: Sequence[ScheduleDeclaration] = (),
    pools: Mapping[str, int] | None = None,
    warehouse: WarehouseResource | None = None,
    resources: Mapping[str, Any] | None = None,
    default_io_manager: bool = True,
    engine: Engine = Engine.SegmentStream,
) -> dg.Definitions:
    """Resolve and validate a project, returning ordinary Dagster Definitions.

    ``engine`` names the orchestrator that runs the deployment's jobs. It is written into the
    manifest: a deployment runs on the engine its code declares, or on the SegmentStream engine
    when it declares none, and keeps it until a later deployment declares or defaults to
    another. ``s.Engine.SegmentStream``, the default and the recommended engine, accepts only SDK
    declarations. ``s.Engine.Dagster`` is deprecated: it keeps a deployment on Dagster, native
    Dagster objects included, until 2026-12-29. The workspace's
    ``docs/pipeline-engine-migration.md`` moves a pipeline from Dagster to the engine.
    """
    if semantic_models is not _REMOVED_ARGUMENT:
        raise invalid(
            "semantic_models was removed. Declare entities with a warehouse source using "
            "entity({ source: warehouse(...) }) "
            "and metrics in ontology/; query them through the entities aggregate API.",
            parameter="semantic_models",
        )
    if type(default_io_manager) is not bool:
        raise invalid("default_io_manager must be a boolean.")
    if not isinstance(engine, Engine):
        raise invalid(
            "engine must be s.Engine.SegmentStream or s.Engine.Dagster.", parameter="engine"
        )
    if engine is Engine.SegmentStream:
        _validate_segmentstream_engine(assets, checks, resources, default_io_manager)
    if set(resources or {}) & {"warehouse", WAREHOUSE_IO_MANAGER_KEY}:
        raise invalid(
            "warehouse and warehouse_io are SDK-owned resources; configure them with warehouse=."
        )
    pool_limits = _validate_pool_limits(pools)
    registry = Registry(assets)
    registry.resolve()
    if engine is not Engine.SegmentStream:
        # @legacy pipeline.dagster-engine
        _refuse_allow_failure(registry)
    _validate_pool_references(registry, pool_limits)
    native_assets = _compile_assets(registry)
    by_key = {
        key.to_user_string(): asset
        for asset in native_assets
        if isinstance(asset, dg.AssetsDefinition)
        for key in asset.keys
    }
    _validate_op_names(by_key, registry)
    native_checks = _compile_checks(checks, registry)
    native_jobs = compile_jobs(jobs, registry, by_key, schedules)
    merged_resources = {
        **warehouse_resources(warehouse=warehouse, default_io_manager=default_io_manager),
        **(resources or {}),
    }
    try:
        result = dg.Definitions(
            assets=native_assets,
            asset_checks=native_checks,
            jobs=native_jobs,
            resources=merged_resources,
            metadata={
                POOL_LIMITS_METADATA_KEY: dict(pool_limits),
                ENGINE_METADATA_KEY: engine.value,
            },
        )
        from segmentstream.authoring._inspection import validate

        validate(result)
        from segmentstream.engine.project import PROJECT_ATTRIBUTE, build_project

        setattr(
            result,
            PROJECT_ATTRIBUTE,
            build_project(
                engine=engine,
                registry=registry,
                checks=checks,
                jobs=jobs,
                schedules=schedules,
                pool_limits=pool_limits,
                warehouse=warehouse,
            ),
        )
    except AuthoringError:
        raise
    except Exception as error:
        raise AuthoringError(
            [AuthoringIssue("invalid_option", f"Native definition validation failed: {error}")]
        ) from error
    return result


def _validate_segmentstream_engine(
    assets: Sequence[RegisteredAsset],
    checks: Sequence[CheckDeclaration | dg.AssetChecksDefinition],
    resources: Mapping[str, Any] | None,
    default_io_manager: bool,
) -> None:
    """The SegmentStream engine runs SDK declarations only; nothing native reaches it."""
    native = [
        item
        for item in (*assets, *checks)
        if not isinstance(item, (AssetDeclaration, ExternalTable, CheckDeclaration))
    ]
    if native or resources or not default_io_manager:
        raise invalid(
            "The SegmentStream engine, which s.definitions uses unless it declares "
            "engine=s.Engine.Dagster, accepts only s.ingestion, s.model, s.destination, "
            "s.external_table and s.asset_check declarations; native Dagster assets, checks, "
            "resources and IO managers are not supported. Rewrite them as SDK declarations, as "
            "recommended; the workspace's docs/pipeline-engine-migration.md and "
            "docs/native-dagster.md show how. Only to stay on Dagster for now, which works until "
            "2026-12-29, declare engine=s.Engine.Dagster.",
            parameter="engine",
        )


def _refuse_allow_failure(registry: Registry) -> None:
    """Dagster runs an asset only after every upstream succeeded, so s.AllowFailure cannot hold."""
    for name, node in sorted(registry.nodes.items()):
        if node.allow_failure:
            registry.issue(
                "invalid_option",
                f"s.AllowFailure on {', '.join(sorted(node.allow_failure))} needs the "
                "SegmentStream engine; Dagster runs an asset only after every upstream succeeded. "
                "Move the pipeline to the engine, as recommended, by following the workspace's "
                "docs/pipeline-engine-migration.md, which removes engine=s.Engine.Dagster from "
                "s.definitions.",
                asset=name,
                parameter="engine",
            )
    registry.raise_errors()


def _validate_pool_limits(pools: Mapping[str, int] | None) -> dict[str, int]:
    if pools is None:
        return {}
    if isinstance(pools, (str, bytes)) or not isinstance(pools, Mapping):
        raise invalid("pools must map pool names to positive integer limits.", parameter="pools")
    limits = dict(pools)
    for name in sorted(limits):
        try:
            require_pool_name(name)
        except AuthoringError as error:
            raise invalid(error.issues[0].message, parameter="pools") from error
        limit = limits[name]
        if type(limit) is not int or limit < 1:
            raise invalid(f"Pool {name!r} limit must be a positive integer.", parameter="pools")
    return dict(sorted(limits.items()))


def _validate_pool_references(registry: Registry, pool_limits: Mapping[str, int]) -> None:
    for name, node in sorted(registry.nodes.items()):
        registered = node.registered
        pool = registered.options.pool if isinstance(registered, AssetDeclaration) else None
        if pool is not None and pool not in pool_limits:
            registry.issue(
                "invalid_option",
                f"Pool {pool!r} is not declared; declare its limit with "
                f"s.definitions(pools={{{pool!r}: limit}}).",
                asset=name,
                parameter="pool",
            )
    registry.raise_errors()


def _compile_assets(
    registry: Registry,
) -> list[dg.AssetsDefinition | dg.AssetSpec | dg.SourceAsset]:
    result: list[dg.AssetsDefinition | dg.AssetSpec | dg.SourceAsset] = []
    for registered in registry.assets:
        if isinstance(registered, AssetDeclaration):
            result.append(
                _compile_asset(registered, registry.nodes[registered.key.to_user_string()])
            )
        elif isinstance(registered, ExternalTable):
            choice = registered.partitioning
            spec = external_table_asset(
                key=registered.key,
                description=registered.description,
                group_name=registered.group,
                partitions_def=registry.nodes[registered.key.to_user_string()].partitions,
                partition_by_date=choice.column if isinstance(choice, Partitioning.Daily) else None,
            )
            result.append(
                spec.merge_attributes(
                    metadata={
                        AUTHORING_METADATA_KEY: {
                            "version": 1,
                            "concept": "external_table",
                            "tier": registered.tier.value,
                        }
                    }
                )
            )
        else:
            result.append(registered)
    return result


def _compile_asset(declaration: AssetDeclaration, node: AssetNode) -> dg.AssetsDefinition:
    options = declaration.options
    choice = options.partitioning
    # A destination stores no table, so it carries no warehouse storage metadata or IO manager.
    stores_table = declaration.concept != "destination"
    metadata = {
        **thaw_metadata(options.metadata),
        **(
            {STORAGE_PARTITION_COLUMN: options.storage.partition_by_date} if options.storage else {}
        ),
        **(
            warehouse_asset_metadata(partition_by_date=choice.column)
            if stores_table and isinstance(choice, Partitioning.Daily)
            else {}
        ),
        **runtime_requirements(connections=options.connections, secrets=options.secrets),
        AUTHORING_METADATA_KEY: authoring_metadata(declaration, node),
    }
    return dg.asset(
        key=node.key,
        ins={
            name: dg.AssetIn(
                key=dg.AssetKey.from_user_string(key),
                partition_mapping=node.partition_mappings.get(key),
                metadata={"segmentstream/input_scope": "all"}
                if name in node.full_history_inputs
                else None,
            )
            for name, key in node.inputs.items()
        },
        deps=[
            dg.AssetDep(
                dg.AssetKey.from_user_string(key),
                partition_mapping=node.partition_mappings.get(key),
            )
            for key in sorted(node.deps - set(node.inputs.values()))
        ],
        group_name=options.group,
        pool=options.pool,
        description=options.description,
        metadata=metadata,
        io_manager_key=WAREHOUSE_IO_MANAGER_KEY if stores_table else None,
        dagster_type=dg.Any if stores_table else None,
        op_tags={"compute_type": "sql" if declaration.concept == "model" else "python"},
        partitions_def=node.partitions,
        backfill_policy=node.policy,
        retry_policy=options.retry_policy,
    )(dagster_compute(declaration))


def _validate_op_names(assets: Mapping[str, dg.AssetsDefinition], registry: Registry) -> None:
    names: dict[str, dg.AssetsDefinition] = {}
    for key, asset in sorted(assets.items()):
        name = asset.node_def.name
        if name in names and names[name] is not asset:
            registry.issue(
                "duplicate_key",
                f"Generated native operation name {name!r} collides; choose a distinct asset key.",
                asset=key,
            )
        names[name] = asset
    registry.raise_errors()


def _compile_checks(
    checks: Sequence[CheckDeclaration | dg.AssetChecksDefinition], registry: Registry
) -> list[dg.AssetChecksDefinition]:
    result: list[dg.AssetChecksDefinition] = []
    identities: set[tuple[str, str]] = set()
    for declaration in checks:
        native = (
            _compile_check(declaration, registry)
            if isinstance(declaration, CheckDeclaration)
            else declaration
        )
        if native is None:
            continue
        for key in native.check_keys:
            identity = (key.asset_key.to_user_string(), key.name)
            if identity in identities:
                registry.issue(
                    "duplicate_key",
                    f"Check {key.name!r} is registered more than once.",
                    asset=identity[0],
                )
            identities.add(identity)
        result.append(native)
    registry.raise_errors()
    return result


def _compile_check(
    declaration: CheckDeclaration, registry: Registry
) -> dg.AssetChecksDefinition | None:
    target = registry.reference(declaration.asset, parameter=f"checks.{declaration.name}.asset")
    if target is None:
        return None
    node = registry.nodes[target]
    if isinstance(node.registered, AssetDeclaration) and node.registered.concept == "destination":
        registry.issue(
            "invalid_option",
            f"Check {declaration.name!r} targets a destination, which stores no table to check.",
            asset=target,
        )
        return None
    parameter = declaration.signature.inputs[0]
    input_key = (
        registry.reference(declaration.inputs[parameter], asset=target, parameter=parameter)
        if parameter in declaration.inputs
        else registry.infer(parameter, asset=target)
    )
    if input_key != target:
        registry.issue(
            "invalid_option",
            f"Check {declaration.name!r} must load only its target table {target}.",
            asset=target,
        )
        return None
    if node.partitions is not None and node.policy is not None:
        registry.issue(
            "unsupported_check_scope",
            f"Check {declaration.name!r} targets a batched asset. Per-date "
            f"checks require s.PerPartitionBackfillPolicy() on the target; "
            f"range runs cannot record a result for each date.",
            asset=target,
        )
        return None
    return dg.asset_check(
        asset=node.key,
        name=declaration.name,
        description=declaration.description,
        op_tags={"compute_type": "sql"},
        partitions_def=node.partitions,
    )(dagster_compute(declaration))
