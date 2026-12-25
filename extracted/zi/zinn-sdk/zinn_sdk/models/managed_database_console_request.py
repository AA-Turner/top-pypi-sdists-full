from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_console_request_mode import ManagedDatabaseConsoleRequestMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedDatabaseConsoleRequest")


@_attrs_define
class ManagedDatabaseConsoleRequest:
    """
    Attributes:
        statement (str): One SQL statement, or one Valkey command line (`HGETALL user:1`).
        mode (ManagedDatabaseConsoleRequestMode | Unset): `write` commits and needs `databases.manage`. Default:
            ManagedDatabaseConsoleRequestMode.READ.
    """

    statement: str
    mode: ManagedDatabaseConsoleRequestMode | Unset = ManagedDatabaseConsoleRequestMode.READ
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        statement = self.statement

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "statement": statement,
            }
        )
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        statement = d.pop("statement")

        _mode = d.pop("mode", UNSET)
        mode: ManagedDatabaseConsoleRequestMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = ManagedDatabaseConsoleRequestMode(_mode)

        managed_database_console_request = cls(
            statement=statement,
            mode=mode,
        )

        managed_database_console_request.additional_properties = d
        return managed_database_console_request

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
