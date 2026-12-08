"""Describes the relations of a dbt project in a dataset as a dlt `Schema`.

The schema depends only on the manifest and on what the dataset holds, not on what a run built:
its version hash moves only when the models change.
"""

from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, cast

from dlt.common.schema import Schema
from dlt.common.schema.typing import TColumnSchema, TTableSchemaColumns
from dlt.common.schema.utils import new_table, normalize_schema_name
from dlt.destinations.job_client_impl import SqlJobClientBase

from dlthub.dbt.artifacts import DbtNode
from dlthub.dbt.destinations import sync_catalog
from dlthub.dbt.naming import dbt_column_spelling

X_DBT_UNIQUE_ID = "x-dbt-unique-id"
X_DBT_MATERIALIZATION = "x-dbt-materialization"
X_DBT_PROJECT = "x-dbt-project"
"""The dbt project or installed package that defines the node."""

SCHEMA_NAME_PREFIX = "dbt_"
"""Keeps the schema of the models apart from the schema of a dlt source named like the project"""

TModelHints = Dict[str, Any]
"""`{"description": str, "columns": {name: column hints}, "table": {hint: value}}` of a dbt node"""

# generic tests of dbt-core (no namespace) that state a column constraint
_TEST_HINTS: Mapping[str, TColumnSchema] = {
    "unique": {"unique": True},
    "not_null": {"nullable": False},
}
# dbt constraint types (model contracts) that dlt has a column hint for
_CONSTRAINT_HINTS: Mapping[str, TColumnSchema] = {
    "not_null": {"nullable": False},
    "unique": {"unique": True},
    "primary_key": {"primary_key": True, "nullable": False},
}
SCD2_MERGE_STRATEGY = "scd2"
# dbt snapshot meta columns, keyed as in `snapshot_meta_column_names`, and their `scd2` hints
_SNAPSHOT_COLUMN_HINTS: Mapping[str, Mapping[str, Any]] = {
    "dbt_valid_from": {"x-valid-from": True},
    "dbt_valid_to": {"x-valid-to": True},
    "dbt_scd_id": {"x-row-version": True},
}


def schema_name_for(project_name: str, fallback: str) -> str:
    return normalize_schema_name(SCHEMA_NAME_PREFIX + (project_name or fallback))


def _model_hints_of(hints: Dict[str, TModelHints], unique_id: str) -> TModelHints:
    return hints.setdefault(unique_id, {"description": "", "columns": {}})


def _column_hints_of(
    hints: Dict[str, TModelHints], unique_id: str, column_name: str
) -> Dict[str, Any]:
    columns = _model_hints_of(hints, unique_id)["columns"]
    return cast(Dict[str, Any], columns.setdefault(column_name, {}))


def _add_declared_hints(
    hints: Dict[str, TModelHints], unique_id: str, node: Mapping[str, Any]
) -> None:
    """Adds descriptions and model contract constraints."""
    if node.get("description"):
        _model_hints_of(hints, unique_id)["description"] = node["description"]

    def _add_constraint(constraint: Any, column_names: Iterable[str]) -> None:
        hint = _CONSTRAINT_HINTS.get(str((constraint or {}).get("type")))
        if hint:
            for column_name in column_names:
                _column_hints_of(hints, unique_id, column_name).update(hint)

    for column_name, column in (node.get("columns") or {}).items():
        if column.get("description"):
            _column_hints_of(hints, unique_id, column_name)["description"] = column["description"]
        for constraint in column.get("constraints") or []:
            _add_constraint(constraint, [column_name])
    for constraint in node.get("constraints") or []:
        _add_constraint(constraint, (constraint or {}).get("columns") or [])


def _column_test_hint(test: Mapping[str, Any]) -> Optional[Tuple[str, str, TColumnSchema]]:
    """The (model unique id, column name, hint) a test states, None if it states no constraint."""
    meta = test.get("test_metadata") or {}
    if meta.get("namespace"):
        return None  # a test of a package may mean something else than dbt-core's
    hint = _TEST_HINTS.get(meta.get("name"))
    column_name = test.get("column_name") or (meta.get("kwargs") or {}).get("column_name")
    if not hint or not column_name:
        return None
    config = test.get("config") or {}
    if config.get("enabled") is False:
        return None
    if config.get("where"):
        return None  # holds for a subset of rows only
    depends_on = (test.get("depends_on") or {}).get("nodes") or []
    # `attached_node` since dbt 1.5; before that a column test depends on its model only
    unique_id = test.get("attached_node") or (depends_on[0] if len(depends_on) == 1 else None)
    if not unique_id:
        return None
    return unique_id, column_name, hint


def _add_inferred_primary_key(
    hints: Dict[str, TModelHints], unique_id: str, node: Mapping[str, Any]
) -> None:
    """Adds the primary key dbt infers from the tests of a model (dbt >= 1.9)."""
    for column_name in node.get("primary_key") or []:
        _column_hints_of(hints, unique_id, column_name).update(_CONSTRAINT_HINTS["primary_key"])


def _add_snapshot_hints(
    hints: Dict[str, TModelHints], unique_id: str, node: Mapping[str, Any]
) -> None:
    """Describes a snapshot as dlt describes an `scd2` table."""
    config = node.get("config") or {}
    # renamed meta columns, dbt >= 1.9
    names = config.get("snapshot_meta_column_names") or {}
    _model_hints_of(hints, unique_id).setdefault("table", {})["x-merge-strategy"] = (
        SCD2_MERGE_STRATEGY
    )
    for meta_column, hint in _SNAPSHOT_COLUMN_HINTS.items():
        _column_hints_of(hints, unique_id, names.get(meta_column) or meta_column).update(hint)
    # dbt marks the current record with NULL. `dbt_valid_to_current` replaces NULL with an SQL
    # expression, which is not a timestamp dlt can hold
    if not config.get("dbt_valid_to_current"):
        valid_to = names.get("dbt_valid_to") or "dbt_valid_to"
        _column_hints_of(hints, unique_id, valid_to)["x-active-record-timestamp"] = None


def model_hints(manifest: Mapping[str, Any]) -> Dict[str, TModelHints]:
    """Hints that the manifest declares for each node, by unique id. They state intent: `dbt test`
    is not run and constraints are not enforced."""
    nodes: Mapping[str, Any] = manifest.get("nodes") or {}
    models = {
        unique_id: node for unique_id, node in nodes.items() if node.get("resource_type") != "test"
    }
    tests = [node for node in nodes.values() if node.get("resource_type") == "test"]

    hints: Dict[str, TModelHints] = {}
    # a later source adds to what an earlier one set
    for unique_id, node in models.items():
        _add_declared_hints(hints, unique_id, node)
        if node.get("resource_type") == "snapshot":
            _add_snapshot_hints(hints, unique_id, node)
    for test in tests:
        test_hint = _column_test_hint(test)
        if test_hint:
            unique_id, column_name, hint = test_hint
            _column_hints_of(hints, unique_id, column_name).update(hint)
    for unique_id, node in models.items():
        _add_inferred_primary_key(hints, unique_id, node)
    return hints


def _dbt_spelled_columns(
    storage_columns: TTableSchemaColumns, casefold: Callable[[str], str]
) -> TTableSchemaColumns:
    """Columns spelled by `dbt_column_spelling`, in storage order, which the version hash covers."""
    taken = {column["name"] for column in storage_columns.values()}
    columns: TTableSchemaColumns = {}
    for column in storage_columns.values():
        name = dbt_column_spelling(column["name"], casefold)
        # lower casing collides with another column, ie. unquoted `ID` next to quoted `"id"`
        if name != column["name"] and name in taken:
            name = column["name"]
        columns[name] = {**column, "name": name}
    return columns


def reflect_columns(
    client: SqlJobClientBase, nodes: Sequence[DbtNode]
) -> Dict[str, TTableSchemaColumns]:
    """Reads the columns of the relations of `nodes` from the destination, by node unique id. A
    relation not found under its name folded as the destination folds unquoted names is left out."""
    by_schema: Dict[str, List[DbtNode]] = {}
    for node in nodes:
        by_schema.setdefault(node.schema, []).append(node)

    caps = client.capabilities
    sql_client = client.sql_client
    reflected: Dict[str, TTableSchemaColumns] = {}
    with sql_client:
        sync_catalog(client)
        for schema_name, schema_nodes in by_schema.items():
            by_name = {node.identifier: node for node in schema_nodes}
            with sql_client.with_alternative_dataset_name(schema_name):
                for table_name, storage_columns in client.get_storage_tables(list(by_name)):
                    if not storage_columns:
                        continue
                    reflected[by_name[table_name].unique_id] = _dbt_spelled_columns(
                        storage_columns, caps.casefold_identifier
                    )
    return reflected


def _apply_hints(
    columns: TTableSchemaColumns, hints: Mapping[str, TColumnSchema]
) -> TTableSchemaColumns:
    folded = {name.lower(): name for name in columns}
    hinted: TTableSchemaColumns = {name: dict(column) for name, column in columns.items()}  # type: ignore[misc]
    for hint_name, hint in hints.items():
        name = hint_name if hint_name in hinted else folded.get(hint_name.lower())
        # a hint on a column the relation does not have is dropped: the schema describes storage
        if name:
            hinted[name].update(hint)
    return hinted


def build_schema(
    name: str,
    nodes: Sequence[DbtNode],
    columns: Mapping[str, TTableSchemaColumns],
    hints: Optional[Mapping[str, TModelHints]] = None,
    base: Optional[Schema] = None,
    table_name: Callable[[str], str] = str,
) -> Schema:
    """Builds the dlt schema of one dataset from reflected `columns` and declared `hints`, both by
    node unique id. `base`, the schema of the previous run, continues its version chain."""
    hints = hints or {}
    if base is not None and base.name == name:
        schema = base.clone()
        # content and hash stay the same as without `base`
        schema.drop_tables(schema.data_table_names(include_incomplete=True))
    else:
        schema = Schema(name)
    for node in sorted(nodes, key=lambda n: n.unique_id):
        node_columns = columns.get(node.unique_id)
        if not node_columns:
            continue
        node_hints = hints.get(node.unique_id) or {}
        table = new_table(
            table_name(node.identifier),
            columns=list(_apply_hints(node_columns, node_hints.get("columns") or {}).values()),
            write_disposition=node.write_disposition,  # type: ignore[arg-type]
            resource=table_name(node.identifier),
        )
        table.update(node_hints.get("table") or {})  # type: ignore[typeddict-item]
        if node_hints.get("description"):
            table["description"] = node_hints["description"]
        table[X_DBT_UNIQUE_ID] = node.unique_id  # type: ignore[literal-required]
        table[X_DBT_PROJECT] = node.package_name  # type: ignore[literal-required]
        if node.materialized:
            table[X_DBT_MATERIALIZATION] = node.materialized  # type: ignore[literal-required]
        # marks the table as materialized: `dlt.dataset()` and dlt tooling look only at such tables
        table["x-normalizer"] = {"seen-data": True}
        # not normalized: tables are named as in the trace, columns as dbt code spells them
        schema.update_table(table, normalize_identifiers=False)
    return schema


def dbt_tables(schema: Schema) -> List[str]:
    return [name for name, table in schema.tables.items() if table.get(X_DBT_UNIQUE_ID)]
