from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_customer_notified_request_channel import PartnerCustomerNotifiedRequestChannel

T = TypeVar("T", bound="PartnerCustomerNotifiedRequest")


@_attrs_define
class PartnerCustomerNotifiedRequest:
    """
    Attributes:
        channel (PartnerCustomerNotifiedRequestChannel): How you told your customer.
        sent_at (datetime.datetime): When you told them. Must not be in the future (a few minutes of clock skew is
            accepted).
    """

    channel: PartnerCustomerNotifiedRequestChannel
    sent_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel.value

        sent_at = self.sent_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
                "sent_at": sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        channel = PartnerCustomerNotifiedRequestChannel(d.pop("channel"))

        sent_at = datetime.datetime.fromisoformat(d.pop("sent_at"))

        partner_customer_notified_request = cls(
            channel=channel,
            sent_at=sent_at,
        )

        partner_customer_notified_request.additional_properties = d
        return partner_customer_notified_request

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
