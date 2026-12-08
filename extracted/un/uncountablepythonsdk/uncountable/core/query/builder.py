from __future__ import annotations

import json
from collections.abc import Callable
from copy import copy
from dataclasses import dataclass, make_dataclass
from decimal import Decimal
from itertools import batched, product
from math import prod
from typing import TYPE_CHECKING, Self

from pkgs.argument_parser import CachedParser
from pkgs.object_reflection import replace_object
from pkgs.serialization.serial_class import serial_class
from uncountable.core.client import Client
from uncountable.core.query.column import (
    Column,
    ColumnFilter,
    EnumColumn,
    JsonColumn,
    NullableColumn,
    PrimaryKeyColumn,
    get_column_base,
)
from uncountable.core.query.row import QueryRow
from uncountable.types import (
    async_jobs_t,
    base_t,
    client_config_t,
    entity_t,
    identifier_t,
    listing_t,
)
from uncountable.types.api.entity import list_entities as list_entities_t
from uncountable.types.api.files.download_file import FileDownloadQueryEntityField

if TYPE_CHECKING:
    from uncountable.core.query.column import NonNullableColumn

_FETCH_ROW_LIMIT = 100
# IMPROVE: copies of the platform's UNMANAGED_EXTERNAL_MAX_ARRAY_LENGTH
# (main/unc/materials/external/fetch_listing.py) and max_all_filter_values
# (main/unc/materials/structured/loading/translate_spec_module/allowances.py),
# and of the range pair count in set_max_filter_range_pairs (validator.py in the
# same module), which the published SDK cannot import
_MAX_FILTER_VALUES = 50
_MAX_TOTAL_FILTER_VALUES = 100
_RANGE_FILTER_VALUE_COUNT = 2
_MAX_SPLIT_REQUESTS = 100
# IMPROVE: copy of the platform's UNMANAGED_EXTERNAL_MAX_FILTER_WIDTH
# (main/unc/materials/external/listing_filter_allowance_validation.py)
_MAX_FILTER_WIDTH = 10
_CURSOR_FILTER_VALUE_COUNT = 1
_CURSOR_FILTER_WIDTH = 1


@dataclass(frozen=True, kw_only=True)
class _IncludesFilter:
    index: int
    filter_spec: listing_t.FilterSpecInclude
    values: tuple[listing_t.FilterIdType, ...]


@dataclass(frozen=True, kw_only=True)
class _FilterBudget:
    includes_filters: tuple[_IncludesFilter, ...]
    scalar_value_count: int

    @property
    def exceeds_caps(self) -> bool:
        value_counts = [len(includes.values) for includes in self.includes_filters]
        return (
            self.scalar_value_count + sum(value_counts) > _MAX_TOTAL_FILTER_VALUES
            or max(value_counts, default=0) > _MAX_FILTER_VALUES
        )


def _scalar_filter_value_count(*, filter_spec: listing_t.FilterSpec) -> int:
    if isinstance(filter_spec, listing_t.FilterSpecDatetimeRange):
        return _RANGE_FILTER_VALUE_COUNT
    return 1


def _column_width(*, column: listing_t.ColumnIdentifier) -> int:
    match column:
        case listing_t.ColumnIdentifierEntityRefName():
            return 1
        case (
            listing_t.ColumnIdentifierTransitive()
            | listing_t.ColumnIdentifierTransitiveAggregate()
        ):
            return (
                _column_width(column=column.via)
                + _column_width(column=column.target)
                + 1
            )
        case listing_t.ColumnIdentifierIdResolving():
            return _column_width(column=column.source)


def _filter_width(*, filters: tuple[listing_t.FilterSpec, ...]) -> int:
    return sum(_column_width(column=filter_spec.column) for filter_spec in filters)


def _require_page_filter_room(*, filters: tuple[listing_t.FilterSpec, ...]) -> None:
    budget = _filter_budget(filters=filters)
    value_counts = [len(includes.values) for includes in budget.includes_filters]
    value_count = (
        budget.scalar_value_count + sum(value_counts) + _CURSOR_FILTER_VALUE_COUNT
    )
    if value_count > _MAX_TOTAL_FILTER_VALUES:
        raise ValueError(
            f"Filters with the page cursor have {value_count} values, more than the"
            f" {_MAX_TOTAL_FILTER_VALUES} the API allows"
        )
    if max(value_counts, default=0) > _MAX_FILTER_VALUES:
        raise ValueError(
            f"An includes filter has more than the {_MAX_FILTER_VALUES} values the API allows"
        )
    width = _filter_width(filters=filters) + _CURSOR_FILTER_WIDTH
    if width > _MAX_FILTER_WIDTH:
        raise ValueError(
            f"Filters with the page cursor have width {width}, more than the"
            f" {_MAX_FILTER_WIDTH} the API allows. A transitive column counts its via"
            " column, its target, and itself"
        )


def _filter_budget(*, filters: tuple[listing_t.FilterSpec, ...]) -> _FilterBudget:
    includes_filters: list[_IncludesFilter] = []
    scalar_value_count = 0
    for index, filter_spec in enumerate(filters):
        if isinstance(filter_spec, listing_t.FilterSpecInclude) and isinstance(
            filter_spec.value, tuple
        ):
            includes_filters.append(
                _IncludesFilter(
                    index=index, filter_spec=filter_spec, values=filter_spec.value
                )
            )
        else:
            scalar_value_count += _scalar_filter_value_count(filter_spec=filter_spec)
    return _FilterBudget(
        includes_filters=tuple(includes_filters),
        scalar_value_count=scalar_value_count,
    )


def _split_filters(
    *,
    filters: tuple[listing_t.FilterSpec, ...],
) -> list[tuple[listing_t.FilterSpec, ...]]:
    budget = _filter_budget(filters=filters)
    if not budget.exceeds_caps:
        return [filters]
    chunk_size = (
        min(
            _MAX_FILTER_VALUES,
            (_MAX_TOTAL_FILTER_VALUES - budget.scalar_value_count)
            // len(budget.includes_filters),
        )
        if budget.includes_filters
        else 0
    )
    if chunk_size < 1:
        raise ValueError(
            f"Filters exceed the {_MAX_TOTAL_FILTER_VALUES} total filter values the API allows"
        )
    chunked_values = [
        tuple(batched(includes.values, chunk_size))
        for includes in budget.includes_filters
    ]
    request_count = prod(len(chunks) for chunks in chunked_values)
    if request_count > _MAX_SPLIT_REQUESTS:
        includes_sizes = ", ".join(
            str(len(includes.values)) for includes in budget.includes_filters
        )
        raise ValueError(
            f"Splitting the includes filters ({includes_sizes} values) to fit the API caps"
            f" of {_MAX_FILTER_VALUES} values per filter and {_MAX_TOTAL_FILTER_VALUES} in"
            f" total would take {request_count} requests, more than the {_MAX_SPLIT_REQUESTS}"
            " the SDK allows. Lower the query complexity by filtering on fewer columns or"
            " fewer values, or query on the most selective filter and apply the rest to the"
            " rows in memory"
        )
    filter_groups: list[tuple[listing_t.FilterSpec, ...]] = []
    for value_chunks in product(*chunked_values):
        filter_group = list(filters)
        for includes, value_chunk in zip(
            budget.includes_filters, value_chunks, strict=True
        ):
            filter_group[includes.index] = replace_object(
                value=includes.filter_spec, changes={"value": value_chunk}
            )
        filter_groups.append(tuple(filter_group))
    return filter_groups


class _AsyncExportJob(QueryRow):
    id = PrimaryKeyColumn(base_type=entity_t.EntityType.ASYNC_JOB)
    status = EnumColumn(
        identifier=listing_t.ColumnIdentifierEntityRefName(
            entity_type=entity_t.EntityType.ASYNC_JOB, ref_name="core_async_job_status"
        ),
        nullable=NullableColumn,
        enum_type=async_jobs_t.AsyncJobStatus,
    )


class QueryBuilder[QueryRowT: QueryRow]:
    """
    Used in conjunction with the QueryRow and Column classes to fetch structured data from the Uncountable API.

    Create a QueryBuilder instance from a subclass of QueryRow. Use this to apply filters and fetch structured data.

    WARNING: This class is in beta and subject to breaking changes. Always check the SDK changelog for breaking changes before updating your SDK version.
    """

    def __init__(self, client: Client, model: type[QueryRowT]):
        self._filters: tuple[listing_t.FilterSpec, ...] = ()
        self._model: type[QueryRowT] = model
        self._client = client
        if base_type := model._validate_column_base_types():
            self._base_type = base_type
        else:
            raise ValueError(
                f"Failed to resolve base type of model {model.__name__}. Ensure at least one column property is defined"
            )

        column_definitions: dict[
            str, Column[object, NullableColumn | NonNullableColumn]
        ] = {
            key: value
            for cls in reversed(self._model.__mro__)
            for key, value in cls.__dict__.items()
            if isinstance(value, Column)
        }
        self._column_identifiers: tuple[listing_t.ColumnIdentifier, ...] = tuple(
            column.identifier for column in column_definitions.values()
        )
        self._property_names: tuple[str, ...] = tuple(column_definitions.keys())
        primary_key_columns = [
            (name, column)
            for name, column in column_definitions.items()
            if isinstance(column, PrimaryKeyColumn)
        ]
        self._primary_key_property: str | None = next(
            (name for name, _ in primary_key_columns), None
        )
        self._primary_key_columns: tuple[listing_t.ColumnIdentifier, ...] = tuple(
            column.identifier for _, column in primary_key_columns
        )
        json_property_names = {
            name
            for name, column in column_definitions.items()
            if isinstance(column, JsonColumn)
        }
        self._parser: CachedParser[object] = CachedParser(
            serial_class(
                unconverted_keys={*self._property_names},
                unconverted_values=json_property_names,
            )(
                make_dataclass(
                    cls_name=self._model.__name__,
                    fields=[
                        (name, value._parse_type)
                        for name, value in column_definitions.items()
                    ],
                )
            )
        )

    def filter(self, *filters: ColumnFilter) -> Self:
        for column_filter in filters:
            if get_column_base(column_filter.identifier) != self._base_type:
                raise ValueError(
                    "Filter column base type does not match query base type"
                )
        return self._with_filters(
            filters=(
                *self._filters,
                *(
                    column_filter.filter(column_filter.identifier)
                    for column_filter in filters
                ),
            )
        )

    def filter_specs(self, *specs: listing_t.FilterSpec) -> Self:
        for spec in specs:
            if get_column_base(spec.column) != self._base_type:
                raise ValueError(
                    "Filter column base type does not match query base type"
                )
        return self._with_filters(filters=(*self._filters, *specs))

    def _with_filters(self, *, filters: tuple[listing_t.FilterSpec, ...]) -> Self:
        branch = copy(self)
        branch._filters = filters
        return branch

    def _require_unsplit_filters(self) -> None:
        if _filter_budget(filters=self._filters).exceeds_caps:
            raise ValueError(
                f"Filters exceed the API caps of {_MAX_FILTER_VALUES} values per includes filter and {_MAX_TOTAL_FILTER_VALUES} in total; use all(), which splits them"
            )

    def _fetch(self, limit: int, offset: int = 0) -> list[QueryRowT]:
        if limit > _FETCH_ROW_LIMIT:
            raise ValueError(f"Fetch row limit cannot exceed {_FETCH_ROW_LIMIT}")
        rows = self._client.fetch_listing(
            entity_type=self._base_type,
            columns=list(self._column_identifiers),
            filters=listing_t.FilterNodeColumnAnd(filters=tuple(self._filters)),
            limit=limit,
            offset=offset,
        ).results
        return [self._parse_row(row.column_values) for row in rows]

    def fetch_page(
        self,
        *,
        limit: int,
        after_id: base_t.ObjectId | None = None,
        sort: list[listing_t.SortSpec] | None = None,
        _request_options: client_config_t.RequestOptions | None = None,
    ) -> list[QueryRowT]:
        if not 1 <= limit <= _FETCH_ROW_LIMIT:
            raise ValueError(f"Page limit must be between 1 and {_FETCH_ROW_LIMIT}")
        if self._primary_key_property != "id" or len(self._primary_key_columns) != 1:
            raise ValueError(
                f"fetch_page requires exactly one PrimaryKeyColumn named id on {self._model.__name__}"
            )
        _require_page_filter_room(filters=self._filters)
        filters = self._filters
        if after_id is not None:
            if sort is not None:
                raise ValueError("fetch_page with after_id sorts by the primary key")
            primary_key_column = self._primary_key_columns[0]
            filters = (
                *filters,
                listing_t.FilterSpecGreater(
                    column=primary_key_column, value=Decimal(after_id)
                ),
            )
            sort = [
                listing_t.SortSpec(
                    column=primary_key_column,
                    direction=listing_t.SortDirection.ASCENDING,
                )
            ]
        rows = self._client.fetch_listing(
            entity_type=self._base_type,
            columns=list(self._column_identifiers),
            filters=listing_t.FilterNodeColumnAnd(filters=filters),
            sort=sort,
            limit=limit,
            _request_options=_request_options,
        ).results
        return [self._parse_row(row.column_values) for row in rows]

    def _hook_after_parse_row(self, row: QueryRowT) -> None:
        pass

    def _parse_row(self, row: list[base_t.JsonValue]) -> QueryRowT:
        parsed = self._parser.parse_api({
            key: value for key, value in zip(self._property_names, row, strict=True)
        })
        parsed_model = self._model()
        for key, value in parsed.__dict__.items():
            parsed_model.__dict__[key] = value
        self._hook_after_parse_row(parsed_model)
        return parsed_model

    def one(self) -> QueryRowT:
        result = self.one_or_none()
        if result is None:
            raise ValueError("Expected one result, received 0")
        return result

    def one_or_none(self) -> QueryRowT | None:
        self._require_unsplit_filters()
        results = self._fetch(limit=2)
        if len(results) > 1:
            raise ValueError(f"Expected one result, received {len(results)}")
        if len(results) == 0:
            return None
        return results[0]

    def first(self) -> QueryRowT | None:
        self._require_unsplit_filters()
        results = self._fetch(limit=1)
        return None if len(results) == 0 else results[0]

    def all(self) -> list[QueryRowT]:
        filter_groups = _split_filters(filters=self._filters)
        if len(filter_groups) == 1:
            return self._fetch_all()
        if self._primary_key_property is None:
            raise ValueError(
                f"Splitting filters over the API caps requires a PrimaryKeyColumn on {self._model.__name__}"
            )
        rows_by_primary_key: dict[base_t.ObjectId, QueryRowT] = {}
        for filter_group in filter_groups:
            for row in self._with_filters(filters=filter_group)._fetch_all():
                rows_by_primary_key.setdefault(
                    row.__dict__[self._primary_key_property], row
                )
        return list(rows_by_primary_key.values())

    def _fetch_all(self) -> list[QueryRowT]:
        results = self._fetch(limit=_FETCH_ROW_LIMIT)
        if len(results) < _FETCH_ROW_LIMIT:
            return results

        # Generate an async listing export if the number of results >= 100
        poll_for_async_export_results = self._submit_async_export()

        # Resolve exponentially increasing pagination batches until all rows are fetched or the async job completes
        iteration_count: int = 0
        while True:
            for _ in range(2**iteration_count):
                rows = self._fetch(limit=_FETCH_ROW_LIMIT, offset=len(results))
                results.extend(rows)
                if len(rows) < _FETCH_ROW_LIMIT:
                    return results

            if export_results := poll_for_async_export_results():
                return export_results
            iteration_count += 1

    def _submit_async_export(self) -> Callable[[], list[QueryRowT] | None]:
        """
        Requests an async export of the query results. Returns a closure for polling the results of the export.
        """
        async_job_entity = self._client.export_listing(
            entity_type=self._base_type,
            columns=list(self._column_identifiers),
            filters=listing_t.FilterNodeColumnAnd(filters=tuple(self._filters)),
        ).entity
        if async_job_entity is None:
            raise ValueError("async listing export generation failed")
        async_job_status: async_jobs_t.AsyncJobStatus | str | None = None

        def poll_for_results() -> list[QueryRowT] | None:
            nonlocal async_job_status
            if async_job_status == async_jobs_t.AsyncJobStatus.ERROR:
                return None
            async_job_status = (
                QueryBuilder(client=self._client, model=_AsyncExportJob)
                .filter(_AsyncExportJob.id == async_job_entity.id)
                .one()
                .status
            )
            if async_job_status == async_jobs_t.AsyncJobStatus.COMPLETED:
                export_file = self._client.download_files(
                    file_query=FileDownloadQueryEntityField(
                        entity=entity_t.EntityIdentifier(
                            identifier_key=identifier_t.IdentifierKeyId(
                                id=async_job_entity.id
                            ),
                            type=entity_t.EntityType.ASYNC_JOB,
                        ),
                        field_key=identifier_t.IdentifierKeyRefName(
                            ref_name="unc_async_listing_export_file"
                        ),
                    )
                )[0].data.read()
                return [
                    self._parse_row(row.column_values)
                    for row in CachedParser(list_entities_t.Data)
                    .parse_api(
                        json.loads(
                            export_file,
                            parse_float=Decimal,
                        )
                    )
                    .results
                ]
            return None

        return poll_for_results
