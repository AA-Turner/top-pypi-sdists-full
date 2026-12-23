from __future__ import annotations

import functools
from collections.abc import Callable, Sequence
from typing import Any, TypeVar, overload

from dlt.common.typing import ParamSpec

import dlt
from dlt.common import logger
from dlt.common.exceptions import ValueErrorWithKnownValues
from dlt.extract import DltResource, DltSource
from dlt.extract.decorators import (
    DltSourceFactoryWrapper,
    ResourceFactory,
    TResourceFunParams,
    TDltResourceImpl,
    SourceFactory,
    TDltSourceImpl,
    TSourceFunParams,
)
from dlt.common.schema import TColumnSchema, TTableSchema, utils as schema_utils

from dlthub.data_quality.checks._base import LazyCheck
from dlthub.data_quality.checks import checks
from dlthub.data_quality.checks.checks import requires_match
from dlthub.data_quality.metrics._base import TRenameName, rename_arguments
from dlthub.data_quality.typing import (
    CHECKS_HINT_KEY,
    TSourceChecksDefinitions,
    TSourceChecksHints,
    TCheckHint,
)


P = ParamSpec("P")
R = TypeVar("R")
TDltSourceOrResource = TypeVar("TDltSourceOrResource", DltSource, DltResource)


def get_schema_check_hints(schema: dlt.Schema) -> TSourceChecksHints:
    """Get all checks hints stored on the schema.

    This excludes internal dlt tables and columns, and checks defined on
    incomplete* tables and columns.

    *An incomplete table or column is typically the result of hints defined
    via `@dlt.resource` but not having received data yet.
    """
    checks_hints: TSourceChecksHints = {
        "dataset": [],
        "tables": {},
    }

    if schema.settings.get(CHECKS_HINT_KEY):
        # TODO add `CHECKS_HINT_KEY` to `dlt.Schema.settings` typing in `dlt-hub/dlt`
        checks_hints["dataset"] = schema.settings[CHECKS_HINT_KEY]["dataset"]  # type: ignore[literal-required]

    for table_schema in schema.data_tables(seen_data_only=True):
        table_name = table_schema["name"]
        if table_schema.get(CHECKS_HINT_KEY) is None:
            continue

        checks_hints["tables"][table_name] = table_schema[CHECKS_HINT_KEY]  # type: ignore[literal-required]

    return checks_hints


def create_check_hints_from_schema(schema: dlt.Schema) -> TSourceChecksHints:
    """Hints of checks derived from hints of columns and references of tables in `schema`:
    not nullable, unique and primary key columns, and references that require a match.
    Columns that did not receive data are not checked."""
    checks_hints: TSourceChecksHints = {
        "dataset": [],
        "tables": {},
    }
    data_table_names = set(schema.data_table_names(seen_data_only=True))

    for table_schema in schema.data_tables(seen_data_only=True):
        table_name = table_schema["name"]
        table_checks_hints = checks_hints["tables"].setdefault(table_name, [])
        primary_key: list[str] = []
        for column_name, column_schema in table_schema["columns"].items():
            if schema_utils.is_dlt_table_or_column(column_name, schema._dlt_tables_prefix):
                continue
            if column_schema.get("primary_key") is True:
                primary_key.append(column_name)
            # a column with hints but without data may not exist in the destination
            if schema_utils.is_complete_column(column_schema):
                table_checks_hints.extend(_column_hints_to_check_hints(column_name, column_schema))

        # a compound primary key is checked once over all its columns
        if primary_key and _has_complete_columns(table_schema, primary_key):
            table_checks_hints.append(
                TCheckHint(name="is_primary_key", args={"columns": primary_key})
            )

        # references to tables that have no data or belong to another schema are not checked
        for reference in table_schema.get("references") or []:
            referenced_table = reference["referenced_table"]
            if (
                requires_match(reference)
                and referenced_table in data_table_names
                and _has_complete_columns(table_schema, reference["columns"])
                and _has_complete_columns(
                    schema.tables[referenced_table], reference["referenced_columns"]
                )
            ):
                table_checks_hints.append(
                    _check_def_to_hints(checks.references(reference["columns"]))
                )

    return checks_hints


def _has_complete_columns(table_schema: TTableSchema, column_names: Sequence[str]) -> bool:
    columns = table_schema["columns"]
    return all(
        name in columns and schema_utils.is_complete_column(columns[name]) for name in column_names
    )


def get_check_definitions_from_schema_hints(schema: dlt.Schema) -> TSourceChecksDefinitions:
    """Checks derived from hints of columns and references of tables in `schema`, see
    `create_check_hints_from_schema`."""
    checks_hints = create_check_hints_from_schema(schema)
    return {
        "dataset": [],
        "tables": {
            table_name: [_check_hints_to_def(check_hint) for check_hint in table_checks_hints]
            for table_name, table_checks_hints in checks_hints["tables"].items()
            if table_checks_hints
        },
    }


def _column_hints_to_check_hints(
    column_name: str, column_schema: TColumnSchema
) -> list[TCheckHint]:
    check_hints: list[TCheckHint] = []
    if column_schema.get("nullable") is False:
        check_hints.append(
            TCheckHint(
                name="is_not_null",
                args={"column": column_name},
            )
        )

    if column_schema.get("unique") is True or column_schema.get("row_key") is True:
        check_hints.append(
            TCheckHint(
                name="is_unique",
                args={"column": column_name},
            )
        )

    return check_hints


def get_check_definitions_from_schema(schema: dlt.Schema) -> TSourceChecksDefinitions:
    checks_hints = get_schema_check_hints(schema)
    if checks_hints["dataset"]:
        logger.warning(
            "Checks registered on a source are not supported and will not be executed:"
            f" {checks_hints['dataset']}. Register them on resources instead."
        )
    return {
        "dataset": [],
        "tables": {
            table_name: [_check_hints_to_def(check_hint) for check_hint in table_checks_hints]
            for table_name, table_checks_hints in checks_hints["tables"].items()
        },
    }


def rename_check(
    check: LazyCheck, rename_column: TRenameName, rename_table: TRenameName
) -> LazyCheck:
    """Built-in `check` with the names of columns and tables in its arguments renamed. Other
    checks are returned as they are, with the names as written."""
    if not _is_built_in_check(check):
        return check
    arguments = rename_arguments(check.arguments, rename_column, rename_table)
    if arguments == dict(check.arguments):
        return check
    check_cls: Any = type(check)
    return check_cls(**arguments)  # type: ignore[no-any-return]


def ensure_check_columns(check: LazyCheck, schema: dlt.Schema, table_name: str) -> None:
    """Raises if built-in `check` names a column that `table_name` of `schema` does not have.

    Raises:
        ValueErrorWithKnownValues: If a column is not in the table.
    """
    if not _is_built_in_check(check):
        return
    columns = schema.get_table_columns(table_name)
    for key in ("column", "columns"):
        names = check.arguments.get(key) or []
        for name in [names] if isinstance(names, str) else names:
            if name not in columns:
                raise ValueErrorWithKnownValues(
                    f"column of table `{table_name}`", name, list(columns)
                )


def _is_built_in_check(check: LazyCheck) -> bool:
    return getattr(checks, check.name, None) is type(check)


def _check_def_to_hints(check: LazyCheck) -> TCheckHint:
    if not _is_built_in_check(check):
        raise ValueError(
            f"Check `{check.name}` is not a built-in check and can't be stored with the schema."
            " Pass it to `dq.run(checks=...)` instead."
        )
    return TCheckHint(
        name=check.name,
        args=dict(check.arguments),
    )


def _check_hints_to_def(check_hints: TCheckHint) -> LazyCheck:
    check_def: LazyCheck = getattr(checks, check_hints["name"])(**check_hints["args"])
    return check_def


@overload
def with_checks(
    *checks: LazyCheck,
) -> Callable[[R], R]:
    # decorator pattern
    pass


@overload
def with_checks(
    source_or_resource: SourceFactory[TSourceFunParams, TDltSourceImpl],
    *checks: LazyCheck,
) -> SourceFactory[TSourceFunParams, TDltSourceImpl]:
    # adapter pattern for source factory (@dlt.source before call)
    pass


@overload
def with_checks(
    source_or_resource: ResourceFactory[TResourceFunParams, TDltResourceImpl],
    *checks: LazyCheck,
) -> ResourceFactory[TResourceFunParams, TDltResourceImpl]:
    # adapter pattern for resource factory (@dlt.resource before call)
    pass


@overload
def with_checks(
    source_or_resource: TDltSourceOrResource,
    *checks: LazyCheck,
) -> TDltSourceOrResource:
    # adapter pattern for instantiated source or resource
    pass


def with_checks(
    source_or_resource: Any = None,
    *checks: LazyCheck,
) -> Any:
    """Register checks on the source, resource, transformer or transformation."""

    # this function receives arguments from all overloads. we support both decorator and adapter
    # use so the first argument can be a check (decorate) - in this case we return a wrapper
    # that receives decorated object
    if isinstance(source_or_resource, LazyCheck):
        return functools.partial(_with_checks, checks=(source_or_resource,) + checks)

    if source_or_resource is None and not checks:
        raise ValueError(
            "`with_checks()` requires at least one check definition or a source/resource argument."
        )

    # if first argument is not a check, we have adapter pattern where we assume source or resource
    return _with_checks(source_or_resource=source_or_resource, checks=checks)


def _with_checks(
    source_or_resource: Any,
    checks: Sequence[LazyCheck],
) -> Any:
    if isinstance(source_or_resource, (DltSource, DltSourceFactoryWrapper)):
        raise ValueError(
            "`with_checks()` can't be applied to a source because checks are evaluated on"
            " tables. Apply it to the resources of the source instead."
        )
    elif isinstance(source_or_resource, DltResource):
        # resolving checks outside allows to fail early
        resource_check_hints = [_check_def_to_hints(check) for check in checks]
        # NOTE could store checks hints under `additional_table_hints`
        # which would prevent rewriting the whole `_hints` and avoid `dlt` typing complaining
        source_or_resource._set_hints(
            source_or_resource._hints.copy() | {CHECKS_HINT_KEY: resource_check_hints}  # type: ignore[arg-type]
        )

    else:
        raise ValueError(
            f"`with_checks()` is applied on unsupported object type `{type(source_or_resource)}`"
        )

    return source_or_resource
