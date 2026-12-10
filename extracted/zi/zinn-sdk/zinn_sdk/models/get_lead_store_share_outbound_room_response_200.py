from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_lead_store_share_outbound_room_response_200_pools_item import (
        GetLeadStoreShareOutboundRoomResponse200PoolsItem,
    )


T = TypeVar("T", bound="GetLeadStoreShareOutboundRoomResponse200")


@_attrs_define
class GetLeadStoreShareOutboundRoomResponse200:
    """
    Attributes:
        day (datetime.date):
        at (datetime.datetime):
        pools (list[GetLeadStoreShareOutboundRoomResponse200PoolsItem]):
    """

    day: datetime.date
    at: datetime.datetime
    pools: list[GetLeadStoreShareOutboundRoomResponse200PoolsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        at = self.at.isoformat()

        pools = []
        for pools_item_data in self.pools:
            pools_item = pools_item_data.to_dict()
            pools.append(pools_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "at": at,
                "pools": pools,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_lead_store_share_outbound_room_response_200_pools_item import (
            GetLeadStoreShareOutboundRoomResponse200PoolsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        pools = []
        _pools = d.pop("pools")
        for pools_item_data in _pools:
            pools_item = GetLeadStoreShareOutboundRoomResponse200PoolsItem.from_dict(pools_item_data)

            pools.append(pools_item)

        get_lead_store_share_outbound_room_response_200 = cls(
            day=day,
            at=at,
            pools=pools,
        )

        get_lead_store_share_outbound_room_response_200.additional_properties = d
        return get_lead_store_share_outbound_room_response_200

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
