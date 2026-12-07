from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_database_query_result_rows_item import SiteDatabaseQueryResultRowsItem


T = TypeVar("T", bound="SiteDatabaseQueryResult")


@_attrs_define
class SiteDatabaseQueryResult:
    """One guarded statement's outcome.

    Attributes:
        ok (bool):
        verb (str):  Example: SELECT.
        write (bool):
        dry_run (bool | Unset): True when a write was rolled back as a preview.
        error (str | Unset): MySQL's own refusal, when `ok` is false.
        affected (int | Unset): Rows a write changed (or would change).
        cache_flushed (bool | Unset): True when a committed write also flushed WordPress's object cache, so the next
            read sees the new value (P3-069). Absent on reads and previews.
        total_rows (int | Unset):
        columns (list[str] | Unset):
        rows (list[SiteDatabaseQueryResultRowsItem] | Unset):
    """

    ok: bool
    verb: str
    write: bool
    dry_run: bool | Unset = UNSET
    error: str | Unset = UNSET
    affected: int | Unset = UNSET
    cache_flushed: bool | Unset = UNSET
    total_rows: int | Unset = UNSET
    columns: list[str] | Unset = UNSET
    rows: list[SiteDatabaseQueryResultRowsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        verb = self.verb

        write = self.write

        dry_run = self.dry_run

        error = self.error

        affected = self.affected

        cache_flushed = self.cache_flushed

        total_rows = self.total_rows

        columns: list[str] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = self.columns

        rows: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.rows, Unset):
            rows = []
            for rows_item_data in self.rows:
                rows_item = rows_item_data.to_dict()
                rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "verb": verb,
                "write": write,
            }
        )
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if error is not UNSET:
            field_dict["error"] = error
        if affected is not UNSET:
            field_dict["affected"] = affected
        if cache_flushed is not UNSET:
            field_dict["cache_flushed"] = cache_flushed
        if total_rows is not UNSET:
            field_dict["total_rows"] = total_rows
        if columns is not UNSET:
            field_dict["columns"] = columns
        if rows is not UNSET:
            field_dict["rows"] = rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_database_query_result_rows_item import SiteDatabaseQueryResultRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        ok = d.pop("ok")

        verb = d.pop("verb")

        write = d.pop("write")

        dry_run = d.pop("dry_run", UNSET)

        error = d.pop("error", UNSET)

        affected = d.pop("affected", UNSET)

        cache_flushed = d.pop("cache_flushed", UNSET)

        total_rows = d.pop("total_rows", UNSET)

        columns = cast(list[str], d.pop("columns", UNSET))

        _rows = d.pop("rows", UNSET)
        rows: list[SiteDatabaseQueryResultRowsItem] | Unset = UNSET
        if _rows is not UNSET:
            rows = []
            for rows_item_data in _rows:
                rows_item = SiteDatabaseQueryResultRowsItem.from_dict(rows_item_data)

                rows.append(rows_item)

        site_database_query_result = cls(
            ok=ok,
            verb=verb,
            write=write,
            dry_run=dry_run,
            error=error,
            affected=affected,
            cache_flushed=cache_flushed,
            total_rows=total_rows,
            columns=columns,
            rows=rows,
        )

        site_database_query_result.additional_properties = d
        return site_database_query_result

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
