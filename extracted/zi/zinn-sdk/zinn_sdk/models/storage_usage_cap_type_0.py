from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StorageUsageCapType0")


@_attrs_define
class StorageUsageCapType0:
    """The hard cap, or `null` when the plan states none (then there is no limit beyond the overage price and no cap
    wording is shown). At the cap new uploads are refused with `422` `code: STORAGE_CAP_REACHED`; stored files can still
    be read and deleted. The figure is the latest COMPLETE measurement, so an incomplete reading never engages it. An
    upgrade lifts it at once.

        Attributes:
            limit_gb (int): The allowance plus the plan's `object_storage_overage_cap_gb`.
            overage_cap_gb (int): GB past the allowance (billed as overage) before uploads stop.
            reached (bool): Whether new uploads are refused now.
    """

    limit_gb: int
    overage_cap_gb: int
    reached: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        limit_gb = self.limit_gb

        overage_cap_gb = self.overage_cap_gb

        reached = self.reached

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "limit_gb": limit_gb,
                "overage_cap_gb": overage_cap_gb,
                "reached": reached,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        limit_gb = d.pop("limit_gb")

        overage_cap_gb = d.pop("overage_cap_gb")

        reached = d.pop("reached")

        storage_usage_cap_type_0 = cls(
            limit_gb=limit_gb,
            overage_cap_gb=overage_cap_gb,
            reached=reached,
        )

        storage_usage_cap_type_0.additional_properties = d
        return storage_usage_cap_type_0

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
