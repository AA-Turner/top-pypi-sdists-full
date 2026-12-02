from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TransferPlatform")


@_attrs_define
class TransferPlatform:
    """
    Attributes:
        code (str):
        name (str):
        can_host (bool): Whether we can build this platform on our hosting ("move it onto our hosting"). Every listed
            target can receive a store; this decides only whether we can also build the new store for the customer.
    """

    code: str
    name: str
    can_host: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        can_host = self.can_host

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "can_host": can_host,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        can_host = d.pop("can_host")

        transfer_platform = cls(
            code=code,
            name=name,
            can_host=can_host,
        )

        transfer_platform.additional_properties = d
        return transfer_platform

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
