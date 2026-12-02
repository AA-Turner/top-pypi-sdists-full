from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_ads_chat_channels_response_200_alerts_item import ListAdsChatChannelsResponse200AlertsItem
from ..models.list_ads_chat_channels_response_200_kinds_item import ListAdsChatChannelsResponse200KindsItem

if TYPE_CHECKING:
    from ..models.ads_chat_channel import AdsChatChannel


T = TypeVar("T", bound="ListAdsChatChannelsResponse200")


@_attrs_define
class ListAdsChatChannelsResponse200:
    """
    Attributes:
        data (list[AdsChatChannel]):
        alerts (list[ListAdsChatChannelsResponse200AlertsItem]):
        kinds (list[ListAdsChatChannelsResponse200KindsItem]):
        max_items (int): Most items in one chat message (§2.50).
    """

    data: list[AdsChatChannel]
    alerts: list[ListAdsChatChannelsResponse200AlertsItem]
    kinds: list[ListAdsChatChannelsResponse200KindsItem]
    max_items: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        alerts = []
        for alerts_item_data in self.alerts:
            alerts_item = alerts_item_data.value
            alerts.append(alerts_item)

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        max_items = self.max_items

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "alerts": alerts,
                "kinds": kinds,
                "max_items": max_items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_chat_channel import AdsChatChannel  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsChatChannel.from_dict(data_item_data)

            data.append(data_item)

        alerts = []
        _alerts = d.pop("alerts")
        for alerts_item_data in _alerts:
            alerts_item = ListAdsChatChannelsResponse200AlertsItem(alerts_item_data)

            alerts.append(alerts_item)

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = ListAdsChatChannelsResponse200KindsItem(kinds_item_data)

            kinds.append(kinds_item)

        max_items = d.pop("max_items")

        list_ads_chat_channels_response_200 = cls(
            data=data,
            alerts=alerts,
            kinds=kinds,
            max_items=max_items,
        )

        list_ads_chat_channels_response_200.additional_properties = d
        return list_ads_chat_channels_response_200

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
