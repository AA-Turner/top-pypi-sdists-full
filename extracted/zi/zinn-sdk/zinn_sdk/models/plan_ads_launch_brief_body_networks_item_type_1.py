from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plan_ads_launch_brief_body_networks_item_type_1_network import (
    PlanAdsLaunchBriefBodyNetworksItemType1Network,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="PlanAdsLaunchBriefBodyNetworksItemType1")


@_attrs_define
class PlanAdsLaunchBriefBodyNetworksItemType1:
    """
    Attributes:
        network (PlanAdsLaunchBriefBodyNetworksItemType1Network):
        connection_id (UUID | Unset):
    """

    network: PlanAdsLaunchBriefBodyNetworksItemType1Network
    connection_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network.value

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
            }
        )
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network = PlanAdsLaunchBriefBodyNetworksItemType1Network(d.pop("network"))

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        plan_ads_launch_brief_body_networks_item_type_1 = cls(
            network=network,
            connection_id=connection_id,
        )

        plan_ads_launch_brief_body_networks_item_type_1.additional_properties = d
        return plan_ads_launch_brief_body_networks_item_type_1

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
