"""Inspect native execution eligibility without evaluating config or user code."""

from typing import Any

import dagster as dg
from dagster._config import validate_config
from dagster._core.definitions.definition_config_schema import ConfiguredDefinitionConfigSchema

from segmentstream._runtime_requirements import requirements_from_metadata


def required_asset_keys(definitions: dg.Definitions, key: dg.AssetKey) -> set[dg.AssetKey]:
    """Include non-subsettable assets and checks' required execution sets."""
    graph = definitions.resolve_asset_graph()
    selected = {key}
    while True:
        entities = selected | set(graph.get_check_keys_for_assets(selected))
        required = {
            entity if isinstance(entity, dg.AssetKey) else entity.asset_key
            for member in entities
            for entity in graph.get_execution_set_asset_and_check_keys(member)
        }
        if required <= selected:
            return selected
        selected |= required


def _unsupported_config(job: dg.JobDefinition) -> bool:
    if job.config_mapping is not None:
        return True
    definitions: list[Any] = [
        job.graph.get_node(handle).definition for handle in job.graph.iterate_node_handles()
    ]
    definitions.extend(job.get_required_resource_defs().values())
    return any(
        isinstance(definition.config_schema, ConfiguredDefinitionConfigSchema)
        or isinstance(definition, dg.GraphDefinition)
        and definition.has_config_mapping
        for definition in definitions
    )


def _check_capabilities_covered(definitions: dg.Definitions, selected: set[dg.AssetKey]) -> bool:
    graph = definitions.resolve_asset_graph()
    for key in graph.get_check_keys_for_assets(selected):
        declared = requirements_from_metadata(graph.get(key.asset_key).metadata)
        required = requirements_from_metadata(graph.get_check_spec(key).metadata or {})
        if any(set(required[field]) - set(declared[field]) for field in ("connections", "secrets")):
            return False
    return True


def ad_hoc_execution(definitions: dg.Definitions, key: dg.AssetKey) -> dict[str, Any]:
    graph = definitions.resolve_asset_graph()
    if not graph.get(key).is_materializable:
        return {"materializable": False, "requiredAssetKeys": [], "requiresRunConfig": False}
    required = required_asset_keys(definitions, key)
    result: dict[str, Any] = {
        "materializable": True,
        "requiredAssetKeys": sorted(member.to_user_string() for member in required),
        "requiresRunConfig": False,
    }
    job = definitions.resolve_implicit_job_def_def_for_assets(required)
    if job is None:
        result["unavailableReason"] = "unsupported_native_config"
        return result
    job = job.get_subset(
        asset_selection=required,
        asset_check_selection=graph.get_check_keys_for_assets(required),
    )
    if _unsupported_config(job):
        result["unavailableReason"] = "unsupported_native_config"
    else:
        # Native schema validation includes defaults and resource/check config, but
        # deliberately avoids process_config/validate_run_config: those resolve
        # environment sources and invoke arbitrary native config mappings.
        result["requiresRunConfig"] = not validate_config(
            job.run_config_schema.run_config_schema_type, {}
        ).success
    if not _check_capabilities_covered(definitions, required):
        result["unavailableReason"] = "undeclared_check_capabilities"
    return result
