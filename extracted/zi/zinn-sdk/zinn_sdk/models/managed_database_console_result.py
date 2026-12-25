from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_console_result_mode import ManagedDatabaseConsoleResultMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedDatabaseConsoleResult")


@_attrs_define
class ManagedDatabaseConsoleResult:
    """
    Attributes:
        ok (bool):
        mode (ManagedDatabaseConsoleResultMode):
        error (str | Unset): The database's own message when `ok` is false.
        columns (list[str] | Unset):
        rows (list[list[Any]] | Unset):
        row_count (int | Unset): Rows returned, or rows changed for a write.
        truncated (bool | Unset):
        max_rows (int | Unset):
        committed (bool | Unset):
        elapsed_ms (int | Unset):
        notices (list[str] | Unset):
    """

    ok: bool
    mode: ManagedDatabaseConsoleResultMode
    error: str | Unset = UNSET
    columns: list[str] | Unset = UNSET
    rows: list[list[Any]] | Unset = UNSET
    row_count: int | Unset = UNSET
    truncated: bool | Unset = UNSET
    max_rows: int | Unset = UNSET
    committed: bool | Unset = UNSET
    elapsed_ms: int | Unset = UNSET
    notices: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        mode = self.mode.value

        error = self.error

        columns: list[str] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = self.columns

        rows: list[list[Any]] | Unset = UNSET
        if not isinstance(self.rows, Unset):
            rows = []
            for rows_item_data in self.rows:
                rows_item = rows_item_data

                rows.append(rows_item)

        row_count = self.row_count

        truncated = self.truncated

        max_rows = self.max_rows

        committed = self.committed

        elapsed_ms = self.elapsed_ms

        notices: list[str] | Unset = UNSET
        if not isinstance(self.notices, Unset):
            notices = self.notices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "mode": mode,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error
        if columns is not UNSET:
            field_dict["columns"] = columns
        if rows is not UNSET:
            field_dict["rows"] = rows
        if row_count is not UNSET:
            field_dict["row_count"] = row_count
        if truncated is not UNSET:
            field_dict["truncated"] = truncated
        if max_rows is not UNSET:
            field_dict["max_rows"] = max_rows
        if committed is not UNSET:
            field_dict["committed"] = committed
        if elapsed_ms is not UNSET:
            field_dict["elapsed_ms"] = elapsed_ms
        if notices is not UNSET:
            field_dict["notices"] = notices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        mode = ManagedDatabaseConsoleResultMode(d.pop("mode"))

        error = d.pop("error", UNSET)

        columns = cast(list[str], d.pop("columns", UNSET))

        _rows = d.pop("rows", UNSET)
        rows: list[list[Any]] | Unset = UNSET
        if _rows is not UNSET:
            rows = []
            for rows_item_data in _rows:
                rows_item = cast(list[Any], rows_item_data)

                rows.append(rows_item)

        row_count = d.pop("row_count", UNSET)

        truncated = d.pop("truncated", UNSET)

        max_rows = d.pop("max_rows", UNSET)

        committed = d.pop("committed", UNSET)

        elapsed_ms = d.pop("elapsed_ms", UNSET)

        notices = cast(list[str], d.pop("notices", UNSET))

        managed_database_console_result = cls(
            ok=ok,
            mode=mode,
            error=error,
            columns=columns,
            rows=rows,
            row_count=row_count,
            truncated=truncated,
            max_rows=max_rows,
            committed=committed,
            elapsed_ms=elapsed_ms,
            notices=notices,
        )

        managed_database_console_result.additional_properties = d
        return managed_database_console_result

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
