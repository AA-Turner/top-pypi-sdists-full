from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StaffPlatformTransferListVendorsItem")


@_attrs_define
class StaffPlatformTransferListVendorsItem:
    """
    Attributes:
        code (str):
        name (str):
        estimated_cost_amount_minor (int):
    """

    code: str
    name: str
    estimated_cost_amount_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        estimated_cost_amount_minor = self.estimated_cost_amount_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "estimated_cost_amount_minor": estimated_cost_amount_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        estimated_cost_amount_minor = d.pop("estimated_cost_amount_minor")

        staff_platform_transfer_list_vendors_item = cls(
            code=code,
            name=name,
            estimated_cost_amount_minor=estimated_cost_amount_minor,
        )

        staff_platform_transfer_list_vendors_item.additional_properties = d
        return staff_platform_transfer_list_vendors_item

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
