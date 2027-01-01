from collections.abc import Mapping, Sequence
from typing import Any

import dagster as dg
from dagster._core.definitions.unresolved_asset_job_definition import UnresolvedAssetJobDefinition

from segmentstream.authoring._declarations import AssetDeclaration, JobDeclaration
from segmentstream.authoring._graph import Registry
from segmentstream.authoring._schedules import ScheduleDeclaration, compile_schedules


def compile_jobs(
    jobs: Sequence[JobDeclaration],
    registry: Registry,
    native_assets: Mapping[str, dg.AssetsDefinition],
    schedules: Sequence[ScheduleDeclaration] = (),
) -> list[UnresolvedAssetJobDefinition]:
    declared: list[tuple[JobDeclaration, set[str]]] = []
    names: set[str] = set()
    for declaration in jobs:
        if declaration.name in names:
            registry.issue(
                "duplicate_key", f"Job {declaration.name!r} is registered more than once."
            )
            continue
        names.add(declaration.name)
        selected = _selection(declaration, registry)
        _validate_job_partitions(declaration, selected, registry)
        declared.append((declaration, selected))
    calendars = {
        declaration.name: _calendar(selected, registry) for declaration, selected in declared
    }
    schedules_by_job, issues = compile_schedules(schedules, calendars)
    registry.issues.extend(issues)
    result = []
    for declaration, selected in declared:
        config = _config(declaration, selected, registry, native_assets)
        result.append(
            dg.define_asset_job(
                declaration.name,
                selection=dg.AssetSelection.assets(
                    *(registry.nodes[key].key for key in sorted(selected))
                ),
                config={"ops": config},
                description=declaration.description,
                metadata={
                    "segmentstream/authoring": {
                        "version": 2,
                        "includeUpstream": declaration.include_upstream,
                        "allowAppRuns": declaration.allow_app_runs,
                        "schedules": schedules_by_job.get(declaration.name, []),
                    }
                },
            )
        )
    registry.raise_errors()
    return result


def job_selections(
    jobs: Sequence[JobDeclaration], registry: Registry
) -> dict[str, tuple[str, ...]]:
    """Each job's executable asset keys after ``include_upstream`` expansion, sorted."""
    return {
        declaration.name: tuple(sorted(_selection(declaration, registry))) for declaration in jobs
    }


def _calendar(selected: set[str], registry: Registry) -> dg.DailyPartitionsDefinition | None:
    """The job's one partition calendar; mixed calendars are reported separately."""
    for key in sorted(selected):
        partitions = registry.nodes[key].partitions
        if isinstance(partitions, dg.DailyPartitionsDefinition):
            return partitions
    return None


def _validate_job_partitions(
    declaration: JobDeclaration, selected: set[str], registry: Registry
) -> None:
    """Named jobs execute one calendar; other calendars may remain upstream inputs."""
    partitioned = sorted(key for key in selected if registry.nodes[key].partitions is not None)
    calendars = {registry.nodes[key].partitions for key in partitioned}
    if len(calendars) > 1:
        registry.issue(
            "incompatible_job_partitioning",
            f"Job {declaration.name!r} selects assets with different partition calendars: "
            f"{', '.join(partitioned)}. Select one calendar per job and leave other calendars "
            "as unselected upstream inputs. include_upstream=True also expands this selection.",
            parameter=f"jobs.{declaration.name}.assets",
            candidates=tuple(partitioned),
        )


def _selection(declaration: JobDeclaration, registry: Registry) -> set[str]:
    selected: set[str] = set()
    for reference in declaration.assets:
        key = registry.reference(reference, parameter=f"jobs.{declaration.name}.assets")
        if key is not None:
            if registry.nodes[key].executable:
                selected.add(key)
            else:
                registry.issue(
                    "invalid_option",
                    f"Job {declaration.name} cannot materialize external table {key}.",
                )
    if not selected:
        registry.issue("invalid_option", f"Job {declaration.name} must select executable assets.")
    return registry.upstream(selected) if declaration.include_upstream else selected


def _config(
    declaration: JobDeclaration,
    selected: set[str],
    registry: Registry,
    native_assets: Mapping[str, dg.AssetsDefinition],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in declaration.config.items():
        if key not in selected:
            registry.issue(
                "invalid_config",
                f"Job {declaration.name}: config key {key!r} is not a selected asset.",
            )
            continue
        registered = registry.nodes[key].registered
        try:
            config = _asset_config(registered, value)
        except (ValueError, TypeError) as error:
            # Pydantic error strings include input values; keep diagnostics structural.
            registry.issue(
                "invalid_config",
                f"Job {declaration.name}: config does not match the asset's "
                f"Config fields ({type(error).__name__}).",
                asset=key,
            )
            continue
        node = native_assets[key].node_def.name
        result[node] = {"config": config}
    return result


def _asset_config(registered: object, value: dg.Config | Mapping[str, Any]) -> Mapping[str, Any]:
    if isinstance(registered, AssetDeclaration):
        model = registered.signature.config
        if model is None:
            raise ValueError("Asset has no config parameter.")
        if isinstance(value, dg.Config):
            if not isinstance(value, model):
                raise ValueError("Wrong config class.")
            return value._convert_to_config_dictionary()
        if set(value) - set(model.model_fields):
            raise ValueError("Unknown config fields.")
        return model.model_validate(value)._convert_to_config_dictionary()
    return value._convert_to_config_dictionary() if isinstance(value, dg.Config) else dict(value)
