from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_email_marketing_sender_webhook_response_200_scheme import (
    SetEmailMarketingSenderWebhookResponse200Scheme,
)

T = TypeVar("T", bound="SetEmailMarketingSenderWebhookResponse200")


@_attrs_define
class SetEmailMarketingSenderWebhookResponse200:
    """
    Attributes:
        webhook_url (str): For `url_token` and `sns` this carries the minted token (`?t=`); it is shown on this response
            only.
        scheme (SetEmailMarketingSenderWebhookResponse200Scheme):
    """

    webhook_url: str
    scheme: SetEmailMarketingSenderWebhookResponse200Scheme
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        webhook_url = self.webhook_url

        scheme = self.scheme.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "webhook_url": webhook_url,
                "scheme": scheme,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        webhook_url = d.pop("webhook_url")

        scheme = SetEmailMarketingSenderWebhookResponse200Scheme(d.pop("scheme"))

        set_email_marketing_sender_webhook_response_200 = cls(
            webhook_url=webhook_url,
            scheme=scheme,
        )

        set_email_marketing_sender_webhook_response_200.additional_properties = d
        return set_email_marketing_sender_webhook_response_200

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
