from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.managed_database_allowed_ip import ManagedDatabaseAllowedIp


T = TypeVar("T", bound="ManagedDatabaseAllowedIpList")


@_attrs_define
class ManagedDatabaseAllowedIpList:
    """
    Attributes:
        allowed_ips (list[ManagedDatabaseAllowedIp]):
    """

    allowed_ips: list[ManagedDatabaseAllowedIp]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed_ips = []
        for allowed_ips_item_data in self.allowed_ips:
            allowed_ips_item = allowed_ips_item_data.to_dict()
            allowed_ips.append(allowed_ips_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed_ips": allowed_ips,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.managed_database_allowed_ip import ManagedDatabaseAllowedIp  # noqa: PLC0415

        d = dict(src_dict)
        allowed_ips = []
        _allowed_ips = d.pop("allowed_ips")
        for allowed_ips_item_data in _allowed_ips:
            allowed_ips_item = ManagedDatabaseAllowedIp.from_dict(allowed_ips_item_data)

            allowed_ips.append(allowed_ips_item)

        managed_database_allowed_ip_list = cls(
            allowed_ips=allowed_ips,
        )

        managed_database_allowed_ip_list.additional_properties = d
        return managed_database_allowed_ip_list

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
