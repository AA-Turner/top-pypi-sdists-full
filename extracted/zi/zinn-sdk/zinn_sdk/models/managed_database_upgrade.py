from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ManagedDatabaseUpgrade")


@_attrs_define
class ManagedDatabaseUpgrade:
    """
    Attributes:
        engine_version (str): The engine major to move to. Must be one this platform offers for the database's own
            engine, and newer than its current one. ⛔ Compared as version numbers, not as text: `"9.7" <= "10.0"` is true as
            a string, so a text comparison would refuse a legitimate upgrade as a downgrade.
    """

    engine_version: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        engine_version = self.engine_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "engine_version": engine_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        engine_version = d.pop("engine_version")

        managed_database_upgrade = cls(
            engine_version=engine_version,
        )

        managed_database_upgrade.additional_properties = d
        return managed_database_upgrade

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
