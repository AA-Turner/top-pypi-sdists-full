from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_events_body_events_item_event import PostLeadStoreShareEventsBodyEventsItemEvent

T = TypeVar("T", bound="PostLeadStoreShareEventsBodyEventsItem")


@_attrs_define
class PostLeadStoreShareEventsBodyEventsItem:
    """
    Attributes:
        address_sha256 (str):
        event (PostLeadStoreShareEventsBodyEventsItemEvent):
        at (datetime.datetime):
    """

    address_sha256: str
    event: PostLeadStoreShareEventsBodyEventsItemEvent
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        address_sha256 = self.address_sha256

        event = self.event.value

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "address_sha256": address_sha256,
                "event": event,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        address_sha256 = d.pop("address_sha256")

        event = PostLeadStoreShareEventsBodyEventsItemEvent(d.pop("event"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        post_lead_store_share_events_body_events_item = cls(
            address_sha256=address_sha256,
            event=event,
            at=at,
        )

        post_lead_store_share_events_body_events_item.additional_properties = d
        return post_lead_store_share_events_body_events_item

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
