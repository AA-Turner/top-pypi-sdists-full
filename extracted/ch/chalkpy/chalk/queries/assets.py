from __future__ import annotations

import asyncio
import dataclasses
import inspect
import os
from datetime import datetime
from typing import TYPE_CHECKING, Any, Callable, Collection, Iterable, Mapping, Sequence, cast

from chalk.queries._schedule_entity_name import validate_schedule_entity_name
from chalk.queries.partitions import PartitionWindow, TimeWindowPartitions
from chalk.workflows import task, workflow

if TYPE_CHECKING:
    from chalk.client import ChalkClient
    from chalk.client.models import FeatureReference, ResourceRequests
    from chalk.features.tag import EnvironmentId
    from chalk.workflows._remote import WorkflowRunHandle

PARTITION_KEY_COLUMN = "partition_key"
"""The column of an asset's Iceberg table that holds each row's partition key.

The table is partitioned by the identity of this column, and materializing a partition
replaces every row that carries its key.
"""

MATERIALIZE_ASSETS_WORKFLOW = "chalk_materialize_assets"
"""The name of the workflow that materializes partitions of dataset assets."""

ASSET_PARTITIONS_WORKFLOW = "chalk_asset_partitions"
"""The name of the workflow that lists the partitions present in an asset's Iceberg table."""

DESCRIBE_ASSETS_WORKFLOW = "chalk_describe_assets"
"""The name of the workflow that describes the dataset assets of a deployment."""

DESCRIBE_ASSET_WORKFLOW = "chalk_describe_asset"
"""The name of the workflow that describes one dataset asset and its materialized partitions."""

DATASET_BUCKET_ENV_VAR = "PARQUET_DATASET_STORAGE_BUCKET"
"""Set in the data plane to the environment's dataset bucket, e.g. `gs://my-env-datasets`."""

_ICEBERG_SCHEME_PREFIX = "iceberg+"


@dataclasses.dataclass(frozen=True)
class AssetContext:
    """What an asset's spine function sees while one partition is materialized."""

    asset: DatasetAsset
    window: PartitionWindow

    @property
    def partition_key(self) -> str:
        return self.window.key


_ASSET_CONTROLLED_QUERY_KWARGS = frozenset(
    {"input", "input_sql", "spine_sql_query", "output", "write_to", "wait", "show_progress", "environment", "branch"}
)
"""`offline_query` arguments that an `AssetQuery` cannot set.

Chalk sets these for every partition: the input must be SQL so that the partition key can
be added to it, the output must include the partition key, the output must be committed to
the asset's table, and the workflow must wait for the commit before the next partition.
"""


class AssetQuery:
    def __init__(self, input_sql: str, **offline_query_kwargs: Any):
        """The offline query that materializes one partition of a dataset asset.

        Return an `AssetQuery` from an asset's spine instead of a SQL string to pass
        arguments of `ChalkClient.offline_query` that `DatasetAsset` does not have,
        such as `num_shards` or `completion_deadline`. They override the asset's own
        settings for that partition.

        Parameters
        ----------
        input_sql
            The Chalk SQL query whose rows are the inputs of the partition's offline
            query, as a spine function would return it.
        **offline_query_kwargs
            Arguments of `ChalkClient.offline_query`. Chalk sets `input`, `input_sql`,
            `spine_sql_query`, `output`, `write_to`, `wait`, `show_progress`,
            `environment`, and `branch` itself, so these are rejected. Keys of
            `query_context` that start with `chalk_` are also set by Chalk.

        Examples
        --------
        >>> from chalk.queries import AssetContext, AssetQuery, DailyPartitions, dataset_asset
        >>> @dataset_asset(partitions=DailyPartitions(start="2026-01-01"), output=[User.id, User.score])
        ... def daily_scores(ctx: AssetContext) -> AssetQuery:
        ...     return AssetQuery(
        ...         f"SELECT id AS \"user.id\" FROM pg.public.users WHERE day = '{ctx.partition_key}'",
        ...         num_shards=8,
        ...         max_retries=2,
        ...     )
        """
        super().__init__()
        if not isinstance(input_sql, str):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"`AssetQuery` takes the input SQL as a string, not {type(input_sql).__name__}.")
        controlled = sorted(_ASSET_CONTROLLED_QUERY_KWARGS.intersection(offline_query_kwargs))
        if controlled:
            raise ValueError(
                "`AssetQuery` cannot set "
                + ", ".join(f"`{k}`" for k in controlled)
                + ": Chalk sets these for every partition of a dataset asset."
            )
        unknown = sorted(set(offline_query_kwargs) - _offline_query_parameters())
        if unknown:
            raise TypeError(
                "`AssetQuery` got arguments that `ChalkClient.offline_query` does not take: "
                + ", ".join(f"`{k}`" for k in unknown)
                + "."
            )
        query_context = offline_query_kwargs.get("query_context")
        if query_context is not None and not isinstance(query_context, Mapping):
            raise TypeError("`AssetQuery` takes `query_context` as a mapping.")
        self.input_sql = input_sql
        self.offline_query_kwargs: dict[str, Any] = dict(offline_query_kwargs)

    def __repr__(self) -> str:
        return f"AssetQuery(input_sql={self.input_sql!r}, **{self.offline_query_kwargs!r})"


def _offline_query_parameters() -> frozenset[str]:
    from chalk.client.client import ChalkClient

    return frozenset(inspect.signature(ChalkClient.offline_query).parameters) - {"self"}


class DatasetAsset:
    def __init__(
        self,
        name: str,
        partitions: TimeWindowPartitions,
        output: Collection[FeatureReference],
        spine: Callable[[AssetContext], str | AssetQuery],
        deps: Sequence[DatasetAsset] = (),
        table: str | None = None,
        dataset_name: str | None = None,
        description: str | None = None,
        owner: str | None = None,
        recompute_features: bool | Collection[FeatureReference] = True,
        tags: Collection[str] | None = None,
        required_resolver_tags: Collection[str] | None = None,
        planner_options: Mapping[str, str | int | bool] | None = None,
        resources: ResourceRequests | None = None,
        store_online: bool = False,
        store_offline: bool = False,
    ):
        """A dataset, partitioned by time, where each partition is produced by an offline query.

        The asset's data lives in one Iceberg table, partitioned by the `partition_key`
        column. Materializing a partition runs an offline query whose inputs come from
        `spine`, and commits its output to the table as one snapshot that replaces the
        rows of that partition. Materialization is orchestrated by the environment's
        workflow orchestrator, so it runs in the data plane, not in the calling process.

        Parameters
        ----------
        name
            A unique name for the asset.
        partitions
            How the asset is partitioned, e.g. `DailyPartitions(start="2026-01-01")`.
        output
            The features each partition computes.
        spine
            A function from an `AssetContext` to a Chalk SQL query. The query's rows
            are the inputs (`input_sql`) of the partition's offline query. It may
            output a `__ts__` column to set the observation time of each row. To pass
            other arguments of `ChalkClient.offline_query` for the partition, return
            an `AssetQuery` instead of a string.
        deps
            Assets that must be materialized before this one. They must share this
            asset's `partitions`: partition `k` of this asset follows partition `k`
            of each dependency.
        table
            Where the asset's Iceberg table lives. Either a table root such as
            `s3://bucket/path/my_asset`, or an `iceberg+...` destination as accepted
            by `offline_query(write_to=...)` to use a Glue or REST catalog. Defaults
            to `chalk_assets/<name>` in the environment's dataset bucket.
        dataset_name
            The dataset that each partition's offline query is recorded under.
            Defaults to `name`.
        description
            A description of the asset.
        owner
            The owner of the asset, e.g. a Slack username or email address.
        recompute_features
            Whether resolvers run to compute the outputs, or the outputs are read from the
            offline store. Assets recompute by default, since their purpose is to produce data.
        tags
            Allows selecting resolvers with these tags.
        required_resolver_tags
            Requires that resolvers have these tags.
        planner_options
            Options passed to the planner for every partition.
        resources
            Resources requested for every partition's offline query.
        store_online
            Whether partitions also write their outputs to the online store.
        store_offline
            Whether partitions also write their outputs to the offline store.

        Examples
        --------
        >>> from chalk.queries import AssetContext, DailyPartitions, DatasetAsset
        >>> def spine(ctx: AssetContext) -> str:
        ...     return f"SELECT id AS \\"user.id\\" FROM pg.public.users WHERE day = '{ctx.partition_key}'"
        >>> daily_users = DatasetAsset(
        ...     name="daily_users",
        ...     partitions=DailyPartitions(start="2026-01-01"),
        ...     output=[User.id, User.score],
        ...     spine=spine,
        ... )
        >>> daily_users.materialize(client, ["2026-10-01"])
        """
        super().__init__()
        name_err = validate_schedule_entity_name(name, entity_noun="Dataset asset")
        if name_err is not None:
            raise ValueError(name_err)
        if len(output) == 0:
            raise ValueError(f"Dataset asset '{name}' has no outputs. At least one output is required.")
        if any(str(f) == PARTITION_KEY_COLUMN for f in output):
            raise ValueError(
                f"Dataset asset '{name}' lists '{PARTITION_KEY_COLUMN}' as an output. That column is added automatically."
            )
        for dep in deps:
            if not isinstance(dep, DatasetAsset):  # pyright: ignore[reportUnnecessaryIsInstance]
                raise TypeError(f"Dataset asset '{name}' lists {dep!r} in `deps`, which is not a `DatasetAsset`.")
            if dep.partitions != partitions:
                raise ValueError(
                    f"Dataset asset '{name}' depends on '{dep.name}', which is partitioned differently "
                    + f"({dep.partitions} vs {partitions}). Dependencies must share a partitioning."
                )

        frame = inspect.currentframe()
        assert frame is not None and frame.f_back is not None
        self.filename = frame.f_back.f_code.co_filename
        del frame

        existing = DATASET_ASSET_REGISTRY.get(name)
        if existing is not None and existing.filename != self.filename:
            raise ValueError(
                f"A dataset asset named '{name}' is already defined in {existing.filename}. Asset names must be unique."
            )

        self.name = name
        self.partitions = partitions
        self.output = [str(f) for f in output]
        self.spine = spine
        self.deps = tuple(deps)
        self.table = table
        self.dataset_name = name if dataset_name is None else dataset_name
        self.description = description
        self.owner = owner
        self.recompute_features = (
            recompute_features
            if recompute_features is True or recompute_features is False
            else [str(f) for f in recompute_features]
        )
        self.tags = None if tags is None else list(tags)
        self.required_resolver_tags = None if required_resolver_tags is None else list(required_resolver_tags)
        self.planner_options = None if planner_options is None else dict(planner_options)
        self.resources = resources
        self.store_online = store_online
        self.store_offline = store_offline

        DATASET_ASSET_REGISTRY[name] = self

    def __repr__(self) -> str:
        return f"DatasetAsset(name={self.name!r})"

    def table_location(self) -> str:
        """Where this asset's Iceberg table lives: a table root, or an `iceberg+...` destination.

        The default location is derived from the environment's dataset bucket, which is
        only known inside the data plane.
        """
        if self.table is not None:
            return self.table
        bucket = os.environ.get(DATASET_BUCKET_ENV_VAR)
        if not bucket or "://" not in bucket:
            raise ValueError(
                f"Dataset asset '{self.name}' has no `table`, and {DATASET_BUCKET_ENV_VAR} is not set to a bucket URI "
                + "to derive one from. Pass `table=` when defining the asset."
            )
        return f"{bucket.rstrip('/')}/chalk_assets/{self.name}"

    def write_to(self) -> str:
        """The `offline_query(write_to=...)` destination that commits one partition to the table."""
        location = self.table_location()
        if not location.startswith(_ICEBERG_SCHEME_PREFIX):
            location = f"iceberg+file+{location}"
        separator = "&" if "?" in location else "?"
        return (
            f"{location}{separator}partition=identity({PARTITION_KEY_COLUMN})"
            + f"&mode=merge&merge_keys={PARTITION_KEY_COLUMN}"
        )

    def partition_query(self, partition_key: str) -> AssetQuery:
        """What the spine returned for `partition_key`, with the partition key added to its SQL.

        The partition key column is what ties each row of the Iceberg table to its partition.
        """
        window = self.partitions.window(partition_key)
        result = self.spine(AssetContext(self, window))
        if isinstance(result, AssetQuery):
            query = result
        elif isinstance(result, str):  # pyright: ignore[reportUnnecessaryIsInstance]
            query = AssetQuery(result)
        else:
            raise TypeError(
                f"The spine of dataset asset '{self.name}' returned {type(result).__name__}. "
                + "It must return a Chalk SQL query or an `AssetQuery`."
            )
        sql = query.input_sql.strip().rstrip(";").strip()
        if "'" in window.key:
            raise ValueError(f"Partition key '{window.key}' contains a quote, which cannot be written into SQL.")
        return AssetQuery(
            f"SELECT chalk_asset_spine.*, '{window.key}' AS \"{PARTITION_KEY_COLUMN}\"\n"
            + f"FROM (\n{sql}\n) AS chalk_asset_spine",
            **query.offline_query_kwargs,
        )

    def partition_sql(self, partition_key: str) -> str:
        """The `input_sql` of the offline query that materializes `partition_key`."""
        return self.partition_query(partition_key).input_sql

    def describe(self) -> dict[str, Any]:
        """A JSON-serializable description of this asset's definition."""
        first = self.partitions.first_window()
        tz = first.start.tzinfo
        try:
            table: str | None = _redact(self.table_location())
        except ValueError:
            table = None
        return {
            "name": self.name,
            "description": self.description,
            "owner": self.owner,
            "output": list(self.output),
            "deps": [dep.name for dep in self.deps],
            "table": table,
            "dataset_name": self.dataset_name,
            "partitioning": {
                "start": first.start.isoformat(),
                "end": None if self.partitions.end is None else self.partitions.end.replace(tzinfo=tz).isoformat(),
                "period_seconds": self.partitions.period.total_seconds(),
                "timezone": self.partitions.timezone,
                "key_format": self.partitions.key_format,
            },
        }

    def materialize(
        self,
        client: ChalkClient,
        partition_keys: Sequence[str],
        *,
        include_upstream: bool = False,
        skip_materialized: bool = False,
        wait: bool = True,
        environment: EnvironmentId | None = None,
    ) -> dict[str, Any] | WorkflowRunHandle:
        """Materialize `partition_keys` of this asset. See `materialize_assets`."""
        return materialize_assets(
            client,
            [self],
            partition_keys,
            include_upstream=include_upstream,
            skip_materialized=skip_materialized,
            wait=wait,
            environment=environment,
        )

    def materialized_partitions(
        self,
        client: ChalkClient,
        *,
        environment: EnvironmentId | None = None,
    ) -> dict[str, int]:
        """The partitions present in this asset's Iceberg table, mapped to their row counts.

        The table is read in the data plane, by a workflow on the environment's
        workflow orchestrator. A partition whose query returned no rows is absent.
        """
        result = client.trigger_workflow(
            ASSET_PARTITIONS_WORKFLOW, {"asset": self.name}, environment=environment, wait=True
        )
        return dict(sorted(cast("Mapping[str, int]", result).items()))

    def missing_partitions(
        self,
        client: ChalkClient,
        *,
        start: str | None = None,
        end: str | None = None,
        environment: EnvironmentId | None = None,
    ) -> list[str]:
        """The complete partitions between `start` and `end` (inclusive) that are not in the table."""
        done = self.materialized_partitions(client, environment=environment)
        return [k for k in self.partitions.keys(start=start, end=end) if k not in done]


def dataset_asset(
    partitions: TimeWindowPartitions,
    output: Collection[FeatureReference],
    *,
    name: str | None = None,
    deps: Sequence[DatasetAsset] = (),
    table: str | None = None,
    dataset_name: str | None = None,
    description: str | None = None,
    owner: str | None = None,
    recompute_features: bool | Collection[FeatureReference] = True,
    tags: Collection[str] | None = None,
    required_resolver_tags: Collection[str] | None = None,
    planner_options: Mapping[str, str | int | bool] | None = None,
    resources: ResourceRequests | None = None,
    store_online: bool = False,
    store_offline: bool = False,
) -> Callable[[Callable[[AssetContext], str | AssetQuery]], DatasetAsset]:
    """Define a `DatasetAsset` whose spine for each partition comes from the decorated function.

    The asset is named after the function unless `name` is given. The remaining
    parameters are those of `DatasetAsset`.

    Examples
    --------
    >>> from chalk.queries import AssetContext, DailyPartitions, dataset_asset
    >>> daily = DailyPartitions(start="2026-01-01")
    >>> @dataset_asset(partitions=daily, output=[User.id, User.daily_spend])
    ... def daily_user_spend(ctx: AssetContext) -> str:
    ...     return f'''
    ...         SELECT DISTINCT user_id AS "user.id"
    ...         FROM pg.public.transactions
    ...         WHERE created_at >= '{ctx.window.start.isoformat()}'
    ...           AND created_at < '{ctx.window.end.isoformat()}'
    ...     '''
    """

    def decorator(fn: Callable[[AssetContext], str | AssetQuery]) -> DatasetAsset:
        return DatasetAsset(
            name=fn.__name__ if name is None else name,
            partitions=partitions,
            output=output,
            spine=fn,
            deps=deps,
            table=table,
            dataset_name=dataset_name,
            description=description if description is not None else inspect.getdoc(fn),
            owner=owner,
            recompute_features=recompute_features,
            tags=tags,
            required_resolver_tags=required_resolver_tags,
            planner_options=planner_options,
            resources=resources,
            store_online=store_online,
            store_offline=store_offline,
        )

    return decorator


def materialize_assets(
    client: ChalkClient,
    assets: Iterable[DatasetAsset],
    partition_keys: Sequence[str],
    *,
    include_upstream: bool = False,
    skip_materialized: bool = False,
    wait: bool = True,
    environment: EnvironmentId | None = None,
) -> dict[str, Any] | WorkflowRunHandle:
    """Materialize `partition_keys` of every asset in `assets`, dependencies first.

    This starts the `chalk_materialize_assets` workflow on the environment's workflow
    orchestrator. The workflow runs on the deployment's workflow workers, so the assets
    must be part of the active deployment. Each partition is one offline query, whose
    output is committed to the asset's Iceberg table. Partitions of one asset are
    materialized one at a time, because each is a commit to the same table. Assets
    that do not depend on each other are materialized concurrently.

    Parameters
    ----------
    client
        The client to start the workflow with.
    assets
        The assets to materialize.
    partition_keys
        The partitions to materialize, e.g. `daily.keys(start="2026-10-01")`.
    include_upstream
        Whether to also materialize every transitive dependency of `assets`.
    skip_materialized
        Whether to skip partitions that are already present in an asset's table.
    wait
        Whether to block until the workflow finishes.

    Returns
    -------
    dict[str, Any] | WorkflowRunHandle
        With `wait=True`, the workflow's result: `{"materialized": [...], "skipped": [...]}`,
        where each entry names an asset and a partition key. Otherwise, a handle to the run.
    """
    assets = list(assets)
    for asset in assets:
        for key in partition_keys:
            asset.partitions.window(key)
    return client.trigger_workflow(
        MATERIALIZE_ASSETS_WORKFLOW,
        {
            "assets": [a.name for a in assets],
            "partition_keys": list(partition_keys),
            "include_upstream": include_upstream,
            "skip_materialized": skip_materialized,
        },
        environment=environment,
        wait=wait,
    )


def _asset_named(name: str) -> DatasetAsset:
    asset = DATASET_ASSET_REGISTRY.get(name)
    if asset is None:
        raise LookupError(
            f"No dataset asset named '{name}' is defined in this deployment. "
            + f"Defined assets: {sorted(DATASET_ASSET_REGISTRY)}."
        )
    return asset


def _dependency_levels(assets: Sequence[DatasetAsset], include_upstream: bool) -> list[list[str]]:
    """Group `assets` into levels, where each asset's dependencies are in earlier levels.

    Dependencies outside `assets` are traversed for ordering, and kept only with
    `include_upstream`. Cycles are impossible: an asset's deps exist before it does.
    """
    requested = {a.name for a in assets}
    depth: dict[str, int] = {}
    by_name: dict[str, DatasetAsset] = {}

    def visit(asset: DatasetAsset) -> int:
        if asset.name not in depth:
            by_name[asset.name] = asset
            depth[asset.name] = 1 + max((visit(dep) for dep in asset.deps), default=-1)
        return depth[asset.name]

    for asset in assets:
        visit(asset)
    levels: list[list[str]] = [[] for _ in range(1 + max(depth.values(), default=-1))]
    for name, d in depth.items():
        if include_upstream or name in requested:
            levels[d].append(name)
    return [sorted(level) for level in levels if level]


@task(name="chalk_asset_plan", timeout="5m")
def plan_asset_materialization(
    assets: list[str],
    partition_keys: list[str] | None,
    start: str | None,
    end: str | None,
    include_upstream: bool,
) -> dict[str, Any]:
    """Validate the request against the deployed assets, order the assets by dependency, and
    resolve the partitions to materialize."""
    selected = [_asset_named(name) for name in assets]
    if len(selected) == 0:
        raise ValueError("No dataset assets were given to materialize.")
    levels = _dependency_levels(selected, include_upstream)
    if partition_keys is None:
        if start is None or end is None:
            raise ValueError("Give either `partition_keys`, or both `start` and `end`.")
        partition_keys = selected[0].partitions.keys_between(datetime.fromisoformat(start), datetime.fromisoformat(end))
    elif start is not None or end is not None:
        raise ValueError("Give either `partition_keys`, or `start` and `end`, not both.")
    for level in levels:
        for name in level:
            for key in partition_keys:
                _asset_named(name).partitions.window(key)
    return {"levels": levels, "partition_keys": partition_keys}


@task(name="chalk_asset_describe", timeout="30m", retries=2, retry_delay="10s")
def describe_asset(asset: str, include_partitions: bool) -> dict[str, Any]:
    """Describe an asset, optionally with the partitions present in its Iceberg table."""
    definition = _asset_named(asset)
    description = definition.describe()
    if include_partitions:
        partitions: list[dict[str, Any]] = []
        for key, num_rows in sorted(_read_partition_row_counts(definition).items()):
            window = definition.partitions.window(key)
            partitions.append(
                {
                    "partition_key": key,
                    "start": window.start.isoformat(),
                    "end": window.end.isoformat(),
                    "num_rows": num_rows,
                }
            )
        partitions.sort(key=lambda p: datetime.fromisoformat(p["start"]))
        description["partitions"] = partitions
    return description


@task(name="chalk_asset_names", timeout="5m")
def list_asset_names() -> list[str]:
    """The names of the dataset assets defined in this deployment."""
    return sorted(DATASET_ASSET_REGISTRY)


@task(name="chalk_asset_list_partitions", timeout="30m", retries=2, retry_delay="10s")
def list_asset_partitions(asset: str) -> dict[str, int]:
    """Read the asset's Iceberg table, and count the rows of each partition key in it."""
    return _read_partition_row_counts(_asset_named(asset))


@task(name="chalk_asset_materialize_partition", timeout="24h", retries=1, retry_delay="30s")
def materialize_asset_partition(asset: str, partition_key: str) -> dict[str, Any]:
    """Run the offline query for one partition, committing its output to the asset's Iceberg table."""
    from chalk.client import ChalkClient

    definition = _asset_named(asset)
    window = definition.partitions.window(partition_key)
    query = definition.partition_query(partition_key)
    # The asset's settings, then what the spine's `AssetQuery` overrides, then what Chalk controls.
    kwargs: dict[str, Any] = {
        "dataset_name": definition.dataset_name,
        "recompute_features": definition.recompute_features,
        "tags": definition.tags,
        "required_resolver_tags": definition.required_resolver_tags,
        "planner_options": definition.planner_options,
        "resources": definition.resources,
        "store_online": definition.store_online,
        "store_offline": definition.store_offline,
        **query.offline_query_kwargs,
    }
    kwargs["query_context"] = {
        **(query.offline_query_kwargs.get("query_context") or {}),
        "chalk_asset": definition.name,
        "chalk_partition_key": window.key,
        "chalk_partition_start": window.start.isoformat(),
        "chalk_partition_end": window.end.isoformat(),
    }
    dataset = ChalkClient().offline_query(
        input_sql=query.input_sql,
        output=[*definition.output, PARTITION_KEY_COLUMN],
        write_to=definition.write_to(),
        wait=True,
        show_progress=False,
        **kwargs,
    )
    errors = dataset.errors
    if errors:
        raise RuntimeError(
            f"Partition '{window.key}' of dataset asset '{definition.name}' failed: "
            + "; ".join(e.message for e in errors)
        )
    revision = dataset.revisions[-1]
    return {
        "asset": definition.name,
        "partition_key": window.key,
        "revision_id": str(revision.revision_id),
        "table": _redact(definition.table_location()),
    }


@workflow(name=MATERIALIZE_ASSETS_WORKFLOW)
async def materialize_assets_workflow(
    assets: list[str],
    partition_keys: list[str] | None = None,
    start: str | None = None,
    end: str | None = None,
    include_upstream: bool = False,
    skip_materialized: bool = False,
) -> dict[str, Any]:
    """Materialize partitions of dataset assets, dependencies first.

    The partitions are named either by `partition_keys`, or by `start` and `end`: ISO 8601
    timestamps, where every partition that overlaps `[start, end)` is materialized.
    """
    plan = await plan_asset_materialization(assets, partition_keys, start, end, include_upstream)
    keys: list[str] = plan["partition_keys"]
    materialized: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    async def materialize_one_asset(asset: str) -> None:
        done = await list_asset_partitions(asset) if skip_materialized else {}
        # One at a time: every partition is a commit to the same Iceberg table.
        for key in keys:
            if key in done:
                skipped.append({"asset": asset, "partition_key": key})
                continue
            materialized.append(await materialize_asset_partition(asset, key))

    for level in plan["levels"]:
        await asyncio.gather(*(materialize_one_asset(asset) for asset in level))
    return {"materialized": materialized, "skipped": skipped}


@workflow(name=ASSET_PARTITIONS_WORKFLOW)
async def asset_partitions_workflow(asset: str) -> dict[str, int]:
    """List the partitions present in a dataset asset's Iceberg table, with their row counts."""
    return await list_asset_partitions(asset)


@workflow(name=DESCRIBE_ASSETS_WORKFLOW)
async def describe_assets_workflow() -> list[dict[str, Any]]:
    """Describe every dataset asset defined in the deployment, without reading their tables."""
    names = await list_asset_names()
    return list(await asyncio.gather(*(describe_asset(name, False) for name in names)))


@workflow(name=DESCRIBE_ASSET_WORKFLOW)
async def describe_asset_workflow(asset: str) -> dict[str, Any]:
    """Describe a dataset asset, with the partitions present in its Iceberg table."""
    return await describe_asset(asset, True)


def _read_partition_row_counts(asset: DatasetAsset) -> dict[str, int]:
    """Count the rows of each partition key in the asset's Iceberg table. Runs in the data plane."""
    try:
        from chalkdf import DataFrame  # pyright: ignore[reportMissingImports]
    except ImportError:
        raise RuntimeError(
            "Reading a dataset asset's Iceberg table needs `chalkdf`, which is available in the Chalk data plane."
        ) from None
    from chalk.features import _

    location = asset.table_location()
    if location.startswith(_ICEBERG_SCHEME_PREFIX):
        raise NotImplementedError(
            f"Dataset asset '{asset.name}' uses the catalog destination '{_redact(location)}'. "
            + "Listing partitions is only supported for assets stored at a table root."
        )
    try:
        counts = (
            DataFrame.scan_iceberg(location, storage_options={"catalog": "file"})
            .agg([PARTITION_KEY_COLUMN], _.count().alias("num_rows"))
            .to_arrow()
            .to_pydict()
        )
    except Exception as e:
        if _is_missing_table_error(e):
            return {}
        raise
    return {str(k): int(n) for k, n in zip(counts[PARTITION_KEY_COLUMN], counts["num_rows"])}


def _is_missing_table_error(e: Exception) -> bool:
    message = str(e).lower()
    return any(
        s in message
        for s in (
            "no iceberg metadata files found",
            "not found",
            "does not exist",
            "no such file",
            "nosuchtable",
            "no such table",
        )
    )


def _redact(location: str) -> str:
    """Drop the query string of a table location, which may carry catalog credentials."""
    return location.split("?", 1)[0]


DATASET_ASSET_REGISTRY: dict[str, DatasetAsset] = {}

__all__ = (
    "ASSET_PARTITIONS_WORKFLOW",
    "AssetContext",
    "DATASET_ASSET_REGISTRY",
    "DESCRIBE_ASSETS_WORKFLOW",
    "DESCRIBE_ASSET_WORKFLOW",
    "DatasetAsset",
    "MATERIALIZE_ASSETS_WORKFLOW",
    "PARTITION_KEY_COLUMN",
    "asset_partitions_workflow",
    "dataset_asset",
    "describe_asset_workflow",
    "describe_assets_workflow",
    "materialize_assets",
    "materialize_assets_workflow",
)
