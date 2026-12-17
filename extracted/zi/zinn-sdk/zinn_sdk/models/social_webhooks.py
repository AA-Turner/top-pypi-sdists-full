from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_webhook_event_name import SocialWebhookEventName

if TYPE_CHECKING:
    from ..models.social_inbound_hook import SocialInboundHook
    from ..models.social_webhook_endpoint import SocialWebhookEndpoint


T = TypeVar("T", bound="SocialWebhooks")


@_attrs_define
class SocialWebhooks:
    """
    Attributes:
        allowed (bool): Whether the plan includes webhooks (Pro and Agency).
        events (list[SocialWebhookEventName]):
        endpoints (list[SocialWebhookEndpoint]):
        hooks (list[SocialInboundHook]):
    """

    allowed: bool
    events: list[SocialWebhookEventName]
    endpoints: list[SocialWebhookEndpoint]
    hooks: list[SocialInboundHook]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.value
            events.append(events_item)

        endpoints = []
        for endpoints_item_data in self.endpoints:
            endpoints_item = endpoints_item_data.to_dict()
            endpoints.append(endpoints_item)

        hooks = []
        for hooks_item_data in self.hooks:
            hooks_item = hooks_item_data.to_dict()
            hooks.append(hooks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed": allowed,
                "events": events,
                "endpoints": endpoints,
                "hooks": hooks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_inbound_hook import SocialInboundHook  # noqa: PLC0415
        from ..models.social_webhook_endpoint import SocialWebhookEndpoint  # noqa: PLC0415

        d = dict(src_dict)
        allowed = d.pop("allowed")

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = SocialWebhookEventName(events_item_data)

            events.append(events_item)

        endpoints = []
        _endpoints = d.pop("endpoints")
        for endpoints_item_data in _endpoints:
            endpoints_item = SocialWebhookEndpoint.from_dict(endpoints_item_data)

            endpoints.append(endpoints_item)

        hooks = []
        _hooks = d.pop("hooks")
        for hooks_item_data in _hooks:
            hooks_item = SocialInboundHook.from_dict(hooks_item_data)

            hooks.append(hooks_item)

        social_webhooks = cls(
            allowed=allowed,
            events=events,
            endpoints=endpoints,
            hooks=hooks,
        )

        social_webhooks.additional_properties = d
        return social_webhooks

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
