from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_lead_store_share_outbound_room_response_200_pools_item_pool import (
    GetLeadStoreShareOutboundRoomResponse200PoolsItemPool,
)

T = TypeVar("T", bound="GetLeadStoreShareOutboundRoomResponse200PoolsItem")


@_attrs_define
class GetLeadStoreShareOutboundRoomResponse200PoolsItem:
    """
    Attributes:
        pool (GetLeadStoreShareOutboundRoomResponse200PoolsItemPool):
        paused (bool):
        boxes (int):
        limit_today (int):
        sent_today (int):
        send_room (int):
        backlog_today (int):
        room (int):
        queued (int):
    """

    pool: GetLeadStoreShareOutboundRoomResponse200PoolsItemPool
    paused: bool
    boxes: int
    limit_today: int
    sent_today: int
    send_room: int
    backlog_today: int
    room: int
    queued: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pool = self.pool.value

        paused = self.paused

        boxes = self.boxes

        limit_today = self.limit_today

        sent_today = self.sent_today

        send_room = self.send_room

        backlog_today = self.backlog_today

        room = self.room

        queued = self.queued

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pool": pool,
                "paused": paused,
                "boxes": boxes,
                "limit_today": limit_today,
                "sent_today": sent_today,
                "send_room": send_room,
                "backlog_today": backlog_today,
                "room": room,
                "queued": queued,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pool = GetLeadStoreShareOutboundRoomResponse200PoolsItemPool(d.pop("pool"))

        paused = d.pop("paused")

        boxes = d.pop("boxes")

        limit_today = d.pop("limit_today")

        sent_today = d.pop("sent_today")

        send_room = d.pop("send_room")

        backlog_today = d.pop("backlog_today")

        room = d.pop("room")

        queued = d.pop("queued")

        get_lead_store_share_outbound_room_response_200_pools_item = cls(
            pool=pool,
            paused=paused,
            boxes=boxes,
            limit_today=limit_today,
            sent_today=sent_today,
            send_room=send_room,
            backlog_today=backlog_today,
            room=room,
            queued=queued,
        )

        get_lead_store_share_outbound_room_response_200_pools_item.additional_properties = d
        return get_lead_store_share_outbound_room_response_200_pools_item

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
