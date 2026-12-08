"""Builds a dlt `PipelineTrace` out of dbt artifacts, so a dbt run is reported as a pipeline run.

- extract step: one resource per output with its `hints` and lineage `inputs`
- normalize step: row counts of the outputs that have one, the only place the platform reads
  them from
- load step: one job per node of the run with the dbt graph in `followup_jobs`, `outputs`, and
  the duration of the dbt run
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from dlt.common.destination.reference import (
    Destination,
    DestinationReference,
    describe_dataset_location,
)
from dlt.common.metrics import (
    DataWriterAndCustomMetrics,
    DataWriterMetrics,
    ExtractMetrics,
    LoadJobMetrics,
    LoadMetrics,
    NormalizeMetrics,
    TDataLocation,
    TDatasetDataLocation,
)
from dlt.common.pipeline import ExtractInfo, LoadInfo, NormalizeInfo, SupportsPipeline
from dlt.common.runtime.exec_info import get_execution_context
from dlt.common.schema import Schema
from dlt.common.schema.utils import is_valid_schema_name, normalize_schema_name
from dlt.common.storages.load_package import (
    LoadJobInfo,
    LoadPackageInfo,
    ParsedLoadJobFileName,
    TJobFileFormat,
)
from dlt.common.utils import digest128, uniq_id
from dlt.destinations.job_client_impl import SqlJobClientBase
from dlt.pipeline.platform import TPipelineSyncPayload
from dlt.pipeline.trace import PipelineStepTrace, PipelineTrace, get_exception_traces

from dlthub.dbt import naming
from dlthub.dbt.artifacts import DbtArtifacts, DbtNode, DbtNodeRun
from dlthub.dbt.schema import X_DBT_MATERIALIZATION, X_DBT_UNIQUE_ID

ENGINE = "dbt"
JOB_FILE_FORMAT: TJobFileFormat = "sql"
CODE_LOCATION_KIND = "code"
"""kind of a data location that dlt reports for data originating in code"""


def _writer_metrics(rows: int, created_at: datetime) -> DataWriterMetrics:
    return DataWriterMetrics(
        file_path="",
        items_count=rows,
        file_size=0,
        created=created_at.timestamp(),
        last_modified=created_at.timestamp(),
    )


def _node_hints(node: DbtNode, table_name: str) -> Dict[str, Any]:
    hints: Dict[str, Any] = {
        "table_name": table_name,
        X_DBT_UNIQUE_ID: node.unique_id,
        X_DBT_MATERIALIZATION: node.materialized,
    }
    if node.write_disposition:
        hints["write_disposition"] = node.write_disposition
    return hints


def _seed_location(seed: DbtNode, table_name: str, resource_name: str) -> TDataLocation:
    """A seed read by `resource_name`, located by its file in the dbt project."""
    location: TDataLocation = {
        "kind": CODE_LOCATION_KIND,
        # the platform keeps one node per location in a workspace: the package name keeps the
        # seeds of two dbt projects apart
        "location": "/".join(part for part in (seed.package_name, seed.original_file_path) if part),
        "resource_name": resource_name,
    }
    # the table the seed was loaded as: the platform lists it on the edge to the pipeline
    location["tables"] = [table_name]  # type: ignore[typeddict-unknown-key]
    location["is_materialized"] = False  # type: ignore[typeddict-unknown-key]
    return location


class BoundDataset(NamedTuple):
    """A dataset on the destination of the pipeline that the run reads or writes. Names in it are
    compared and spelled as its destination decides."""

    name: str
    """name of the dataset as the run that writes it reports it"""
    physical_name: str
    """the schema that holds its tables"""
    client: SqlJobClientBase
    """client bound to the dataset, connected like the pipeline"""
    schemas: Sequence[Schema] = ()
    """dlt schemas stored in the dataset, by name"""

    def comparison_key(self, name: str) -> str:
        """`name` as the destination tells identifiers apart."""
        return naming.comparison_key(name, self.client.capabilities)

    def table_name(self, identifier: str) -> str:
        """The table of a relation in the dataset, named as dlt spells it."""
        return naming.dlt_spelling(identifier, self.client.capabilities)

    def is_named(self, name: str) -> bool:
        """True when `name` names this dataset on its destination."""
        return self.comparison_key(name) == self.comparison_key(self.physical_name)

    def holds(self, node: DbtNode) -> bool:
        """True for a relation that dbt builds in this dataset."""
        return self.is_named(node.schema)

    def schemas_of(self, tables: Sequence[str]) -> List[Schema]:
        """Stored schemas describing any of `tables`, else an empty one named after the dataset."""
        keys = {self.comparison_key(table) for table in tables}
        described = [
            schema
            for schema in self.schemas
            if not keys.isdisjoint(self.comparison_key(table) for table in schema.tables)
        ]
        if described:
            return described
        name = self.name if is_valid_schema_name(self.name) else normalize_schema_name(self.name)
        return [Schema(name)]


class DbtTraceBuilder:
    def __init__(
        self,
        pipeline: SupportsPipeline,
        output: BoundDataset,
        output_nodes: Sequence[Tuple[DbtNode, DbtNodeRun]],
        schema: Schema,
        artifacts: DbtArtifacts,
        load_id: str,
        input_datasets: Mapping[str, BoundDataset],
        target_dir: str,
    ) -> None:
        """
        Args:
            pipeline: The pipeline the run is reported as.
            output: The dataset the run is reported for.
            output_nodes: Relations the run built in `output`, in run order.
            schema: dlt schema of the models.
            artifacts: Manifest and run results of the dbt invocation.
            load_id: Load id of the run, the one passed to dbt.
            input_datasets: Datasets dbt read from, by the name dbt's manifest gives them.
            target_dir: dbt's target folder.
        """
        self.pipeline = pipeline
        self.output = output
        self.output_nodes = output_nodes
        self.schema = schema
        self.artifacts = artifacts
        self.load_id = load_id
        self.input_datasets = input_datasets
        self.target_dir = target_dir

    def _table(self, node: DbtNode) -> str:
        return self.output.table_name(node.identifier)

    def _input_location(
        self, dataset_name: str, resource_name: str, tables: Sequence[str]
    ) -> TDatasetDataLocation:
        dataset = self.input_datasets[dataset_name]
        tables = sorted({dataset.table_name(table) for table in tables})
        location = describe_dataset_location(
            dataset.client.config,
            dataset.client.capabilities,
            dataset.schemas_of(tables),
            resource_name,
            tables,
            physical_dataset_name=dataset.physical_name,
        )
        # the client of a source dataset is bound to its physical name
        location["dataset_name"] = dataset.name
        # dbt reads by SQL at load: the platform shows the rows of such an input as unknown
        location["is_materialized"] = False  # type: ignore[typeddict-unknown-key]
        return location

    def _output_location(self, node: DbtNode) -> TDatasetDataLocation:
        return describe_dataset_location(
            self.output.client.config,
            self.output.client.capabilities,
            [self.schema],
            self._table(node),
            [self._table(node)],
            physical_dataset_name=self.output.physical_name,
        )

    def _table_metrics(self) -> Dict[str, DataWriterMetrics]:
        started_at = self.artifacts.started_at
        return {
            self._table(node): _writer_metrics(run.rows_affected, started_at)
            for node, run in self.output_nodes
            if run.rows_affected is not None
        }

    def extract_info(self, package: LoadPackageInfo) -> ExtractInfo:
        started_at = self.artifacts.started_at
        inputs: List[TDataLocation] = []
        dag: List[Tuple[str, str]] = []
        resource_metrics: Dict[str, DataWriterAndCustomMetrics] = {}
        hints: Dict[str, Dict[str, Any]] = {}
        for node, run in self.output_nodes:
            resource_name = self._table(node)
            resource_metrics[resource_name] = DataWriterAndCustomMetrics(
                # dbt does not tell how many rows a model read
                *_writer_metrics(0, started_at),
                custom_metrics={"dbt_status": run.status, "dbt_execution_time": run.execution_time},
            )
            hints[resource_name] = _node_hints(node, resource_name)
            # the platform keeps one parent per resource: a resource is its own parent, as dlt
            # writes one without a parent, and the dbt graph is in `followup_jobs` of the load step
            dag.append((resource_name, resource_name))
            for dataset_name, tables in self.artifacts.input_tables(node).items():
                inputs.append(self._input_location(dataset_name, resource_name, tables))
            for seed in self.artifacts.input_seeds(node):
                inputs.append(_seed_location(seed, self._table(seed), resource_name))
        metrics: ExtractMetrics = {
            "started_at": started_at,
            "finished_at": started_at,
            "schema_name": self.schema.name,
            "job_metrics": {},
            "table_metrics": {},
            "resource_metrics": resource_metrics,
            "dag": dag,
            "hints": hints,
            "inputs": inputs,
        }
        return ExtractInfo(
            pipeline=self.pipeline,
            metrics={self.load_id: [metrics]},
            extract_data_info=[],
            loads_ids=[self.load_id],
            load_packages=[package],
            first_run=False,
        )

    def normalize_info(self, package: LoadPackageInfo) -> NormalizeInfo:
        started_at = self.artifacts.started_at
        metrics: NormalizeMetrics = {
            "started_at": started_at,
            "finished_at": started_at,
            "job_metrics": {},
            "table_metrics": self._table_metrics(),
        }
        return NormalizeInfo(
            pipeline=self.pipeline,
            metrics={self.load_id: [metrics]},
            loads_ids=[self.load_id],
            load_packages=[package],
            first_run=False,
        )

    def _job_file(self, node: DbtNode) -> ParsedLoadJobFileName:
        return ParsedLoadJobFileName(
            table_name=self._table(node),
            file_id=digest128(node.unique_id)[:10],
            retry_count=0,
            file_format=JOB_FILE_FORMAT,
        )

    def load_package(self, failed: bool = False) -> LoadPackageInfo:
        jobs: Dict[str, List[LoadJobInfo]] = {
            "new_jobs": [],
            "started_jobs": [],
            "completed_jobs": [],
            "failed_jobs": [],
        }
        for node, run in self.artifacts.built:
            state = "completed_jobs" if run.completed else "failed_jobs"
            jobs[state].append(
                LoadJobInfo(
                    state=state,  # type: ignore[arg-type]
                    file_path=node.original_file_path,
                    file_size=0,
                    created_at=run.started_at,
                    elapsed=run.execution_time,
                    job_file_info=self._job_file(node),
                    failed_message=None if run.completed else (run.message or run.status),
                )
            )
        for node, run in self.artifacts.skipped:
            # not attempted: neither completed nor failed
            jobs["new_jobs"].append(
                LoadJobInfo(
                    state="new_jobs",
                    file_path=node.original_file_path,
                    file_size=0,
                    created_at=run.started_at,
                    elapsed=run.execution_time,
                    job_file_info=self._job_file(node),
                    failed_message=None,
                )
            )
        return LoadPackageInfo(
            load_id=self.load_id,
            package_path=self.target_dir,
            state="aborted" if failed else "loaded",
            schema=self.schema,  # gives the package its schema_name / schema_hash
            # no schema update: `tables` on a package means "this load migrated the schema"
            schema_update={},
            completed_at=self.artifacts.generated_at,
            jobs=jobs,  # type: ignore[arg-type]
        )

    def _outputs(self) -> List[TDatasetDataLocation]:
        outputs: List[TDatasetDataLocation] = []
        for node, run in self.output_nodes:
            if not run.completed:
                continue
            outputs.append(self._output_location(node))
        return outputs

    def load_info(self, package: LoadPackageInfo) -> LoadInfo:
        job_metrics: Dict[str, LoadJobMetrics] = {}
        downstream = self.artifacts.downstream()
        for node, run in self.artifacts.built:
            job_id = self._job_file(node).job_id()
            job_metrics[job_id] = LoadJobMetrics(
                job_id=job_id,
                file_path=node.original_file_path,
                table_name=self._table(node),
                started_at=run.started_at,
                finished_at=run.finished_at,
                state="completed" if run.completed else "failed",
                remote_url=None,
                retry_count=0,
                followup_jobs=[
                    self._job_file(child).job_id() for child in downstream.get(node.unique_id, [])
                ],
            )
        starts = [run.started_at for _, run in self.artifacts.built] or [self.artifacts.started_at]
        ends = [run.finished_at for _, run in self.artifacts.built] or [self.artifacts.generated_at]
        metrics: LoadMetrics = {
            "started_at": min(starts),
            "finished_at": max(ends),
            "job_metrics": job_metrics,
            "dataset_name": self.output.physical_name,
            "outputs": self._outputs(),
        }
        config = self.output.client.config
        return LoadInfo(
            pipeline=self.pipeline,
            metrics={self.load_id: [metrics]},
            destination_type=DestinationReference.normalize_type(config.destination_type),
            destination_displayable_credentials=str(config),
            destination_name=(
                config.destination_name or Destination.to_name(config.destination_type)
            ),
            environment=config.environment,
            staging_type=None,
            staging_name=None,
            staging_displayable_credentials=None,
            destination_fingerprint=config.fingerprint(),
            dataset_name=self.output.physical_name,
            loads_ids=[self.load_id],
            load_packages=[package],
            first_run=False,
        )

    def build(
        self, error: Optional[BaseException] = None, error_message: Optional[str] = None
    ) -> PipelineTrace:
        """Builds the trace of the dbt run. `error` fails the load step, with `error_message` as
        its text."""
        package = self.load_package(failed=error is not None)
        started = self.artifacts.started_at
        finished = datetime.now(timezone.utc)
        # all dbt time is in the load step: nothing was extracted or normalized
        extract = PipelineStepTrace(
            span_id=uniq_id(),
            step="extract",
            started_at=started,
            finished_at=started,
            step_info=self.extract_info(package),
        )
        normalize = PipelineStepTrace(
            span_id=uniq_id(),
            step="normalize",
            started_at=started,
            finished_at=started,
            step_info=self.normalize_info(package),
        )
        load = PipelineStepTrace(
            span_id=uniq_id(),
            step="load",
            started_at=started,
            finished_at=finished,
            step_info=self.load_info(package),
            step_exception=(error_message or str(error)) if error else None,
            exception_traces=get_exception_traces(error) if error else None,
        )
        return PipelineTrace(
            transaction_id=self.artifacts.invocation_id,
            pipeline_name=self.pipeline.pipeline_name,
            # dlt's context, not dbt's: the platform reads `library` as the dlt version of the run
            # and draws lineage only for versions that report it
            execution_context=get_execution_context(),
            started_at=started,
            steps=[extract, normalize, load],
            finished_at=finished,
            resolved_config_values=[],
        )


def failed_trace(
    pipeline_name: str,
    transaction_id: str,
    error: BaseException,
    error_message: str,
    started_at: datetime,
) -> PipelineTrace:
    """The trace of a failed run that is not reported from dbt's results, ie. no node ran: a single
    extract step that carries the error, and no load package."""
    finished = datetime.now(timezone.utc)
    extract = PipelineStepTrace(
        span_id=uniq_id(),
        step="extract",
        started_at=started_at,
        finished_at=finished,
        step_exception=error_message,
        exception_traces=get_exception_traces(error),
    )
    return PipelineTrace(
        transaction_id=transaction_id,
        pipeline_name=pipeline_name,
        execution_context=get_execution_context(),
        started_at=started_at,
        steps=[extract],
        finished_at=finished,
        resolved_config_values=[],
    )


def trace_payload(trace: PipelineTrace, dbt_version: Optional[str]) -> Dict[str, Any]:
    """The JSON body sent to the platform: the trace with the `engine` that ran it."""
    payload = trace.asdict()
    payload["engine"] = {"name": ENGINE, "version": dbt_version}
    return payload


def state_payload(
    trace: PipelineTrace, schemas: Sequence[Schema]
) -> Optional[TPipelineSyncPayload]:
    """The `state` payload that feeds the platform's schema views, as a pipeline sends it after
    its load step."""
    load_info = trace.last_load_info
    if load_info is None:
        return None
    return TPipelineSyncPayload(
        pipeline_name=trace.pipeline_name,
        destination_name=load_info.destination_name,
        destination_displayable_credentials=load_info.destination_displayable_credentials,
        destination_fingerprint=load_info.destination_fingerprint,
        dataset_name=load_info.dataset_name,
        schemas=[schema.to_dict() for schema in schemas],
    )
