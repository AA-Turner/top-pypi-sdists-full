"""Declarations carry author intent; compilation owns graph resolution."""

import inspect
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any

import dagster as dg
import ibis

from segmentstream._ingestion import ResourceSchema, SchemaEvolution
from segmentstream._ingestion._resource import _normalize_primary_key, _normalize_schema
from segmentstream._ingestion._snapshot import SNAPSHOT_SCHEMA
from segmentstream._runtime_requirements import runtime_requirements
from segmentstream.authoring._allow_failure import AllowFailure
from segmentstream.authoring._errors import AuthoringError, invalid
from segmentstream.authoring._ingestion_modes import (
    Historical,
    IngestionModeChoice,
    Latest,
    SnapshotHistory,
)
from segmentstream.authoring._options import (
    MISSING,
    Missing,
    PartitionChoice,
    Partitioning,
    Tier,
)
from segmentstream.authoring._schemas import require_model_schema
from segmentstream.authoring._signatures import FunctionSignature, inspect_function
from segmentstream.authoring._storage import TableStorage, validate_storage
from segmentstream.warehouse._configuration import require_warehouse_identifier

AUTHORING_METADATA_KEY = "segmentstream/authoring"
POOL_LIMITS_METADATA_KEY = "segmentstream/pool_limits"
ENGINE_METADATA_KEY = "segmentstream/engine"

_GROUP_SEGMENT = re.compile(r"[A-Za-z0-9_]+")
_MAXIMUM_GROUP_SEGMENTS = 6
_MAXIMUM_GROUP_LENGTH = 200
_POOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
LEGACY_GROUPS = ("ingestion", "transformation")


def require_group_path(value: str) -> str:
    """Validate a lineage group: 1-6 '/'-separated identifier segments."""
    segments = value.split("/") if isinstance(value, str) else []
    if (
        not segments
        or len(segments) > _MAXIMUM_GROUP_SEGMENTS
        or len(value) > _MAXIMUM_GROUP_LENGTH
        or any(_GROUP_SEGMENT.fullmatch(segment) is None for segment in segments)
    ):
        raise invalid(
            "group must be 1-6 '/'-separated segments of letters, digits, and "
            "underscores, at most 200 characters, such as 'google_ads/pmax'.",
            parameter="group",
        )
    return value


def require_pool_name(value: str) -> str:
    """Validate a concurrency pool name with the connection-key shape."""
    if not isinstance(value, str) or _POOL_NAME.fullmatch(value) is None:
        raise invalid(
            "pool must start with a lowercase letter and contain only lowercase "
            "letters, digits, and underscores, at most 64 characters, such as 'meta_ads'.",
            parameter="pool",
        )
    return value


@dataclass(frozen=True)
class AssetOptions:
    partitioning: PartitionChoice
    inputs: Mapping[str, "AssetReference | AllPartitions"]
    deps: tuple["Dependency", ...]
    group: str
    pool: str | None
    description: str | None
    connections: tuple[str, ...]
    secrets: tuple[str, ...]
    retry_policy: dg.RetryPolicy | None
    metadata: Mapping[str, Any]
    storage: TableStorage | None = None


@dataclass(frozen=True)
class IngestionOptions:
    schema: ibis.Schema | None
    primary_key: tuple[str, ...]
    schema_evolution: SchemaEvolution | Missing
    mode: IngestionModeChoice | None = None


@dataclass(frozen=True, eq=False)
class AssetDeclaration:
    key: dg.AssetKey
    # Destinations write to a connection, not to a warehouse dataset, and have no tier.
    tier: Tier | None
    concept: str
    function: Callable[..., Any]
    signature: FunctionSignature
    options: AssetOptions
    source: str
    ingestion: IngestionOptions | None = None
    model_schema: ibis.Schema | None = None
    # The connection key a destination delivers to; None for one that reads a workspace secret
    # instead (@legacy pipeline.get-secret).
    destination: str | None = None


@dataclass(frozen=True, eq=False)
class ExternalTable:
    key: dg.AssetKey
    tier: Tier
    partitioning: PartitionChoice
    description: str | None
    group: str | None


type AssetReference = (
    AssetDeclaration | ExternalTable | dg.AssetsDefinition | dg.AssetSpec | dg.SourceAsset | str
)


@dataclass(frozen=True)
class AllPartitions:
    """Read all retained rows of an input, independently of the consumer's run dates."""

    asset: AssetReference


#: An entry of ``deps=``: an asset to run after, or ``s.AllowFailure(asset)`` to run after it
#: has ended in the run even if it failed.
type Dependency = AssetReference | AllowFailure[Any]


@dataclass(frozen=True, eq=False)
class CheckDeclaration:
    function: Callable[..., Any]
    signature: FunctionSignature
    asset: AssetReference
    name: str
    description: str | None
    inputs: Mapping[str, AssetReference]
    source: str


@dataclass(frozen=True, eq=False)
class JobDeclaration:
    name: str
    assets: tuple[AssetReference, ...]
    include_upstream: bool
    allow_app_runs: bool
    config: Mapping[str, dg.Config | Mapping[str, Any]]
    description: str | None


def _identity(
    tier: Tier | Missing, key: str, partitioning: PartitionChoice | Missing
) -> tuple[Tier, PartitionChoice, dg.AssetKey]:
    if not isinstance(tier, Tier):
        raise invalid(
            "tier requires s.Tier.Bronze, s.Tier.Silver, or s.Tier.Gold.", parameter="tier"
        )
    if partitioning is not Partitioning.Unpartitioned and not isinstance(
        partitioning, Partitioning.Daily
    ):
        raise invalid(
            "partitioning is required: use s.Partitioning.Unpartitioned or "
            "s.Partitioning.Daily(...).",
            parameter="partitioning",
        )
    try:
        require_warehouse_identifier(key, description="table key")
    except ValueError as error:
        raise invalid(str(error), parameter="key") from error
    return tier, partitioning, dg.AssetKey([tier.value, key])


DESTINATION_NAMESPACE = "destinations"


def _destination_identity(
    key: str, partitioning: PartitionChoice | Missing
) -> tuple[PartitionChoice, dg.AssetKey]:
    if partitioning is not Partitioning.Unpartitioned and not isinstance(
        partitioning, Partitioning.Daily
    ):
        raise invalid(
            "partitioning is required: use s.Partitioning.Unpartitioned or "
            "s.Partitioning.Daily(...).",
            parameter="partitioning",
        )
    try:
        require_warehouse_identifier(key, description="destination key")
    except ValueError as error:
        raise invalid(str(error), parameter="key") from error
    return partitioning, dg.AssetKey([DESTINATION_NAMESPACE, key])


def _source(function: Callable[..., Any]) -> str:
    code = getattr(function, "__code__", None)
    line = code.co_firstlineno if code else "?"
    return f"{inspect.getsourcefile(function)}:{line} ({function.__qualname__})"


@contextmanager
def _declaration_context(
    function: Callable[..., Any],
    tier: Tier | Missing,
    key: str | None,
) -> Iterator[None]:
    try:
        yield
    except (AuthoringError, ValueError, TypeError) as error:
        issues = error.issues if isinstance(error, AuthoringError) else invalid(str(error)).issues
        asset_key = (
            f"{tier.value}/{key or function.__name__}"
            if isinstance(tier, Tier)
            else function.__name__
        )
        raise AuthoringError(
            [replace(issue, asset_key=asset_key, source=_source(function)) for issue in issues]
        ) from error


def _sequence[T](value: Sequence[T], name: str) -> tuple[T, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise invalid(f"{name} must be a sequence, such as a tuple or list.", parameter=name)
    return tuple(value)


def _resolve_group(group: str | None, connections: tuple[str, ...], fallback: str) -> str:
    if group is not None:
        return require_group_path(group)
    return connections[0] if connections else fallback


def freeze_metadata(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: freeze_metadata(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze_metadata(item) for item in value)
    return deepcopy(value)


def thaw_metadata(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: thaw_metadata(item) for key, item in value.items()}
    if isinstance(value, tuple) and not isinstance(value, dg.MetadataValue):
        return [thaw_metadata(item) for item in value]
    return value


def _options(options: AssetOptions) -> AssetOptions:
    if any(not isinstance(key, str) for key in options.metadata):
        raise invalid("metadata keys must be strings.", parameter="metadata")
    reserved = [
        key
        for key in options.metadata
        if key.startswith("segmentstream/") or key.startswith("dagster/")
    ]
    if reserved:
        raise invalid(
            f"metadata cannot override SDK-owned keys: {', '.join(sorted(reserved))}.",
            parameter="metadata",
        )
    runtime_requirements(connections=options.connections, secrets=options.secrets)
    _validate_allow_failure(options)
    if options.retry_policy is not None and not isinstance(options.retry_policy, dg.RetryPolicy):
        raise invalid("retry_policy must be s.RetryPolicy or None.")
    require_group_path(options.group)
    if options.pool is not None:
        require_pool_name(options.pool)
    return replace(
        options,
        inputs=MappingProxyType(dict(options.inputs)),
        metadata=MappingProxyType(
            {key: freeze_metadata(value) for key, value in options.metadata.items()}
        ),
    )


def _validate_allow_failure(options: AssetOptions) -> None:
    """One form per case: an argument's annotation, or a ``deps=`` entry; never ``inputs=``."""
    for name, reference in sorted(options.inputs.items()):
        wrapped = reference.asset if isinstance(reference, AllPartitions) else reference
        if isinstance(wrapped, AllowFailure):
            raise invalid(
                f"inputs= only names the table {name!r} reads; to run after its failure, "
                f"annotate the argument instead: {name}: s.AllowFailure[ir.Table].",
                parameter="inputs",
            )
    for dependency in options.deps:
        if isinstance(dependency, AllowFailure) and isinstance(
            dependency.asset, (AllowFailure, AllPartitions)
        ):
            raise invalid(
                "s.AllowFailure in deps= wraps one asset: a declaration or a 'tier/table' key.",
                parameter="deps",
            )


def _ingestion_options(
    schema: ResourceSchema | Missing,
    primary_key: Sequence[str],
    schema_evolution: SchemaEvolution | Missing,
    *,
    sql: bool = False,
) -> IngestionOptions:
    if schema_evolution is not MISSING and not isinstance(schema_evolution, SchemaEvolution):
        raise invalid("schema_evolution must use s.SchemaEvolution.", parameter="schema_evolution")
    if schema is MISSING:
        if primary_key:
            raise invalid("primary_key requires an explicit row schema.", parameter="primary_key")
        return IngestionOptions(None, (), schema_evolution)
    try:
        normalized = (
            require_model_schema(schema, Partitioning.Unpartitioned)
            if sql
            else _normalize_schema(schema)
        )
        return IngestionOptions(
            normalized, _normalize_primary_key(primary_key, normalized), schema_evolution
        )
    except (ValueError, TypeError) as error:
        raise invalid(str(error), parameter="schema") from error


def _validate_ingestion(
    signature: FunctionSignature, ingestion: IngestionOptions, partitioning: PartitionChoice
) -> None:
    if ingestion.mode is not None:
        if ingestion.schema is None or (
            signature.result == "table"
            and not (isinstance(ingestion.mode, Historical) and not ingestion.mode.replace_by)
        ):
            raise invalid("Explicit ingestion modes require schema-declared row ingestion.")
        if isinstance(ingestion.mode, SnapshotHistory) and any(
            name.casefold() in SNAPSHOT_SCHEMA for name in ingestion.schema.names
        ):
            raise invalid("Snapshot metadata columns are SDK-owned; declare source fields only.")
        for column in ingestion.mode.replace_by:
            if column not in ingestion.schema or not (
                ingestion.schema[column].is_string() or ingestion.schema[column].is_integer()
            ):
                raise invalid("Replacement scope columns must be declared STRING or INT64 fields.")
    if signature.result == "rows" and ingestion.schema is None:
        raise invalid(
            "Row ingestion requires an explicit schema; no rows are sampled.", parameter="schema"
        )
    if signature.result == "table" and (
        ingestion.primary_key or ingestion.schema_evolution is not MISSING
    ):
        raise invalid(
            "primary_key and schema_evolution are row-loading options; an "
            "Ibis table uses table replacement."
        )
    if ingestion.schema is not None and isinstance(partitioning, Partitioning.Daily):
        column = partitioning.column
        if column not in ingestion.schema or not ingestion.schema[column].is_date():
            raise invalid(
                f"Daily ingestion schema must contain DATE column {column!r}.", parameter="schema"
            )


def _decorate(
    function: Callable[..., Any],
    *,
    concept: str,
    tier: Tier | Missing,
    key: str | None,
    options: AssetOptions,
    ingestion: IngestionOptions | None,
    model_schema: ibis.Schema | None = None,
) -> AssetDeclaration:
    source = _source(function)
    try:
        resolved_tier, partitioning, asset_key = _identity(
            tier, key if key is not None else function.__name__, options.partitioning
        )
        options = _options(options)
        signature = inspect_function(function, concept)
        unknown = set(options.inputs) - set(signature.inputs)
        if unknown:
            raise invalid(
                f"inputs names non-table parameters: {', '.join(sorted(unknown))}.",
                parameter="inputs",
            )
        if ingestion is not None:
            _validate_ingestion(signature, ingestion, partitioning)
        return AssetDeclaration(
            asset_key,
            resolved_tier,
            concept,
            function,
            signature,
            options,
            source,
            ingestion,
            model_schema,
        )
    except AuthoringError as error:
        raise AuthoringError(
            [
                replace(
                    issue,
                    asset_key=f"{tier.value}/{key or function.__name__}"
                    if isinstance(tier, Tier)
                    else function.__name__,
                    source=source,
                )
                for issue in error.issues
            ]
        ) from error


def model(
    *,
    tier: Tier | Missing = MISSING,
    partitioning: PartitionChoice | Missing = MISSING,
    schema: ResourceSchema | Missing = MISSING,
    storage: TableStorage | None = None,
    key: str | None = None,
    inputs: Mapping[str, AssetReference | AllPartitions] | None = None,
    deps: Sequence[Dependency] = (),
    group: str | None = None,
    pool: str | None = None,
    description: str | None = None,
    connections: Sequence[str] = (),
    secrets: Sequence[str] = (),
    retry_policy: dg.RetryPolicy | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> Callable[[Callable[..., Any]], AssetDeclaration]:
    """Declare a warehouse SQL model with an explicit output schema.

    The lineage group defaults to the first declared connection key, falling
    back to "transformation". Use '/'-separated segments such as
    group="google_ads/pmax" to nest the asset in the lineage UI.
    Assign a concurrency pool with pool="meta_ads" and declare its limit in
    s.definitions(pools=...).
    """

    def decorate(function: Callable[..., Any]) -> AssetDeclaration:
        with _declaration_context(function, tier, key):
            _, choice, _ = _identity(
                tier, key if key is not None else function.__name__, partitioning
            )
            declared_connections = _sequence(connections, "connections")
            declared_schema = require_model_schema(schema, choice)
            validate_storage(storage, declared_schema, choice)
            options = AssetOptions(
                choice,
                inputs or {},
                _sequence(deps, "deps"),
                _resolve_group(group, declared_connections, "transformation"),
                pool,
                description or inspect.getdoc(function),
                declared_connections,
                _sequence(secrets, "secrets"),
                retry_policy,
                metadata or {},
                storage=storage,
            )
            return _decorate(
                function,
                concept="model",
                tier=tier,
                key=key,
                options=options,
                ingestion=None,
                model_schema=declared_schema,
            )

    return decorate


def ingestion(
    *,
    tier: Tier | Missing = MISSING,
    partitioning: PartitionChoice | Missing = MISSING,
    mode: IngestionModeChoice | None = None,
    key: str | None = None,
    inputs: Mapping[str, AssetReference] | None = None,
    deps: Sequence[Dependency] = (),
    group: str | None = None,
    pool: str | None = None,
    description: str | None = None,
    connections: Sequence[str] = (),
    secrets: Sequence[str] = (),
    retry_policy: dg.RetryPolicy | None = None,
    metadata: Mapping[str, Any] | None = None,
    schema: ResourceSchema | Missing = MISSING,
    primary_key: Sequence[str] = (),
    schema_evolution: SchemaEvolution | Missing = MISSING,
) -> Callable[[Callable[..., Any]], AssetDeclaration]:
    """Declare source ingestion returning an Ibis table or yielding schema-checked rows.

    The lineage group defaults to the first declared connection key, falling
    back to "ingestion". Use '/'-separated segments such as
    group="google_ads/pmax" to nest the asset in the lineage UI.
    Assign a concurrency pool with pool="meta_ads" and declare its limit in
    s.definitions(pools=...).
    """

    def decorate(function: Callable[..., Any]) -> AssetDeclaration:
        with _declaration_context(function, tier, key):
            resolved_partitioning = partitioning
            if mode is not None:
                if not isinstance(mode, (Latest, Historical, SnapshotHistory)):
                    raise invalid("mode must use s.IngestionMode.")
                if partitioning is not MISSING:
                    raise invalid("Use mode instead of a separate partitioning argument.")
                resolved_partitioning = (
                    mode.partitioning
                    if isinstance(mode, Historical)
                    else Partitioning.Unpartitioned
                )
            _, choice, _ = _identity(
                tier, key if key is not None else function.__name__, resolved_partitioning
            )
            declared_connections = _sequence(connections, "connections")
            options = AssetOptions(
                choice,
                inputs or {},
                _sequence(deps, "deps"),
                _resolve_group(group, declared_connections, "ingestion"),
                pool,
                description or inspect.getdoc(function),
                declared_connections,
                _sequence(secrets, "secrets"),
                retry_policy,
                metadata or {},
            )
            return _decorate(
                function,
                concept="ingestion",
                tier=tier,
                key=key,
                options=options,
                ingestion=replace(
                    _ingestion_options(schema, primary_key, schema_evolution, sql=False),
                    mode=mode,
                ),
            )

    return decorate


def destination(
    *,
    connection: str | None = None,
    partitioning: PartitionChoice | Missing = MISSING,
    key: str | None = None,
    inputs: Mapping[str, AssetReference | AllPartitions] | None = None,
    deps: Sequence[Dependency] = (),
    group: str | None = None,
    pool: str | None = None,
    description: str | None = None,
    secrets: Sequence[str] = (),
    retry_policy: dg.RetryPolicy | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> Callable[[Callable[..., Any]], AssetDeclaration]:
    """Declare a destination that sends warehouse rows to one connection and returns s.Delivery.

    A destination reads its input tables, writes to the connection, and stores no table; its
    key is 'destinations/<name>'. Jobs schedule it like any asset, and daily partitioning sends
    one day at a time. The lineage group defaults to the connection key.

    Deprecated: a destination without a connection, which calls its API with a workspace
    secret it declares in ``secrets`` and reads with ``s.get_secret``, works until 2027-01-19;
    its lineage group defaults to 'destinations'. Declare a connection instead.
    """

    def decorate(function: Callable[..., Any]) -> AssetDeclaration:
        name = key if key is not None else function.__name__
        source = _source(function)
        try:
            choice, asset_key = _destination_identity(name, partitioning)
            declared_secrets = _sequence(secrets, "secrets")
            if connection is None:
                # @legacy pipeline.get-secret: a destination that reads a workspace secret
                # instead of sending through a connection.
                if not declared_secrets:
                    raise invalid(
                        "connection is required: name the connection the destination sends "
                        "through, such as connection='hubspot'.",
                        parameter="connection",
                    )
            elif not isinstance(connection, str):
                raise invalid("connection must be one connection key.", parameter="connection")
            connections = () if connection is None else (connection,)
            options = _options(
                AssetOptions(
                    choice,
                    inputs or {},
                    _sequence(deps, "deps"),
                    _resolve_group(group, connections, DESTINATION_NAMESPACE),
                    pool,
                    description or inspect.getdoc(function),
                    connections,
                    declared_secrets,
                    retry_policy,
                    metadata or {},
                )
            )
            signature = inspect_function(function, "destination")
            unknown = set(options.inputs) - set(signature.inputs)
            if unknown:
                raise invalid(
                    f"inputs names non-table parameters: {', '.join(sorted(unknown))}.",
                    parameter="inputs",
                )
            if not signature.inputs:
                raise invalid("A destination requires at least one table input to send.")
            return AssetDeclaration(
                asset_key,
                None,
                "destination",
                function,
                signature,
                options,
                source,
                destination=connection,
            )
        except (AuthoringError, ValueError, TypeError) as error:
            issues = (
                error.issues if isinstance(error, AuthoringError) else invalid(str(error)).issues
            )
            raise AuthoringError(
                [
                    replace(issue, asset_key=f"{DESTINATION_NAMESPACE}/{name}", source=source)
                    for issue in issues
                ]
            ) from error

    return decorate


def external_table(
    *,
    tier: Tier | Missing = MISSING,
    key: str,
    partitioning: PartitionChoice | Missing = MISSING,
    description: str | None = None,
    group: str | None = None,
) -> ExternalTable:
    """Register an existing table without connecting to the warehouse."""
    resolved_tier, choice, asset_key = _identity(tier, key, partitioning)
    resolved_group = require_group_path(group) if group is not None else None
    return ExternalTable(asset_key, resolved_tier, choice, description, resolved_group)


def asset_check(
    *,
    asset: AssetReference,
    name: str | None = None,
    description: str | None = None,
    inputs: Mapping[str, AssetReference] | None = None,
) -> Callable[[Callable[..., Any]], CheckDeclaration]:
    """Declare a non-blocking warehouse check over one registered table."""

    def decorate(function: Callable[..., Any]) -> CheckDeclaration:
        signature = inspect_function(function, "check")
        if len(signature.inputs) != 1 or set(inputs or {}) - set(signature.inputs):
            raise invalid("A check requires exactly one table input: its target asset.")
        if any(isinstance(reference, AllowFailure) for reference in (inputs or {}).values()):
            raise invalid(
                "A check reads the table of the asset it checks, after that asset's step; "
                "s.AllowFailure does not apply to checks.",
                parameter="inputs",
            )
        check_name = name if name is not None else function.__name__
        if not isinstance(check_name, str) or not check_name.isidentifier():
            raise invalid("Check name must be an identifier.")
        return CheckDeclaration(
            function,
            signature,
            asset,
            check_name,
            description or inspect.getdoc(function),
            MappingProxyType(dict(inputs or {})),
            _source(function),
        )

    return decorate


def job(
    name: str,
    *,
    assets: Sequence[AssetReference],
    include_upstream: bool = False,
    allow_app_runs: bool = False,
    config: Mapping[str, dg.Config | Mapping[str, Any]] | None = None,
    description: str | None = None,
) -> JobDeclaration:
    """Declare an explicit named asset selection and optional typed defaults."""
    if not isinstance(name, str) or not name.isidentifier() or name.startswith("__ASSET_JOB"):
        raise invalid("Job name must be an identifier outside the __ASSET_JOB namespace.")
    if type(include_upstream) is not bool:
        raise invalid("include_upstream must be a boolean.")
    if type(allow_app_runs) is not bool:
        raise invalid("allow_app_runs must be a boolean.")
    return JobDeclaration(
        name,
        _sequence(assets, "assets"),
        include_upstream,
        allow_app_runs,
        MappingProxyType(deepcopy(dict(config or {}))),
        description,
    )
