from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_came_from_touch_paid import AdminCameFromTouchPaid

T = TypeVar("T", bound="AdminCameFromTouch")


@_attrs_define
class AdminCameFromTouch:
    """
    Attributes:
        channel (str): A channel code of `engine.acquisition.channels` (docs/1002 §7).
        name (str): The engine, network, site or source the channel names (a brand or host), or empty.
        paid (AdminCameFromTouchPaid): For `paid_other`: a configured `placement` we buy, a known `network`, or only the
            raw `source`; empty otherwise.
        campaign (str):
        keyword (str):
    """

    channel: str
    name: str
    paid: AdminCameFromTouchPaid
    campaign: str
    keyword: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel

        name = self.name

        paid = self.paid.value

        campaign = self.campaign

        keyword = self.keyword

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
                "name": name,
                "paid": paid,
                "campaign": campaign,
                "keyword": keyword,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        channel = d.pop("channel")

        name = d.pop("name")

        paid = AdminCameFromTouchPaid(d.pop("paid"))

        campaign = d.pop("campaign")

        keyword = d.pop("keyword")

        admin_came_from_touch = cls(
            channel=channel,
            name=name,
            paid=paid,
            campaign=campaign,
            keyword=keyword,
        )

        admin_came_from_touch.additional_properties = d
        return admin_came_from_touch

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
