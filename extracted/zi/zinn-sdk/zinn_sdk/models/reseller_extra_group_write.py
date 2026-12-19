from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_extra_group_write_group import ResellerExtraGroupWriteGroup

T = TypeVar("T", bound="ResellerExtraGroupWrite")


@_attrs_define
class ResellerExtraGroupWrite:
    """
    Attributes:
        group (ResellerExtraGroupWriteGroup):
        on (bool):
    """

    group: ResellerExtraGroupWriteGroup
    on: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        group = self.group.value

        on = self.on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "group": group,
                "on": on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        group = ResellerExtraGroupWriteGroup(d.pop("group"))

        on = d.pop("on")

        reseller_extra_group_write = cls(
            group=group,
            on=on,
        )

        reseller_extra_group_write.additional_properties = d
        return reseller_extra_group_write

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
