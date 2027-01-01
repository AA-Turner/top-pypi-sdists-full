from typing import Any

import dagster as dg

from segmentstream.authoring._declarations import AUTHORING_METADATA_KEY, LEGACY_GROUPS
from segmentstream.authoring._errors import AuthoringError, AuthoringIssue
from segmentstream.authoring._native_inspection import describe_definitions


def validate(defs: dg.Definitions) -> None:
    """Validate the native graph, named job config, and supported runtime contract."""
    dg.Definitions.validate_loadable(defs)
    issues = []
    for job in defs.resolve_all_job_defs():
        if job.name.startswith("__ASSET_JOB"):
            continue
        try:
            dg.validate_run_config(job)
        except dg.DagsterInvalidConfigError as error:
            issues.append(
                AuthoringIssue(
                    "invalid_config",
                    f"Job {job.name!r} has missing or invalid configuration. "
                    f"Supply defaults with s.job(config=...).",
                )
            )
            if not error.errors:
                raise
    if issues:
        raise AuthoringError(issues)
    describe_definitions(defs)


def describe(defs: dg.Definitions) -> dict[str, Any]:
    """Explain the actual compiled graph without executing assets or resolving credentials."""
    validate(defs)
    description = describe_definitions(defs)
    graph = defs.resolve_asset_graph()
    for item in description["assets"]:
        node = graph.get(dg.AssetKey.from_user_string(item["key"]))
        value = node.metadata.get(AUTHORING_METADATA_KEY, {})
        authoring: dict[str, Any] = getattr(value, "value", value) or {}
        for field in (
            "tier",
            "concept",
            "source",
            "configSchema",
            "schema",
            "ingestion",
            "destination",
            "storage",
        ):
            if field in authoring:
                item[field] = authoring[field]
        if node.partitions_def is None or not node.assets_def.is_executable:
            item["backfillPolicy"] = None
        elif "backfillOrigin" in authoring:
            item["backfillPolicy"]["origin"] = authoring["backfillOrigin"]
        asset = node.assets_def
        if asset.is_executable:
            inputs = {
                name: {
                    "assetKey": key.to_user_string(),
                    **(
                        {"resolution": authoring["inputResolution"][name]}
                        if name in authoring.get("inputResolution", {})
                        else {}
                    ),
                    **(
                        {
                            "partitionMapping": {
                                "type": authoring["partitionMappings"][key.to_user_string()]
                            }
                        }
                        if key.to_user_string() in authoring.get("partitionMappings", {})
                        else {}
                    ),
                }
                for name, key in asset.keys_by_input_name.items()
                if key in node.parent_keys
                and not asset.node_def.input_def_named(name).dagster_type.is_nothing
            }
            item["inputs"] = inputs
            item["deps"] = sorted(
                set(item["dependencies"]) - {value["assetKey"] for value in inputs.values()}
            )
            item["ioManagerKey"] = asset.get_io_manager_key_for_asset_key(node.key)
            item["computeType"] = asset.node_def.tags.get("compute_type")
    for job in description["jobs"]:
        metadata: Any = defs.resolve_job_def(job["name"]).metadata.get(AUTHORING_METADATA_KEY, {})
        authoring = getattr(metadata, "value", metadata) or {}
        if "includeUpstream" in authoring:
            job["includeUpstream"] = authoring["includeUpstream"]
    return {
        "version": 1,
        "engine": description["engine"],
        "assets": description["assets"],
        "jobs": description["jobs"],
        "checks": description["assetChecks"],
        "schedules": description["schedules"],
        "diagnostics": _diagnostics(description),
    }


def _diagnostics(description: dict[str, Any]) -> list[dict[str, str]]:
    """Advisory diagnostics; these never fail validation."""
    diagnostics: list[dict[str, str]] = []
    if not description["jobs"]:
        diagnostics.append(
            {
                "code": "no_named_jobs",
                "message": "No named job is available to segmentstream job run.",
            }
        )
    for item in description["assets"]:
        group = item.get("group")
        if not isinstance(group, str) or group in LEGACY_GROUPS:
            continue
        namespace = group.split("/", 1)[0]
        if namespace not in item["runtimeRequirements"]["connections"]:
            continue
        table = str(item["key"]).rsplit("/", 1)[-1]
        if table != namespace and not table.startswith(f"{namespace}_"):
            diagnostics.append(
                {
                    "code": "group_key_mismatch",
                    "message": (
                        f"Asset {item['key']} is grouped under connection namespace "
                        f"{namespace!r} but its table {table!r} does not start with "
                        f"{namespace + '_'!r}; prefix the table key or choose another group."
                    ),
                }
            )
    return diagnostics
