from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedDatabaseAllowedIpCreate")


@_attrs_define
class ManagedDatabaseAllowedIpCreate:
    """
    Attributes:
        cidr (str): An address or CIDR range. A bare address is normalised to `/32` or `/128`.
        description (str): Required. An allow-list nobody can explain is one nobody dares prune later.
        acknowledge_public (bool | Unset): Required to add `0.0.0.0/0`. Opening a database to the whole internet is
            allowed but must never happen by pasting a value somebody half understood. Default: False.
    """

    cidr: str
    description: str
    acknowledge_public: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cidr = self.cidr

        description = self.description

        acknowledge_public = self.acknowledge_public

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cidr": cidr,
                "description": description,
            }
        )
        if acknowledge_public is not UNSET:
            field_dict["acknowledge_public"] = acknowledge_public

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cidr = d.pop("cidr")

        description = d.pop("description")

        acknowledge_public = d.pop("acknowledge_public", UNSET)

        managed_database_allowed_ip_create = cls(
            cidr=cidr,
            description=description,
            acknowledge_public=acknowledge_public,
        )

        managed_database_allowed_ip_create.additional_properties = d
        return managed_database_allowed_ip_create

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
