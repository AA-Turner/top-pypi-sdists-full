from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewNotifications")


@_attrs_define
class ResellerOverviewNotifications:
    """
    Attributes:
        own_dunning_ladder (bool): You publish your own payment-chasing ladder. `false` means your clients are chased on
            the platform ladder — a fact, not a gap.
        channel_count (int): Destinations you have set up for your own alerts.
        verified_channel_count (int): How many of them actually deliver. A destination that never verified does not, so
            this is the number that matters.
        gap (bool): True only when you have set up destinations and NONE of them work. Zero channels is not a gap —
            e-mail to the account owner always delivers.
        dunning_route (str):
        channels_route (str):
    """

    own_dunning_ladder: bool
    channel_count: int
    verified_channel_count: int
    gap: bool
    dunning_route: str
    channels_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        own_dunning_ladder = self.own_dunning_ladder

        channel_count = self.channel_count

        verified_channel_count = self.verified_channel_count

        gap = self.gap

        dunning_route = self.dunning_route

        channels_route = self.channels_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "own_dunning_ladder": own_dunning_ladder,
                "channel_count": channel_count,
                "verified_channel_count": verified_channel_count,
                "gap": gap,
                "dunning_route": dunning_route,
                "channels_route": channels_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        own_dunning_ladder = d.pop("own_dunning_ladder")

        channel_count = d.pop("channel_count")

        verified_channel_count = d.pop("verified_channel_count")

        gap = d.pop("gap")

        dunning_route = d.pop("dunning_route")

        channels_route = d.pop("channels_route")

        reseller_overview_notifications = cls(
            own_dunning_ladder=own_dunning_ladder,
            channel_count=channel_count,
            verified_channel_count=verified_channel_count,
            gap=gap,
            dunning_route=dunning_route,
            channels_route=channels_route,
        )

        reseller_overview_notifications.additional_properties = d
        return reseller_overview_notifications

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
