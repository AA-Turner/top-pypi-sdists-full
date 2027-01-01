from typing import Any

import dagster as dg
import ibis

from segmentstream._ingestion._snapshot import SNAPSHOT_SCHEMA
from segmentstream.authoring._declarations import AssetDeclaration
from segmentstream.authoring._graph import AssetNode
from segmentstream.authoring._ingestion_modes import SnapshotHistory
from segmentstream.authoring._options import MISSING, Partitioning


def without_defaults(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: without_defaults(item)
            for key, item in value.items()
            if key not in {"default", "examples", "const", "enum"}
        }
    if isinstance(value, list):
        return [without_defaults(item) for item in value]
    return value


def authoring_metadata(declaration: AssetDeclaration, node: AssetNode) -> dict[str, Any]:
    choice = declaration.options.partitioning
    result: dict[str, Any] = {
        "version": 1,
        "concept": declaration.concept,
        **({"tier": declaration.tier.value} if declaration.tier is not None else {}),
        "source": declaration.source,
        "inputResolution": {
            name: "explicit" if name in declaration.options.inputs else "inferred"
            for name in node.inputs
        },
        "partitionMappings": {
            key: "all" if isinstance(mapping, dg.AllPartitionMapping) else "sameDay"
            for key, mapping in sorted(node.partition_mappings.items())
        },
        "backfillOrigin": "explicit"
        if isinstance(choice, Partitioning.Daily) and choice.backfill_policy is not None
        else "default",
        **({"allowFailure": sorted(node.allow_failure)} if node.allow_failure else {}),
    }
    if declaration.signature.config is not None:
        result["configSchema"] = without_defaults(declaration.signature.config.model_json_schema())
    if declaration.options.pool is not None:
        result["pool"] = declaration.options.pool
    if declaration.model_schema is not None:
        if declaration.options.storage is not None:
            result["storage"] = {
                "partitionByDate": declaration.options.storage.partition_by_date,
                "writeMode": "replace",
            }
        result["schema"] = [
            {"name": name, "type": str(dtype), "nullable": dtype.nullable}
            for name, dtype in declaration.model_schema.items()
        ]
    if declaration.destination is not None:
        result["destination"] = {"connection": declaration.destination}
    if declaration.ingestion is not None:
        options = declaration.ingestion
        result["ingestion"] = {
            "result": declaration.signature.result,
            "schemaOrigin": "declared" if options.schema is not None else "returnedTable",
            "schema": [
                {"name": name, "type": str(dtype), "nullable": dtype.nullable}
                for name, dtype in options.schema.items()
            ]
            if options.schema is not None
            else None,
        }
        if declaration.signature.result != "table":
            result["ingestion"]["rowLoading"] = {
                "appliesTo": "rows",
                "primaryKey": list(options.primary_key),
                "schemaEvolution": "additive"
                if options.schema_evolution is MISSING
                else options.schema_evolution.value,
            }
        if options.mode is not None:
            result["ingestion"]["mode"] = {
                "kind": type(options.mode).__name__,
                "replaceBy": list(options.mode.replace_by),
            }
            if isinstance(options.mode, SnapshotHistory):
                result["ingestion"]["mode"].pop("replaceBy")
                result["ingestion"]["mode"]["scopeBy"] = list(options.mode.scope_by)
                result["ingestion"]["snapshotMetadata"] = [
                    {"name": name, "type": str(dtype), "nullable": dtype.nullable}
                    for name, dtype in ibis.schema(SNAPSHOT_SCHEMA).items()
                ]
    return result
