"""Reads dbt's `manifest.json` and `run_results.json` into the records the report needs."""

import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

import yaml

from dlt.common import json, logger
from dlt.common.time import ensure_datetime_in_tz

from dlthub.dbt.destinations import rows_written

PROJECT_FILE = "dbt_project.yml"
DEFAULT_TARGET_PATH = "target"
TARGET_PATH_FLAG = "--target-path"
TARGET_PATH_ENV = "DBT_TARGET_PATH"
MANIFEST_FILE = "manifest.json"
RUN_RESULTS_FILE = "run_results.json"

BUILDABLE_TYPES = {"model", "seed", "snapshot"}

STATUS_SUCCESS = "success"
STATUS_SKIPPED = "skipped"

WRITE_DISPOSITION = {
    "table": "replace",
    "view": "replace",
    "seed": "replace",
    "incremental": "append",
    "snapshot": "merge",
    "materialized_view": "replace",
}
# incremental strategies that update existing rows
MERGE_STRATEGIES = {"merge", "delete+insert", "microbatch"}


@dataclass
class DbtNode:
    """A model, seed, snapshot or source of the dbt manifest."""

    unique_id: str
    name: str
    resource_type: str
    schema: str
    """physical schema (dlt: dataset) of the relation"""
    identifier: str
    """physical table name: alias for models, identifier for sources"""
    materialized: Optional[str]
    depends_on: List[str]
    original_file_path: str
    """relative to the dbt project, with `/` separators"""
    package_name: str
    incremental_strategy: Optional[str] = None
    relation_name: Optional[str] = None
    """the relation as dbt renders it in SQL, with the database"""
    database: Optional[str] = None

    @property
    def is_seed(self) -> bool:
        return self.resource_type == "seed"

    @property
    def is_ephemeral(self) -> bool:
        return self.materialized == "ephemeral"

    @property
    def has_relation(self) -> bool:
        """True when dbt builds a relation for the node."""
        return self.resource_type in BUILDABLE_TYPES and not self.is_ephemeral

    @property
    def write_disposition(self) -> Optional[str]:
        if self.materialized == "incremental" and self.incremental_strategy in MERGE_STRATEGIES:
            return "merge"
        return WRITE_DISPOSITION.get(self.materialized or "")


class DbtDataset(NamedTuple):
    """A physical schema (dlt: dataset) that holds relations of the project."""

    name: str
    """the schema as dbt spells it"""
    database: Optional[str] = None

    def __str__(self) -> str:
        return f"{self.database}.{self.name}" if self.database else self.name


@dataclass
class DbtNodeRun:
    """The result of one node in `run_results.json`."""

    unique_id: str
    status: str
    """dbt's status, verbatim. The set depends on the dbt version, ie. `partial success` of a
    microbatch model with failed batches"""
    execution_time: float
    started_at: datetime
    finished_at: datetime
    rows_affected: Optional[int]
    """rows the node wrote, None when not known. `count_rows` fills in the size of the relation"""
    message: Optional[str]
    adapter_response: Dict[str, Any] = field(default_factory=dict)

    @property
    def completed(self) -> bool:
        return self.status == STATUS_SUCCESS


@dataclass
class DbtArtifacts:
    """Manifest and run results of one dbt invocation."""

    invocation_id: str
    started_at: datetime
    generated_at: datetime
    nodes: Dict[str, DbtNode]
    runs: Dict[str, DbtNodeRun]
    manifest: Dict[str, Any]
    run_results: Dict[str, Any]
    loaded_seeds: Dict[str, Optional[str]] = field(default_factory=dict)
    """`relation_name` each seed was loaded into by `dbt seed` of this job, by unique id"""

    @property
    def project_name(self) -> str:
        """Name of the root dbt project."""
        return str((self.manifest.get("metadata") or {}).get("project_name") or "")

    @property
    def dbt_version(self) -> Optional[str]:
        version = (self.run_results.get("metadata") or {}).get("dbt_version")
        return str(version) if version else None

    @property
    def relations(self) -> List[DbtNode]:
        """Nodes that own a relation, also those this invocation did not build."""
        return sorted((n for n in self.nodes.values() if n.has_relation), key=lambda n: n.unique_id)

    @property
    def built(self) -> List[Tuple[DbtNode, DbtNodeRun]]:
        """Nodes owning a relation that dbt attempted in this invocation, in run order."""
        return [(node, run) for node, run in self._relation_runs() if run.status != STATUS_SKIPPED]

    @property
    def skipped(self) -> List[Tuple[DbtNode, DbtNodeRun]]:
        """Nodes owning a relation that dbt skipped, ie. after a failure upstream, in run order."""
        return [(node, run) for node, run in self._relation_runs() if run.status == STATUS_SKIPPED]

    def leaves(self) -> List[DbtNode]:
        """Final models of this invocation, attempted or skipped, in run order: relations of the
        root project that no other of them reads, directly or through any other node."""
        in_run = {
            node.unique_id: node
            for node, _ in self._relation_runs()
            if node.package_name == self.project_name
        }
        upstream: Set[str] = set()
        stack = list(in_run)
        while stack:
            node = self.nodes.get(stack.pop())
            for parent in node.depends_on if node else []:
                if parent not in upstream:
                    upstream.add(parent)
                    stack.append(parent)
        return [node for unique_id, node in in_run.items() if unique_id not in upstream]

    def output_datasets(
        self, dataset_name: str, fold: Callable[[str], str] = str.casefold
    ) -> List[DbtDataset]:
        """Datasets that hold the final models, the dataset of the run first. Without final
        models, `dataset_name` alone. Names are equal when `fold` makes them equal."""

        def _key(node: DbtNode) -> Tuple[str, str]:
            return fold(node.schema), fold(node.database or "")

        leaves = self.leaves()
        if not leaves:
            return [DbtDataset(dataset_name)]
        leaf_count: Dict[Tuple[str, str], int] = {}
        datasets: Dict[Tuple[str, str], DbtDataset] = {}
        for leaf in sorted(leaves, key=lambda node: node.unique_id):
            key = _key(leaf)
            leaf_count[key] = leaf_count.get(key, 0) + 1
            datasets.setdefault(key, DbtDataset(leaf.schema, leaf.database))
        relation_count: Dict[Tuple[str, str], int] = {}
        for node, _ in self._relation_runs():
            relation_count[_key(node)] = relation_count.get(_key(node), 0) + 1
        dataset_key = fold(dataset_name)
        ranked = sorted(
            datasets,
            key=lambda key: (
                key[0] != dataset_key,
                -leaf_count[key],
                -relation_count[key],
                key,
            ),
        )
        return [datasets[key] for key in ranked]

    def input_tables(self, node: DbtNode) -> Dict[str, List[str]]:
        """Input tables of `node` by dataset: what it reads that this run did not build or load."""
        by_dataset: Dict[str, Set[str]] = {}
        for dep in self._inputs(node):
            if dep.schema and not self._is_loaded_seed(dep):
                by_dataset.setdefault(dep.schema, set()).add(dep.identifier)
        return {name: sorted(tables) for name, tables in by_dataset.items()}

    def input_seeds(self, node: DbtNode) -> List[DbtNode]:
        """Seeds that `node` reads and this job loaded, other seeds are in `input_tables`."""
        seeds = [dep for dep in self._inputs(node) if self._is_loaded_seed(dep)]
        return sorted(seeds, key=lambda seed: seed.unique_id)

    def downstream(self) -> Dict[str, List[DbtNode]]:
        """Nodes of this invocation, attempted or skipped, that read a node directly or through
        ephemeral models, by the unique id of the node read."""
        children: Dict[str, List[DbtNode]] = {}
        for node, _ in self._relation_runs():
            for parent in self._parents(node):
                children.setdefault(parent.unique_id, []).append(node)
        return children

    def _inputs(self, node: DbtNode) -> List[DbtNode]:
        """Relations and sources `node` reads that this run did not build, followed through
        ephemeral models and the relations it built."""
        built = {built_node.unique_id for built_node, _ in self.built}
        inputs: List[DbtNode] = []
        stack = self._parents(node)
        seen: Set[str] = set()
        while stack:
            dep = stack.pop()
            if dep.unique_id in seen:
                continue
            seen.add(dep.unique_id)
            if dep.unique_id in built:
                stack.extend(self._parents(dep))
            else:
                inputs.append(dep)
        return inputs

    def _is_loaded_seed(self, node: DbtNode) -> bool:
        return (
            node.is_seed
            and node.unique_id in self.loaded_seeds
            # `dbt seed` runs without `run_params`: it may load the seed into another relation
            and self.loaded_seeds[node.unique_id] == node.relation_name
        )

    def _relation_runs(self) -> List[Tuple[DbtNode, DbtNodeRun]]:
        relation_runs = []
        for unique_id, run in self.runs.items():
            node = self.nodes.get(unique_id)
            if node is not None and node.has_relation:
                relation_runs.append((node, run))
        return relation_runs

    def _parents(self, node: DbtNode) -> List[DbtNode]:
        """Relations and sources `node` reads directly or through ephemeral models."""
        parents: Dict[str, DbtNode] = {}
        stack = list(node.depends_on)
        seen: Set[str] = set()
        while stack:
            unique_id = stack.pop()
            if unique_id in seen:
                continue
            seen.add(unique_id)
            dep = self.nodes.get(unique_id)
            if dep is None:
                continue
            if dep.is_ephemeral:
                stack.extend(dep.depends_on)
            else:
                parents[unique_id] = dep
        return list(parents.values())


def _parse_timestamp(value: Optional[str], default: datetime) -> datetime:
    if not value:
        return default
    # dbt writes UTC, with or without the zone
    return ensure_datetime_in_tz(value, timezone.utc)


def _flag_value(params: Sequence[str], flag: str) -> Optional[str]:
    for index, param in enumerate(params):
        if param == flag and index + 1 < len(params):
            return params[index + 1]
        if param.startswith(flag + "="):
            return param[len(flag) + 1 :]
    return None


def _project_setting(project_dir: Path, key: str) -> Optional[str]:
    try:
        project = yaml.safe_load((project_dir / PROJECT_FILE).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        logger.warning(f"Could not read `{key}` from `{PROJECT_FILE}`: {exc}")
        return None
    value = project.get(key) if isinstance(project, dict) else None
    # jinja is rendered by dbt only
    if not isinstance(value, str) or "{{" in value:
        return None
    return value


def read_project_name(project_dir: Path) -> Optional[str]:
    return _project_setting(project_dir, "name")


def _project_target_path(project_dir: Path) -> Optional[str]:
    return _project_setting(project_dir, "target-path")


def resolve_target_dir(project_dir: Path, run_params: Sequence[str] = ()) -> Path:
    """Folder `dbt run` writes its artifacts to, found by dbt's precedence."""
    target_path = (
        _flag_value(run_params, TARGET_PATH_FLAG)
        or os.environ.get(TARGET_PATH_ENV)
        or _project_target_path(project_dir)
        or DEFAULT_TARGET_PATH
    )
    return project_dir / target_path


def _node_from_manifest(unique_id: str, raw: Dict[str, Any]) -> DbtNode:
    config = raw.get("config") or {}
    resource_type = raw["resource_type"]
    materialized: Optional[str]
    if resource_type == "source":
        identifier = raw.get("identifier") or raw["name"]
        materialized = None
    else:
        identifier = raw.get("alias") or raw["name"]
        materialized = config.get("materialized") or ("seed" if resource_type == "seed" else None)
    return DbtNode(
        unique_id=unique_id,
        name=raw["name"],
        resource_type=resource_type,
        schema=raw.get("schema") or "",
        identifier=identifier,
        materialized=materialized,
        depends_on=list((raw.get("depends_on") or {}).get("nodes") or []),
        # dbt writes OS specific separators
        original_file_path=(raw.get("original_file_path") or "").replace("\\", "/"),
        package_name=raw.get("package_name") or "",
        incremental_strategy=config.get("incremental_strategy"),
        relation_name=raw.get("relation_name"),
        database=raw.get("database"),
    )


def _read_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def invocation_id_of(artifact: Mapping[str, Any]) -> Optional[str]:
    invocation_id = (artifact.get("metadata") or {}).get("invocation_id")
    return str(invocation_id) if invocation_id else None


def read_manifest_invocation_id(target_dir: Path) -> Optional[str]:
    path = target_dir / MANIFEST_FILE
    return invocation_id_of(_read_json(path)) if path.is_file() else None


def _read_nodes(manifest: Mapping[str, Any]) -> Dict[str, DbtNode]:
    nodes: Dict[str, DbtNode] = {}
    for unique_id, raw in (manifest.get("nodes") or {}).items():
        if raw.get("resource_type") in BUILDABLE_TYPES:
            nodes[unique_id] = _node_from_manifest(unique_id, raw)
    for unique_id, raw in (manifest.get("sources") or {}).items():
        nodes[unique_id] = _node_from_manifest(unique_id, raw)
    return nodes


def _invocation_times(run_results: Mapping[str, Any]) -> Tuple[datetime, datetime]:
    """When the dbt invocation started and when its results were written."""
    meta = run_results.get("metadata") or {}
    generated_at = _parse_timestamp(meta.get("generated_at"), datetime.now(timezone.utc))
    # dbt writes `invocation_started_at` since 1.10: before, the first node's start stands in
    first_node_at = min(
        (
            _parse_timestamp(timing.get("started_at"), generated_at)
            for result in run_results.get("results") or []
            for timing in result.get("timing") or []
        ),
        default=generated_at,
    )
    return _parse_timestamp(meta.get("invocation_started_at"), first_node_at), generated_at


def _adapter_type(manifest: Mapping[str, Any]) -> Optional[str]:
    adapter_type = (manifest.get("metadata") or {}).get("adapter_type")
    return str(adapter_type).lower() if adapter_type else None


def _node_run_from_result(
    raw: Mapping[str, Any],
    invocation_started_at: datetime,
    adapter_type: Optional[str],
    materialized: Optional[str],
) -> DbtNodeRun:
    timing = {t.get("name"): t for t in raw.get("timing") or []}
    step = timing.get("execute") or timing.get("compile") or {}
    execution_time = float(raw.get("execution_time") or 0.0)
    started_at = _parse_timestamp(step.get("started_at"), invocation_started_at)
    finished_at = _parse_timestamp(
        step.get("completed_at"), started_at + timedelta(seconds=execution_time)
    )
    adapter_response = raw.get("adapter_response") or {}
    return DbtNodeRun(
        unique_id=raw["unique_id"],
        status=str(raw.get("status")),
        execution_time=execution_time,
        started_at=started_at,
        finished_at=finished_at,
        rows_affected=rows_written(adapter_type, materialized, adapter_response),
        message=raw.get("message"),
        adapter_response=adapter_response,
    )


def read_artifacts(target_dir: Path) -> DbtArtifacts:
    """Reads `manifest.json` and `run_results.json` from dbt's target folder."""
    manifest = _read_json(target_dir / MANIFEST_FILE)
    run_results = _read_json(target_dir / RUN_RESULTS_FILE)

    started_at, generated_at = _invocation_times(run_results)
    nodes = _read_nodes(manifest)
    adapter_type = _adapter_type(manifest)
    runs = []
    for raw in run_results.get("results") or []:
        node = nodes.get(raw["unique_id"])
        materialized = node.materialized if node else None
        runs.append(_node_run_from_result(raw, started_at, adapter_type, materialized))
    invocation_id = invocation_id_of(run_results)
    return DbtArtifacts(
        invocation_id=invocation_id or f"dbt-{int(started_at.timestamp())}",
        started_at=started_at,
        generated_at=generated_at,
        nodes=nodes,
        runs={run.unique_id: run for run in runs},
        manifest=manifest,
        run_results=run_results,
    )
