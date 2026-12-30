"""`dlthub.dbt.run`: runs a dbt project with dlt's dbt runner and reports it as a pipeline run."""

import os
from copy import copy
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import partial
from importlib.metadata import PackageNotFoundError, version as package_version
from importlib.util import find_spec
from pathlib import Path
from subprocess import CalledProcessError
from typing import Any, Collection, ContextManager, Dict, List, Optional, Sequence, Tuple

import dlt
from dlt.common import json, logger
from dlt.common.configuration import inject_section, with_config
from dlt.common.configuration.specs import ConfigSectionContext
from dlt.common.destination.client import DestinationClientDwhConfiguration
from dlt.common.exceptions import MissingDependencyException
from dlt.common.runners import Venv
from dlt.common.schema import Schema
from dlt.common.schema.utils import is_valid_schema_name, normalize_schema_name
from dlt.common.storages.load_package import create_load_id
from dlt.common.utils import uniq_id, without_none
from dlt.dataset.dataset import get_dataset_destination_client
from dlt.dataset.utils import get_destination_client_initial_config, get_destination_clients
from dlt.destinations.job_client_impl import SqlJobClientBase
from dlt.extract.incremental.context import TAnyTimeInterval
from dlt.helpers.dbt import package_runner
from dlt.helpers.dbt.exceptions import (
    DBTNodeResult,
    DBTRunnerException,
    IncrementalSchemaOutOfSyncError,
)
from dlt.pipeline import platform
from dlt.pipeline.trace import TRACKING_MODULES, PipelineTrace, save_trace

from dlthub.dbt.artifacts import (
    MANIFEST_FILE,
    PROJECT_FILE,
    RUN_RESULTS_FILE,
    DbtArtifacts,
    DbtDataset,
    DbtNode,
    DbtNodeRun,
    invocation_id_of,
    read_artifacts,
    read_project_name,
    read_manifest_invocation_id,
    resolve_target_dir,
)
from dlthub.dbt.configuration import DBT_JOB_SECTION, DbtJobConfiguration
from dlthub.dbt.exceptions import (
    DbtJobConfigurationError,
    DbtRunReportFailed,
    DbtRunResultsMissing,
)
from dlthub.dbt.log import DbtLog, json_file_log
from dlthub.dbt.naming import dlt_spelling
from dlthub.dbt.schema import (
    build_schema,
    dbt_tables,
    model_hints,
    reflect_columns,
    schema_name_for,
)
from dlthub.dbt.trace import (
    BoundDataset,
    DbtTraceBuilder,
    failed_trace,
    state_payload,
    trace_payload,
)
from dlthub.dbt.upload import send_artifact

NO_WRITE_JSON_FLAG = "--no-write-json"
WRITE_JSON_ENV = "DBT_WRITE_JSON"
RUN_COMMAND = "run"
FAILED_NODE_STATUSES = {"error", "fail", "runtime error", "partial success"}
OUT_OF_SYNC_MESSAGE = (
    "An incremental model is out of sync with its table. The table was left as it is: run once"
    " with `--full-refresh` in `run_params` to rebuild it, or set `on_schema_change` on the model."
)

# materializations whose relation holds rows of its own
MATERIALIZATIONS_WITH_ROWS = {"table", "incremental", "seed", "snapshot", "materialized_view"}
VIEW_MATERIALIZATIONS = {"view"}


@dataclass
class DbtRunOutcome:
    """What `dlthub.dbt.run` did and reported."""

    trace: PipelineTrace
    """the reported trace, also saved as the last trace in the working dir of the pipeline"""
    results: Sequence[DBTNodeResult]
    error: Optional[Exception]
    """what failed the run, when `raise_on_error` was off"""
    schema: Optional[Schema] = None
    """dlt schema of the models in the dataset of the run, None when it was not reported"""

    @property
    def succeeded(self) -> bool:
        return self.error is None


def _resolve_project_dir(project_dir: str) -> Path:
    path = Path(project_dir)
    if not path.is_absolute():
        path = Path(dlt.current.run_context().run_dir) / path
    path = path.resolve()
    if not (path / PROJECT_FILE).is_file():
        raise DbtJobConfigurationError(f"No `{PROJECT_FILE}` found in dbt project dir `{path}`")
    return path


def _check_project_name(project_path: Path, project_name: Optional[str]) -> None:
    found = read_project_name(project_path)
    if project_name and found and found != project_name:
        raise DbtJobConfigurationError(
            f"The dbt project in `{project_path}` is named `{found}`, not `{project_name}`"
        )


def _destination_client(pipeline: dlt.Pipeline) -> SqlJobClientBase:
    if pipeline.destination is None:
        raise DbtJobConfigurationError(
            f"Pipeline `{pipeline.pipeline_name}` passed to `dlthub.dbt.run` has no destination"
        )
    if pipeline.default_schema_name or is_valid_schema_name(pipeline.pipeline_name):
        client = pipeline.destination_client()
    else:
        # dlt would name the schema after the pipeline, and ie. `shop-marts` is no schema name
        schema = Schema(normalize_schema_name(pipeline.pipeline_name))
        with _pipeline_section(pipeline):
            client = get_destination_clients(
                schema,
                destination=pipeline.destination,
                destination_dataset_name=pipeline.dataset_name,
                staging=pipeline.staging,
                staging_dataset_name=pipeline.dataset_name,
                schema_dataset_names=pipeline.schema_dataset_names,
            )[0]
    if not isinstance(client, SqlJobClientBase):
        raise DbtJobConfigurationError(
            f"dbt needs a SQL destination, `{pipeline.destination.destination_name}` is not one"
        )
    return client


def _check_run_params(run_params: Sequence[str]) -> None:
    write_json = os.environ.get(WRITE_JSON_ENV, "").strip().lower()
    if NO_WRITE_JSON_FLAG in run_params or write_json in ("0", "false", "f", "no", "n", "off"):
        raise DbtJobConfigurationError(
            f"dbt must write `{MANIFEST_FILE}` and `{RUN_RESULTS_FILE}` for the run to be"
            f" reported: remove `{NO_WRITE_JSON_FLAG}` and `{WRITE_JSON_ENV}`"
        )


def _check_output_datasets(output_datasets: Optional[Sequence[str]]) -> None:
    # the platform binds a run to one dataset
    if output_datasets and len(output_datasets) > 1:
        raise DbtJobConfigurationError(
            f"`output_datasets` names {len(output_datasets)} datasets: a run is reported for one"
            " dataset"
        )


def _reported_dataset(datasets: Sequence[DbtDataset]) -> DbtDataset:
    reported, *others = datasets
    if others:
        logger.warning(
            f"The dbt run is reported for dataset `{reported}` only, it also built final models in"
            f" {[str(dataset) for dataset in others]}: these are reported as intermediates"
        )
    return reported


def _check_dbt_installed() -> None:
    if find_spec("dbt") is None:
        raise MissingDependencyException(
            "dlthub.dbt.run",
            ["dlthub[dbt]"],
            "Install also the dbt adapter of your destination, ie. `dbt-duckdb`.",
        )


def _pipeline_dataset(pipeline: dlt.Pipeline, client: SqlJobClientBase) -> BoundDataset:
    return BoundDataset(pipeline.dataset_name, client.sql_client.dataset_name, client)


def _output_datasets(
    config: DbtJobConfiguration, artifacts: DbtArtifacts, pipeline_dataset: BoundDataset
) -> List[DbtDataset]:
    """Datasets the run may be reported for, the most likely first."""
    if config.output_datasets:
        return [DbtDataset(name) for name in config.output_datasets]
    return artifacts.output_datasets(
        pipeline_dataset.physical_name, pipeline_dataset.comparison_key
    )


def _pipeline_section(pipeline: dlt.Pipeline) -> ContextManager[ConfigSectionContext]:
    """Resolves config in the section of `pipeline`, so clients connect as the pipeline does."""
    return inject_section(
        ConfigSectionContext(
            pipeline_name=pipeline.pipeline_name,
            sections=(),
            merge_style=ConfigSectionContext.prefer_existing,
        )
    )


def _dataset_client(pipeline: dlt.Pipeline, dataset_name: str, schema: Schema) -> SqlJobClientBase:
    destination = pipeline.destination
    initial_config = get_destination_client_initial_config(destination, dataset_name)
    with _pipeline_section(pipeline):
        config = destination.configuration(initial_config)
        assert isinstance(config, DestinationClientDwhConfiguration)
        # dbt's schema name as is; set after resolving so a configured value cannot turn it on
        config.enable_dataset_name_normalization = False
        client = destination.client(schema, config)
    assert isinstance(client, SqlJobClientBase)
    return client


def _output_dataset(
    pipeline: dlt.Pipeline, client: SqlJobClientBase, dataset: DbtDataset, schema_name: str
) -> BoundDataset:
    pipeline_dataset = _pipeline_dataset(pipeline, client)
    if dataset.name == pipeline.dataset_name or pipeline_dataset.is_named(dataset.name):
        return pipeline_dataset
    name = dlt_spelling(dataset.name, client.capabilities)
    return BoundDataset(name, name, _dataset_client(pipeline, name, Schema(schema_name)))


def _source_dataset(
    pipeline: dlt.Pipeline, client: SqlJobClientBase, source_dataset: Optional[dlt.Dataset]
) -> BoundDataset:
    """The dataset dbt reads the sources from, connected like the pipeline."""
    pipeline_dataset = _pipeline_dataset(pipeline, client)
    if source_dataset is None:
        return pipeline_dataset
    with _pipeline_section(pipeline):
        # resolved anew in the section of the pipeline: credentials configured only there apply
        source_client = get_dataset_destination_client(source_dataset)
    source_config = source_client.config
    # what identifies a destination in a data location of the trace
    same_destination = (
        source_config.destination_type == client.config.destination_type
        and source_config.data_location() == client.config.data_location()
        and source_config.fingerprint() == client.config.fingerprint()
    )
    if not same_destination or not isinstance(source_client, SqlJobClientBase):
        raise DbtJobConfigurationError(
            f"`source_dataset` `{source_dataset.dataset_name}` is not on the destination of the"
            " pipeline: dbt reads and writes with the connection of the pipeline"
        )
    physical_name = source_client.sql_client.dataset_name
    if pipeline_dataset.is_named(physical_name):
        dataset_client = client
    else:
        dataset_client = _dataset_client(pipeline, physical_name, source_client.schema)
    return BoundDataset(source_dataset.dataset_name, physical_name, dataset_client)


def _stored_schemas(client: SqlJobClientBase) -> List[Schema]:
    sql_client = client.sql_client
    version_table = sql_client.make_qualified_table_name(client.schema.version_table_name)
    c_schema_name = sql_client.escape_column_name(
        client.schema.naming.normalize_identifier("schema_name")
    )
    with client:
        rows = sql_client.execute_sql(f"SELECT DISTINCT {c_schema_name} FROM {version_table}")
    names = sorted(str(row[0]) for row in rows or [])
    return [schema for schema in map(partial(_stored_schema, client), names) if schema]


def _with_stored_schemas(dataset: BoundDataset) -> BoundDataset:
    schemas: List[Schema] = []
    try:
        schemas = _stored_schemas(dataset.client)
    except Exception as exc:  # lineage is best effort
        logger.info(f"No dlt schema found for dataset `{dataset.physical_name}`: {exc}")
    return dataset._replace(schemas=schemas)


def _input_datasets(
    pipeline: dlt.Pipeline,
    client: SqlJobClientBase,
    source: BoundDataset,
    artifacts: DbtArtifacts,
    output_nodes: Sequence[Tuple[DbtNode, DbtNodeRun]],
    schema_name: str,
) -> Dict[str, BoundDataset]:
    """Datasets `output_nodes` are built from, named as the run that wrote each names it."""
    datasets: Dict[str, BoundDataset] = {}
    for name in sorted({name for node, _ in output_nodes for name in artifacts.input_tables(node)}):
        if source.is_named(name):
            dataset = source
        else:
            dataset = _output_dataset(pipeline, client, DbtDataset(name), schema_name)
        datasets[name] = _with_stored_schemas(dataset)
    return datasets


def _dataset(pipeline: dlt.Pipeline, physical_name: str, schema: Schema) -> dlt.Dataset:
    """`dlt.Dataset` bound like `_dataset_client` when its client is created in
    `_pipeline_section`."""
    destination = copy(pipeline.destination)
    # dbt's schema name as is; an explicit value wins over configured ones
    destination.config_params = {
        **destination.config_params,
        "enable_dataset_name_normalization": False,
    }
    return dlt.dataset(destination, physical_name, schema=schema)


def _count_rows(
    pipeline: dlt.Pipeline,
    output: BoundDataset,
    output_nodes: Sequence[Tuple[DbtNode, DbtNodeRun]],
    schema_name: str,
    count_views: bool,
) -> None:
    counted = MATERIALIZATIONS_WITH_ROWS
    if count_views:
        # counting a view executes it
        counted = counted | VIEW_MATERIALIZATIONS
    uncounted = [
        (node, run)
        for node, run in output_nodes
        if run.completed and run.rows_affected is None and node.materialized in counted
    ]
    if not uncounted:
        return
    try:
        # no schema needed: the tables are named, and the models may not be described
        dataset = _dataset(pipeline, output.physical_name, Schema(schema_name))
        with _pipeline_section(pipeline), dataset:
            for node, run in uncounted:
                try:
                    rows = dataset.row_counts(table_names=[node.identifier]).fetchall()
                    # the size of the relation after the run, not the rows written
                    run.rows_affected = int(rows[0][1])
                except Exception as exc:
                    logger.warning(f"Could not count rows of {node.unique_id}: {exc}")
    except Exception as exc:
        logger.warning(f"Could not count rows in dataset `{output.physical_name}`: {exc}")


def _stored_schema(client: SqlJobClientBase, schema_name: str) -> Optional[Schema]:
    """The newest stored version of schema `schema_name`, if any."""
    with client:
        info = client.get_stored_schema(schema_name)
    return Schema.from_dict(json.loads(info.schema)) if info else None


def _store_schema(
    pipeline: dlt.Pipeline, output: BoundDataset, schema: Schema, load_id: Optional[str]
) -> None:
    """Stores `schema` in the `output` dataset as a dlt load does."""
    # `output.client` is bound to another schema instance
    store = _dataset_client(pipeline, output.physical_name, schema)
    with store:
        # only `_dlt_version` and `_dlt_loads`: dbt's relations are never altered
        store.update_stored_schema(only_tables=schema.dlt_table_names())
        newest = store.get_stored_schema(schema.name)
        if newest is None or newest.version_hash != schema.version_hash:
            # back to an earlier shape: readers take the newest `_dlt_version` row, but
            # `update_stored_schema` writes a hash only once; dlt has no public call that writes
            # it again, so this call stays private until it does
            store._update_schema_in_storage(store.schema)
        if load_id:
            store.complete_load(load_id)


def _describes_dbt_only(schema: Schema) -> bool:
    return set(schema.data_table_names(include_incomplete=True)) <= set(dbt_tables(schema))


def _warn_not_found(output: BoundDataset, artifacts: DbtArtifacts, found: Collection[str]) -> None:
    not_found = [
        node.relation_name or f"{node.schema}.{node.identifier}"
        for node, run in artifacts.built
        if run.completed and output.holds(node) and node.unique_id not in found
    ]
    if not_found:
        logger.warning(
            "Relations that the dbt run completed were not found in dataset"
            f" `{output.physical_name}` and are left out of its dlt schema:"
            f" {', '.join(not_found)}. Likely dbt quoted their names (ie. `quoting: identifier:"
            " true`, or a mixed-case name on Postgres), and dlt looks them up as the destination"
            " folds unquoted names"
        )


def _reflect_schema(
    pipeline: dlt.Pipeline, output: BoundDataset, artifacts: DbtArtifacts, schema_name: str
) -> Optional[Schema]:
    """The dlt schema of the project's relations in the `output` dataset, or None."""
    # one schema describes one dataset
    in_dataset = [node for node in artifacts.relations if output.holds(node)]
    columns = reflect_columns(output.client, in_dataset)
    _warn_not_found(output, artifacts, columns.keys())
    if not columns:
        return None
    # continue the version chain from the dataset, as a job starts without a working dir, or
    # from the pipeline's copy with `store_schema=False`
    base = _stored_schema(output.client, schema_name)
    kept = pipeline.schemas[schema_name] if schema_name in pipeline.schemas else None
    # ie. a dlt source named `dbt_<project>`: the schema of its loads must not be replaced
    if any(not _describes_dbt_only(schema) for schema in (base, kept) if schema):
        logger.warning(
            f"The dbt models are not described as a dlt schema: schema `{schema_name}` also"
            " describes tables that dlt loaded, ie. from a dlt source of that name. Rename the dbt"
            " project or the dlt source"
        )
        return None
    return build_schema(
        schema_name,
        in_dataset,
        columns,
        model_hints(artifacts.manifest),
        base=base or kept,
        table_name=output.table_name,
    )


def _send_trace(
    trace: PipelineTrace,
    payload: Dict[str, Any],
    pipeline: dlt.Pipeline,
    state: Optional[platform.TPipelineSyncPayload] = None,
) -> None:
    """Sends the trace, and `state` when given, through the channels a pipeline run uses."""
    dsn = pipeline.run_context.runtime_config.dlthub_dsn
    if dsn:
        # the tracker does not run when telemetry was started without a dsn
        platform.init_platform_tracker()
        if state:
            # same order as a pipeline run: schemas after the load step, the trace at the end
            platform.send_payload(platform.STATE_PAYLOAD_TYPE, state, dsn=dsn, wait=True)
        platform.send_payload(platform.TRACE_PAYLOAD_TYPE, payload, dsn=dsn, wait=True)
    for module in TRACKING_MODULES or []:
        if module is platform:
            continue  # sent above: waits for the request and carries the `engine` field
        try:
            # ie. the runtime artifacts of a job run
            module.on_end_trace(trace, pipeline, False)
        except Exception as exc:
            logger.warning(f"on_end_trace on {module} failed: {exc}")
    save_trace(pipeline.working_dir, trace)


def _dbt_version(artifacts: Optional[DbtArtifacts] = None) -> Optional[str]:
    if artifacts and artifacts.dbt_version:
        return artifacts.dbt_version
    try:
        return package_version("dbt-core")
    except PackageNotFoundError:
        return None


def _run_dbt(
    pipeline: dlt.Pipeline,
    client: SqlJobClientBase,
    source: BoundDataset,
    project_path: Path,
    target_dir: Path,
    run_params: List[str],
    interval: Optional[TAnyTimeInterval],
    load_id: str,
) -> Tuple[Sequence[DBTNodeResult], Optional[Exception]]:
    """Runs the dbt project. dbt's error is returned, not raised, so the run is reported first."""
    # results of an earlier invocation must not be reported when dbt stops before writing new ones
    (target_dir / RUN_RESULTS_FILE).unlink(missing_ok=True)

    runner = package_runner(
        Venv.restore_current(),
        client.config,
        pipeline.working_dir,
        str(project_path),
        # an incremental model that is out of sync fails the run: it is rebuilt only on request
        auto_full_refresh_when_out_of_sync=False,
    )
    try:
        with json_file_log():
            results = runner.run_all(
                run_params=run_params,
                additional_vars={"source_dataset_name": source.physical_name},
                destination_dataset_name=client.sql_client.dataset_name,
                interval=interval,
                load_id=load_id,
            )
        return results, None
    except DBTRunnerException as exc:
        # the out of sync error wraps the error that holds the node results
        dbt_error = exc.args[0] if isinstance(exc, IncrementalSchemaOutOfSyncError) else exc
        logger.error(f"dbt failed: {dbt_error}")
        return getattr(dbt_error, "run_results", None) or (), exc
    except CalledProcessError as exc:
        logger.error(f"dbt did not finish: {exc}")
        return (), exc


def _read_run_artifacts(target_dir: Path) -> Optional[DbtArtifacts]:
    """Artifacts of the `dbt run` that just ended, None when it wrote none."""
    if not (target_dir / RUN_RESULTS_FILE).is_file() or not (target_dir / MANIFEST_FILE).is_file():
        return None
    artifacts = read_artifacts(target_dir)
    manifest_invocation_id = invocation_id_of(artifacts.manifest)
    if manifest_invocation_id and manifest_invocation_id != artifacts.invocation_id:
        return None
    command = (artifacts.run_results.get("args") or {}).get("which")
    if command and command != RUN_COMMAND:
        return None  # ie. the results of `dbt seed`, which the runner runs first
    return artifacts


def _failure_message(error: Exception, reasons: Sequence[str]) -> str:
    lines = [OUT_OF_SYNC_MESSAGE if isinstance(error, IncrementalSchemaOutOfSyncError) else ""]
    lines.append(str(error))
    lines.extend(reasons)
    if isinstance(error, CalledProcessError) and error.stderr:
        lines.append(str(error.stderr).strip())
    return "\n".join(line for line in lines if line)


def _failed_node_reasons(artifacts: DbtArtifacts) -> List[str]:
    return [
        f"{node.unique_id}: {run.message or run.status}"
        for node, run in artifacts.built
        if not run.completed
    ]


def _failed_result_reasons(results: Sequence[DBTNodeResult]) -> List[str]:
    return [
        f"{result.model_name}: {result.message}"
        for result in results
        if result.status in FAILED_NODE_STATUSES and result.message
    ]


def _report_failure(
    pipeline: dlt.Pipeline,
    error: Exception,
    results: Sequence[DBTNodeResult],
    dbt_log: Optional[DbtLog],
    started_at: datetime,
) -> PipelineTrace:
    """Reports a failed run from `error` and dbt's log. Never raises, so it cannot hide `error`."""
    log_errors = dbt_log.errors() if dbt_log else []
    reasons = [log_error.message for log_error in log_errors] or _failed_result_reasons(results)
    invocation_ids = [log_error.invocation_id for log_error in log_errors]
    trace = failed_trace(
        pipeline.pipeline_name,
        (invocation_ids[-1] if invocation_ids else None) or uniq_id(),
        error,
        _failure_message(error, reasons),
        started_at,
    )
    try:
        _send_trace(trace, trace_payload(trace, _dbt_version()), pipeline)
    except Exception as exc:
        logger.error(f"Could not report the failed dbt run: {exc}")
    return trace


def _report_schema(
    pipeline: dlt.Pipeline,
    output: BoundDataset,
    artifacts: DbtArtifacts,
    schema_name: str,
    config: DbtJobConfiguration,
    completed_load_id: Optional[str],
) -> Optional[Schema]:
    """Describes the models in `output` as a dlt schema. Never raises, so it cannot hide the
    outcome of the dbt run."""
    if not config.send_schema:
        return None
    try:
        schema = _reflect_schema(pipeline, output, artifacts, schema_name)
        if schema is None:
            return None
        # uploaded with the runtime artifacts of a job run; not the default schema of the
        # pipeline: it describes the dataset of the run
        pipeline.schemas.save_schema(schema)
        # the instance the pipeline keeps: saved, so its stored hash is current
        schema = pipeline.schemas[schema_name]
    except Exception as exc:
        logger.warning(f"Could not describe the dbt models as a dlt schema: {exc}")
        return None
    if config.store_schema:
        try:
            _store_schema(pipeline, output, schema, completed_load_id)
            # the pipeline restores the schema from the dataset of the models
            pipeline.schema_dataset_names = {
                **(pipeline.schema_dataset_names or {}),
                schema.name: output.physical_name,
            }
        except Exception as exc:  # ie. no right to create tables in the dataset
            logger.warning(
                f"Could not store the dlt schema in dataset `{output.physical_name}`: {exc}"
            )
    return schema


def _report_trace(
    pipeline: dlt.Pipeline,
    output: BoundDataset,
    output_nodes: Sequence[Tuple[DbtNode, DbtNodeRun]],
    input_datasets: Dict[str, BoundDataset],
    artifacts: DbtArtifacts,
    schema: Optional[Schema],
    schema_name: str,
    target_dir: Path,
    load_id: str,
    error: Optional[Exception],
) -> PipelineTrace:
    builder = DbtTraceBuilder(
        pipeline,
        output,
        output_nodes,
        schema or Schema(schema_name),
        artifacts,
        load_id,
        input_datasets,
        str(target_dir),
    )
    error_message = _failure_message(error, _failed_node_reasons(artifacts)) if error else None
    trace = builder.build(error, error_message)
    payload = trace_payload(trace, _dbt_version(artifacts))
    _send_trace(trace, payload, pipeline, state_payload(trace, [schema]) if schema else None)
    return trace


def _report_run(
    pipeline: dlt.Pipeline,
    client: SqlJobClientBase,
    source: BoundDataset,
    artifacts: DbtArtifacts,
    target_dir: Path,
    load_id: str,
    config: DbtJobConfiguration,
    error: Optional[Exception],
) -> Tuple[PipelineTrace, Optional[Schema]]:
    """Reports a run that `dbt run` wrote its results for, failed or not."""
    schema_name = schema_name_for(artifacts.project_name, pipeline.pipeline_name)
    datasets = _output_datasets(config, artifacts, _pipeline_dataset(pipeline, client))
    output = _output_dataset(pipeline, client, _reported_dataset(datasets), schema_name)
    output_nodes = [(node, run) for node, run in artifacts.built if output.holds(node)]
    if config.output_datasets and not output_nodes:
        # the name may be misspelled
        logger.warning(
            f"The dbt run built nothing in dataset `{output.physical_name}`, which"
            " `output_datasets` names: it is reported without outputs"
        )
    # before the schema of this run is stored: an input carries the schemas it was read with
    input_datasets = _input_datasets(pipeline, client, source, artifacts, output_nodes, schema_name)
    if config.count_rows:
        _count_rows(pipeline, output, output_nodes, schema_name, config.count_views)
    schema = _report_schema(
        pipeline, output, artifacts, schema_name, config, load_id if error is None else None
    )
    trace = _report_trace(
        pipeline,
        output,
        output_nodes,
        input_datasets,
        artifacts,
        schema,
        schema_name,
        target_dir,
        load_id,
        error,
    )
    return trace, schema


def _artifacts_of_run(
    target_dir: Path, artifacts: Optional[DbtArtifacts], dbt_log: Optional[DbtLog]
) -> Dict[str, Optional[str]]:
    """Files in the target folder that this run wrote, with the dbt invocation id of each."""
    if artifacts is not None:
        return {
            MANIFEST_FILE: invocation_id_of(artifacts.manifest),
            RUN_RESULTS_FILE: invocation_id_of(artifacts.run_results),
        }
    log_errors = dbt_log.errors() if dbt_log else []
    failed_invocation_id = log_errors[-1].invocation_id if log_errors else None
    if not failed_invocation_id or read_manifest_invocation_id(target_dir) != failed_invocation_id:
        # run results in the folder are of another command, ie. `dbt seed`
        return {}
    return {MANIFEST_FILE: failed_invocation_id}


def _send_artifacts(
    pipeline: dlt.Pipeline,
    target_dir: Path,
    artifacts: Optional[DbtArtifacts],
    dbt_log: Optional[DbtLog],
) -> None:
    try:
        dsn = pipeline.run_context.runtime_config.dlthub_dsn
        if not dsn:
            return
        for file_name, invocation_id in _artifacts_of_run(target_dir, artifacts, dbt_log).items():
            try:
                send_artifact(dsn, target_dir / file_name, invocation_id)
            except Exception as exc:
                logger.warning(f"Could not send dbt's `{file_name}` to dltHub: {exc}")
    except Exception as exc:
        logger.warning(f"Could not send dbt's artifacts to dltHub: {exc}")


@with_config(
    spec=DbtJobConfiguration, sections=(DBT_JOB_SECTION,), section_arg_name="pipeline_name"
)
def _run(
    pipeline: dlt.Pipeline,
    pipeline_name: str,
    source_dataset: Optional[dlt.Dataset] = None,
    interval: Optional[TAnyTimeInterval] = None,
    raise_on_error: bool = True,
    project_name: Optional[str] = None,
    project_dir: str = dlt.config.value,
    count_rows: bool = False,
    count_views: bool = False,
    send_schema: bool = True,
    store_schema: bool = True,
    send_artifacts: bool = True,
    run_params: Optional[List[str]] = None,
    output_datasets: Optional[List[str]] = None,
    config: DbtJobConfiguration = None,
) -> DbtRunOutcome:
    """Runs dbt with `config` resolved in `dbt_job.<pipeline_name>`, then `dbt_job`. Arguments
    named like its fields are the explicit values of `config`."""
    run_params = list(config.run_params or [])
    started_at = datetime.now(timezone.utc)
    load_id = create_load_id()
    results: Sequence[DBTNodeResult] = ()
    error: Optional[Exception] = None
    client: Optional[SqlJobClientBase] = None
    source: Optional[BoundDataset] = None
    target_dir: Optional[Path] = None
    dbt_log: Optional[DbtLog] = None
    try:
        _check_dbt_installed()
        _check_run_params(run_params)
        _check_output_datasets(config.output_datasets)
        project_path = _resolve_project_dir(config.project_dir)
        _check_project_name(project_path, project_name)
        client = _destination_client(pipeline)
        source = _source_dataset(pipeline, client, source_dataset)
        dbt_log = DbtLog(project_path)
        target_dir = resolve_target_dir(project_path, run_params)
        results, error = _run_dbt(
            pipeline,
            client,
            source,
            project_path,
            target_dir,
            run_params,
            interval,
            load_id,
        )
    except Exception as exc:
        error = exc

    trace: Optional[PipelineTrace] = None
    schema: Optional[Schema] = None
    artifacts: Optional[DbtArtifacts] = None
    if client is not None and source is not None and target_dir is not None:
        try:
            artifacts = _read_run_artifacts(target_dir)
            if artifacts is not None:
                if dbt_log is not None:
                    artifacts.loaded_seeds = dbt_log.loaded_seeds()
                trace, schema = _report_run(
                    pipeline, client, source, artifacts, target_dir, load_id, config, error
                )
            elif error is None:
                error = DbtRunResultsMissing(str(target_dir))
        except Exception as exc:
            logger.error(f"Could not report the dbt run: {exc}")
            if error is None:
                # dbt built the models: the job fails so the missing report is not overlooked
                error = DbtRunReportFailed(str(exc))
                error.__cause__ = exc
    if trace is None:
        trace = _report_failure(pipeline, error, results, dbt_log, started_at)
    if config.send_artifacts and target_dir is not None:
        _send_artifacts(pipeline, target_dir, artifacts, dbt_log)

    if error and raise_on_error:
        raise error
    return DbtRunOutcome(trace, results, error, schema)


def run(
    pipeline: dlt.Pipeline,
    project_dir: Optional[str] = None,
    source_dataset: Optional[dlt.Dataset] = None,
    interval: Optional[TAnyTimeInterval] = None,
    raise_on_error: bool = True,
    count_rows: Optional[bool] = None,
    count_views: Optional[bool] = None,
    send_schema: Optional[bool] = None,
    store_schema: Optional[bool] = None,
    send_artifacts: Optional[bool] = None,
    run_params: Optional[Sequence[str]] = None,
    output_datasets: Optional[Sequence[str]] = None,
    project_name: Optional[str] = None,
) -> DbtRunOutcome:
    """Runs a dbt project on the destination of `pipeline` and reports it to dltHub as a run of
    that pipeline: the models as tables, their lineage and their dlt schema.

    dbt runs in the current Python environment with `dbt deps`, `dbt seed` and `dbt run`, so
    `dbt-core` and the dbt adapter of the destination must be installed. Credentials come from
    the destination of the pipeline: no `profiles.yml` is needed. A run that fails is reported as
    failed before its error is raised.

    Arguments left as None are read from the `dbt_job` config section, `dbt_job.<pipeline_name>`
    first, see `DbtJobConfiguration`.

    Args:
        pipeline (dlt.Pipeline): Pipeline the run is reported as. Its dataset is the target schema
            of dbt, passed to the project as the `destination_dataset_name` variable.
        project_dir (Optional[str]): Folder with `dbt_project.yml`. A relative path starts at the
            workspace directory.
        source_dataset (Optional[dlt.Dataset]): Dataset the dbt sources are in, on the destination
            of the pipeline. Its name is passed to the project as the `source_dataset_name`
            variable. Defaults to the dataset of the pipeline.
        interval (Optional[TAnyTimeInterval]): `[start, end)` for microbatch models, ie.
            `dlt.current.interval()`.
        raise_on_error (bool): Raise what failed the run. When off, the error is in the outcome.
        count_rows (Optional[bool]): Count the rows of the models that the dbt adapter reports no
            count for. Queries each such table and gives its size, not the rows written. Defaults
            to False.
        count_views (Optional[bool]): With `count_rows`, also count views, which executes them.
            Defaults to False.
        send_schema (Optional[bool]): Report the columns of the models as a dlt schema, read from
            the destination. Defaults to True.
        store_schema (Optional[bool]): Also store that schema with the models, which creates
            `_dlt_version` and `_dlt_loads` in their dataset. Defaults to True.
        send_artifacts (Optional[bool]): Send dbt's `manifest.json` and `run_results.json` to
            dltHub. Defaults to True.
        run_params (Optional[Sequence[str]]): Parameters of `dbt run`, ie. `["--select", "marts"]`.
        output_datasets (Optional[Sequence[str]]): Dataset to report the run for, as the
            destination names it. By default the one that holds the final models of the run. One
            name at most.
        project_name (Optional[str]): Name the dbt project must have, as `name` in
            `dbt_project.yml`. Not checked when the name there cannot be read, ie. it is jinja.

    Returns:
        DbtRunOutcome: The reported trace, dbt's node results and the dlt schema of the models.

    Raises:
        DBTRunnerException: dbt failed.
        IncrementalSchemaOutOfSyncError: An incremental model no longer matches its table. The
            table is not rebuilt.
        CalledProcessError: The dbt subprocess died.
        DbtJobConfigurationError: The run cannot start with the arguments or configuration.
        DbtRunReportFailed: dbt built the models and the run could not be reported.
    """
    explicit_config: Dict[str, Any] = dict(
        without_none({
            "project_dir": os.fspath(project_dir) if project_dir is not None else None,
            "count_rows": count_rows,
            "count_views": count_views,
            "send_schema": send_schema,
            "store_schema": store_schema,
            "send_artifacts": send_artifacts,
            "run_params": list(run_params) if run_params is not None else None,
            "output_datasets": list(output_datasets) if output_datasets is not None else None,
        })
    )
    return _run(
        pipeline=pipeline,
        pipeline_name=pipeline.pipeline_name,
        source_dataset=source_dataset,
        interval=interval,
        raise_on_error=raise_on_error,
        project_name=project_name,
        **explicit_config,
    )
