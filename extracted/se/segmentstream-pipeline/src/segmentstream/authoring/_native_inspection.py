import importlib.metadata
import re
from collections.abc import Mapping
from typing import Any

import dagster as dg

from segmentstream._runtime_requirements import MAXIMUM_CAPABILITIES, requirements_from_metadata
from segmentstream.authoring._ad_hoc_execution import ad_hoc_execution
from segmentstream.authoring._compute_type import compute_type
from segmentstream.authoring._declarations import (
    AUTHORING_METADATA_KEY,
    ENGINE_METADATA_KEY,
    POOL_LIMITS_METADATA_KEY,
)
from segmentstream.authoring._options import Engine
from segmentstream.authoring._schedules import published_schedules

DATE_PARTITION_COLUMN_METADATA_KEY = "segmentstream/warehouse_date_partition_column"
WAREHOUSE_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,1023}$")
POOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def _metadata_text(value: object) -> object:
    return getattr(value, "value", value)


def _pool_limits(definitions: dg.Definitions) -> dict[str, int]:
    raw = _metadata_text(definitions.metadata.get(POOL_LIMITS_METADATA_KEY))
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError(f"{POOL_LIMITS_METADATA_KEY} must map pool names to positive integers")
    result: dict[str, int] = {}
    for name, limit in raw.items():
        if not isinstance(name, str) or POOL_NAME.fullmatch(name) is None:
            raise ValueError(f"Invalid concurrency pool name {name!r}")
        if type(limit) is not int or limit < 1:
            raise ValueError(f"Concurrency pool {name!r} limit must be a positive integer")
        result[name] = limit
    return dict(sorted(result.items()))


def _engine(definitions: dg.Definitions) -> str:
    """Native definitions without the SDK's assembly keep the Dagster engine.

    @legacy pipeline.dagster-engine
    """
    raw = _metadata_text(definitions.metadata.get(ENGINE_METADATA_KEY))
    if raw is None:
        return Engine.Dagster.value
    if not isinstance(raw, str) or raw not in {engine.value for engine in Engine}:
        raise ValueError(f"{ENGINE_METADATA_KEY} must name a supported engine")
    return raw


def _asset_pool(asset: dg.AssetSpec, node: Any, pool_limits: Mapping[str, int]) -> str | None:
    authoring = _metadata_text(asset.metadata.get(AUTHORING_METADATA_KEY))
    pool: str | None = None
    if isinstance(authoring, Mapping) and authoring.get("pool") is not None:
        pool = str(authoring["pool"])
    elif node.pools:
        if len(node.pools) > 1:
            raise ValueError(
                f"Asset {asset.key.to_user_string()} uses multiple concurrency pools; "
                "SegmentStream supports at most one pool per asset"
            )
        pool = next(iter(node.pools))
    if pool is not None and pool not in pool_limits:
        raise ValueError(
            f"Asset {asset.key.to_user_string()} references undeclared concurrency pool "
            f"{pool!r}; declare its limit with s.definitions(pools=...)"
        )
    return pool


def _daily_partitioning(
    partitions_def: dg.PartitionsDefinition,
    *,
    column: str | None = None,
) -> dict[str, object]:
    if not isinstance(partitions_def, dg.DailyPartitionsDefinition):
        raise ValueError(
            "SegmentStream supports only unpartitioned assets or "
            "Dagster DailyPartitionsDefinition assets"
        )
    if partitions_def.cron_schedule != "0 0 * * *" or partitions_def.fmt != "%Y-%m-%d":
        raise ValueError(
            "SegmentStream daily partitions must use midnight boundaries and "
            "YYYY-MM-DD partition keys"
        )
    if partitions_def.exclusions:
        raise ValueError("SegmentStream daily partitions do not support exclusions")
    boundaries = [partitions_def.start]
    if partitions_def.end is not None:
        boundaries.append(partitions_def.end)
    if any(
        (value.hour, value.minute, value.second, value.microsecond) != (0, 0, 0, 0)
        for value in boundaries
    ):
        raise ValueError("SegmentStream daily partition boundaries must be midnight")
    result: dict[str, object] = {
        "type": "daily",
        "startDate": partitions_def.start.date().isoformat(),
        "timezone": partitions_def.timezone,
        "endOffset": partitions_def.end_offset,
    }
    if partitions_def.end is not None:
        result["endDate"] = partitions_def.end.date().isoformat()
    if column is not None:
        result["column"] = column
    return result


def _authoring(asset: dg.AssetSpec) -> Mapping[str, Any]:
    value = _metadata_text(asset.metadata.get(AUTHORING_METADATA_KEY))
    return value if isinstance(value, Mapping) else {}


def _asset_partitioning(asset: dg.AssetSpec) -> dict[str, object]:
    raw_column = _metadata_text(asset.metadata.get(DATE_PARTITION_COLUMN_METADATA_KEY))
    if asset.partitions_def is not None and _authoring(asset).get("concept") == "destination":
        # A destination sends each day of its inputs and writes no table with a date column.
        return _daily_partitioning(asset.partitions_def)
    if asset.partitions_def is None:
        if raw_column is not None:
            raise ValueError(
                f"Unpartitioned asset {asset.key.to_user_string()} cannot declare "
                f"{DATE_PARTITION_COLUMN_METADATA_KEY}"
            )
        return {"type": "unpartitioned"}
    if not isinstance(raw_column, str) or WAREHOUSE_IDENTIFIER.fullmatch(raw_column) is None:
        raise ValueError(
            f"Daily asset {asset.key.to_user_string()} must declare a valid physical "
            "DATE partition column with warehouse_asset_metadata(partition_by_date=...)"
        )
    return _daily_partitioning(asset.partitions_def, column=raw_column)


_PUBLISHED_KINDS = ("ingestion", "model", "destination")
_INGESTION_MODES = {
    "Latest": "latest",
    "Historical": "historical",
    "SnapshotHistory": "snapshotHistory",
}


def _authoring_summary(asset: dg.AssetSpec) -> dict[str, object]:
    """What an SDK declaration is and how it loads or sends rows, for readers of the manifest."""
    authoring = _authoring(asset)
    kind = authoring.get("concept")
    if kind not in _PUBLISHED_KINDS:
        return {}
    result: dict[str, object] = {"kind": kind}
    if isinstance(authoring.get("tier"), str):
        result["tier"] = authoring["tier"]
    ingestion = authoring.get("ingestion")
    if kind == "ingestion" and isinstance(ingestion, Mapping):
        # An unannotated ingestion resolves its result when it runs; name only a declared one.
        summary: dict[str, object] = {
            **({"result": ingestion["result"]} if ingestion["result"] in ("rows", "table") else {}),
            "schemaOrigin": ingestion["schemaOrigin"],
        }
        loading = ingestion.get("rowLoading")
        if isinstance(loading, Mapping):
            summary["primaryKey"] = list(loading["primaryKey"])
            summary["schemaEvolution"] = loading["schemaEvolution"]
        mode = ingestion.get("mode")
        if isinstance(mode, Mapping):
            summary["mode"] = {
                "type": _INGESTION_MODES[mode["kind"]],
                **({"replaceBy": list(mode["replaceBy"])} if "replaceBy" in mode else {}),
                **({"scopeBy": list(mode["scopeBy"])} if "scopeBy" in mode else {}),
            }
        result["ingestion"] = summary
    destination = authoring.get("destination")
    if kind == "destination" and isinstance(destination, Mapping):
        result["destination"] = {"connection": destination["connection"]}
    return result


def _allow_failure(asset: dg.AssetSpec) -> dict[str, object]:
    """From manifest 15: the dependencies whose failure the asset runs after (s.AllowFailure)."""
    keys = _authoring(asset).get("allowFailure")
    return {"allowFailureDependencies": sorted(keys)} if keys else {}


def _backfill_policy(policy: dg.BackfillPolicy | None) -> dict[str, object]:
    max_partitions = policy.max_partitions_per_run if policy is not None else 1
    if max_partitions is None:
        return {"type": "singleRun"}
    return {
        "type": "multiRun",
        "maxPartitionsPerRun": max_partitions,
    }


def describe_definitions(definitions: dg.Definitions) -> dict[str, Any]:
    """Validate the supported runtime contract without producing a build artifact."""
    all_jobs = definitions.resolve_all_job_defs()
    for job in all_jobs:
        for handle in job.graph.iterate_node_handles():
            node = job.graph.get_node(handle)
            if isinstance(node.definition, dg.OpDefinition):
                compute_type(node.tags, step=str(handle))
    asset_graph = definitions.resolve_asset_graph()
    pool_limits = _pool_limits(definitions)
    assets: list[dict[str, object]] = []
    requirements_by_asset: dict[str, dict[str, list[str]]] = {}
    for asset in definitions.resolve_all_asset_specs():
        asset_node = asset_graph.get(asset.key)
        asset_key = asset.key.to_user_string()
        requirements = requirements_from_metadata(asset.metadata)
        requirements_by_asset[asset_key] = requirements
        pool = _asset_pool(asset, asset_node, pool_limits)
        item: dict[str, object] = {
            "key": asset_key,
            "dependencies": sorted(
                dependency.asset_key.to_user_string() for dependency in asset.deps
            ),
            "partitioning": _asset_partitioning(asset),
            "backfillPolicy": _backfill_policy(asset_node.backfill_policy),
            "runtimeRequirements": requirements,
            "adHocExecution": ad_hoc_execution(definitions, asset.key),
            **({"pool": pool} if pool is not None else {}),
        }
        item.update(_model_schema(asset))
        item.update(_authoring_summary(asset))
        item.update(_allow_failure(asset))
        if asset.group_name:
            item["group"] = asset.group_name
        if asset.description:
            item["description"] = asset.description
        assets.append(item)

    explicit_jobs = [job for job in all_jobs if not job.name.startswith("__ASSET_JOB")]
    unsupported_jobs = [job.name for job in explicit_jobs if not job.is_asset_job]
    if unsupported_jobs:
        raise ValueError(
            "SegmentStream jobs must be Dagster asset jobs: " + ", ".join(sorted(unsupported_jobs))
        )

    jobs = sorted(
        (
            {
                "name": job.name,
                "allowAppRuns": _allow_app_runs(job),
                "assetKeys": sorted(
                    key.to_user_string() for key in job.asset_layer.executable_asset_keys
                ),
                "partitioning": (
                    {"type": "unpartitioned"}
                    if job.partitions_def is None
                    else _daily_partitioning(job.partitions_def)
                ),
                "backfillPolicy": _backfill_policy(job.backfill_policy),
                "runtimeRequirements": _job_runtime_requirements(
                    job,
                    requirements_by_asset=requirements_by_asset,
                ),
                **({"description": job.description} if job.description else {}),
            }
            for job in explicit_jobs
        ),
        key=lambda item: str(item["name"]),
    )
    schedules = _job_schedules(definitions, explicit_jobs)

    manifest: dict[str, Any] = {
        "version": 15,
        "engine": _engine(definitions),
        "executionCapabilities": {"assetRuns": True},
        "segmentstreamVersion": importlib.metadata.version("segmentstream-pipeline"),
        "dagsterVersion": importlib.metadata.version("dagster"),
        "definitionsFile": "definitions.py",
        "assets": sorted(assets, key=lambda item: str(item["key"])),
        "assetChecks": sorted(
            (
                {"assetKey": key.asset_key.to_user_string(), "name": key.name}
                for key in asset_graph.asset_check_keys
            ),
            key=lambda item: (item["assetKey"], item["name"]),
        ),
        "jobs": jobs,
        "schedules": sorted(schedules, key=lambda item: str(item["name"])),
        **({"poolLimits": pool_limits} if pool_limits else {}),
    }
    return manifest


def _job_schedules(
    definitions: dg.Definitions, jobs: list[dg.JobDefinition]
) -> list[dict[str, object]]:
    """Schedules ride in each named job's authoring metadata; SegmentStream runs them."""
    if definitions.schedules:
        raise ValueError(
            "Native Dagster schedules are not supported; declare them with "
            "s.schedule(...) so SegmentStream's scheduler runs them."
        )
    schedules: list[dict[str, object]] = []
    for job in jobs:
        authoring = _metadata_text(job.metadata.get(AUTHORING_METADATA_KEY))
        if isinstance(authoring, Mapping) and "schedules" in authoring:
            schedules.extend(published_schedules(job.name, authoring["schedules"]))
    return schedules


def _model_schema(asset: dg.AssetSpec) -> dict[str, object]:
    authoring = _metadata_text(asset.metadata.get(AUTHORING_METADATA_KEY))
    if isinstance(authoring, Mapping) and authoring.get("concept") == "model":
        import ibis

        from segmentstream.warehouse._bigquery_schema import declared_field_reprs

        schema = ibis.schema({field["name"]: field["type"] for field in authoring["schema"]})
        return {"modelSchema": declared_field_reprs(schema)}
    return {}


def _allow_app_runs(job: dg.JobDefinition) -> bool:
    authoring = _metadata_text(job.metadata.get(AUTHORING_METADATA_KEY))
    value = authoring.get("allowAppRuns", False) if isinstance(authoring, Mapping) else False
    if type(value) is not bool:
        raise ValueError(f"Dagster job {job.name} allowAppRuns must be a boolean.")
    return value


def _job_runtime_requirements(
    job: dg.JobDefinition,
    *,
    requirements_by_asset: dict[str, dict[str, list[str]]],
) -> dict[str, list[str]]:
    connections: set[str] = set()
    secrets: set[str] = set()
    for key in job.asset_layer.executable_asset_keys:
        requirements = requirements_by_asset.get(key.to_user_string())
        if requirements is None:
            raise ValueError(
                f"Dagster job {job.name} contains an asset missing from the inspected graph."
            )
        connections.update(requirements["connections"])
        secrets.update(requirements["secrets"])
    if len(connections) + len(secrets) > MAXIMUM_CAPABILITIES:
        raise ValueError(
            f"Dagster job {job.name} requires more than {MAXIMUM_CAPABILITIES} "
            "credential capabilities."
        )
    return {
        "connections": sorted(connections),
        "secrets": sorted(secrets),
    }


__all__ = ["describe_definitions"]
