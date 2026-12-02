from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_webhook_event_name import AdsWebhookEventName

if TYPE_CHECKING:
    from ..models.ads_webhook_endpoint import AdsWebhookEndpoint


T = TypeVar("T", bound="AdsWebhooks")


@_attrs_define
class AdsWebhooks:
    """
    Attributes:
        events (list[AdsWebhookEventName]):
        endpoints (list[AdsWebhookEndpoint]):
    """

    events: list[AdsWebhookEventName]
    endpoints: list[AdsWebhookEndpoint]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        events = []
        for events_item_data in self.events:
            events_item = events_item_data.value
            events.append(events_item)

        endpoints = []
        for endpoints_item_data in self.endpoints:
            endpoints_item = endpoints_item_data.to_dict()
            endpoints.append(endpoints_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "events": events,
                "endpoints": endpoints,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_webhook_endpoint import AdsWebhookEndpoint  # noqa: PLC0415

        d = dict(src_dict)
        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = AdsWebhookEventName(events_item_data)

            events.append(events_item)

        endpoints = []
        _endpoints = d.pop("endpoints")
        for endpoints_item_data in _endpoints:
            endpoints_item = AdsWebhookEndpoint.from_dict(endpoints_item_data)

            endpoints.append(endpoints_item)

        ads_webhooks = cls(
            events=events,
            endpoints=endpoints,
        )

        ads_webhooks.additional_properties = d
        return ads_webhooks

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
