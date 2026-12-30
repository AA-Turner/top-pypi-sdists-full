from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TRunArgs")


@_attrs_define
class TRunArgs:
    """
    Attributes:
        base_path (str | Unset):
        port (int | Unset):
    """

    base_path: str | Unset = UNSET
    port: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        base_path = self.base_path

        port = self.port

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if base_path is not UNSET:
            field_dict["base_path"] = base_path
        if port is not UNSET:
            field_dict["port"] = port

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        base_path = d.pop("base_path", UNSET)

        port = d.pop("port", UNSET)

        t_run_args = cls(
            base_path=base_path,
            port=port,
        )

        t_run_args.additional_properties = d
        return t_run_args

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
