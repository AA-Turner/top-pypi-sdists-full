from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.receive_ads_checkout_webhook_response_200_action import ReceiveAdsCheckoutWebhookResponse200Action

T = TypeVar("T", bound="ReceiveAdsCheckoutWebhookResponse200")


@_attrs_define
class ReceiveAdsCheckoutWebhookResponse200:
    """
    Attributes:
        action (ReceiveAdsCheckoutWebhookResponse200Action):
        created (int):
        updated (int):
        refunded (int):
        ignored_other_mode (int):
        push_started (bool):
    """

    action: ReceiveAdsCheckoutWebhookResponse200Action
    created: int
    updated: int
    refunded: int
    ignored_other_mode: int
    push_started: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        created = self.created

        updated = self.updated

        refunded = self.refunded

        ignored_other_mode = self.ignored_other_mode

        push_started = self.push_started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "created": created,
                "updated": updated,
                "refunded": refunded,
                "ignored_other_mode": ignored_other_mode,
                "push_started": push_started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ReceiveAdsCheckoutWebhookResponse200Action(d.pop("action"))

        created = d.pop("created")

        updated = d.pop("updated")

        refunded = d.pop("refunded")

        ignored_other_mode = d.pop("ignored_other_mode")

        push_started = d.pop("push_started")

        receive_ads_checkout_webhook_response_200 = cls(
            action=action,
            created=created,
            updated=updated,
            refunded=refunded,
            ignored_other_mode=ignored_other_mode,
            push_started=push_started,
        )

        receive_ads_checkout_webhook_response_200.additional_properties = d
        return receive_ads_checkout_webhook_response_200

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
