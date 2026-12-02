from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RunSiteDatabaseQueryBody")


@_attrs_define
class RunSiteDatabaseQueryBody:
    """
    Attributes:
        sql (str): One SQL statement. A trailing `;` is allowed. Example: SELECT option_name FROM wp_options WHERE
            autoload = 'yes' LIMIT 10.
        allow_write (bool | Unset): Permit `INSERT`/`UPDATE`/`DELETE`/`REPLACE`. Default: False.
        dry_run (bool | Unset): Run a write and roll it back, answering the rows it would change. Default: False.
        max_rows (int | Unset): Rows returned for a read. Default: 100.
    """

    sql: str
    allow_write: bool | Unset = False
    dry_run: bool | Unset = False
    max_rows: int | Unset = 100

    def to_dict(self) -> dict[str, Any]:
        sql = self.sql

        allow_write = self.allow_write

        dry_run = self.dry_run

        max_rows = self.max_rows

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sql": sql,
            }
        )
        if allow_write is not UNSET:
            field_dict["allow_write"] = allow_write
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if max_rows is not UNSET:
            field_dict["max_rows"] = max_rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sql = d.pop("sql")

        allow_write = d.pop("allow_write", UNSET)

        dry_run = d.pop("dry_run", UNSET)

        max_rows = d.pop("max_rows", UNSET)

        run_site_database_query_body = cls(
            sql=sql,
            allow_write=allow_write,
            dry_run=dry_run,
            max_rows=max_rows,
        )

        return run_site_database_query_body
