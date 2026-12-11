from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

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
        launch_countries (list[str]): Countries the `zh_launch` copy covers (own language or English). Not a gate since
            2026-12-11; any other country is queued (a non-English one with no copy waits at the feed as
            `held_no_language_copy`), and only an embargoed country (RU BY IR KP SY CU) is refused `country_not_allowed`.
        pools (list[GetLeadStoreShareOutboundRoomResponse200PoolsItem]):
    """

    day: datetime.date
    at: datetime.datetime
    launch_countries: list[str]
    pools: list[GetLeadStoreShareOutboundRoomResponse200PoolsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        at = self.at.isoformat()

        launch_countries = self.launch_countries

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
                "launch_countries": launch_countries,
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

        launch_countries = cast(list[str], d.pop("launch_countries"))

        pools = []
        _pools = d.pop("pools")
        for pools_item_data in _pools:
            pools_item = GetLeadStoreShareOutboundRoomResponse200PoolsItem.from_dict(pools_item_data)

            pools.append(pools_item)

        get_lead_store_share_outbound_room_response_200 = cls(
            day=day,
            at=at,
            launch_countries=launch_countries,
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
