from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsLaunchBriefNetworksItem")


@_attrs_define
class AdsLaunchBriefNetworksItem:
    """
    Attributes:
        network (str | Unset):
        status (str | Unset):
        share_pct (int | Unset):
    """

    network: str | Unset = UNSET
    status: str | Unset = UNSET
    share_pct: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        status = self.status

        share_pct = self.share_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if network is not UNSET:
            field_dict["network"] = network
        if status is not UNSET:
            field_dict["status"] = status
        if share_pct is not UNSET:
            field_dict["share_pct"] = share_pct

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network = d.pop("network", UNSET)

        status = d.pop("status", UNSET)

        share_pct = d.pop("share_pct", UNSET)

        ads_launch_brief_networks_item = cls(
            network=network,
            status=status,
            share_pct=share_pct,
        )

        ads_launch_brief_networks_item.additional_properties = d
        return ads_launch_brief_networks_item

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
