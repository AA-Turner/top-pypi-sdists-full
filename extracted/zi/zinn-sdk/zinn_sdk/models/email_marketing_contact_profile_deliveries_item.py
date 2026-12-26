from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_contact_profile_deliveries_item_channel import (
    EmailMarketingContactProfileDeliveriesItemChannel,
)

T = TypeVar("T", bound="EmailMarketingContactProfileDeliveriesItem")


@_attrs_define
class EmailMarketingContactProfileDeliveriesItem:
    """
    Attributes:
        channel (EmailMarketingContactProfileDeliveriesItemChannel):
        campaign_id (UUID):
        campaign_name (str):
        status (str):
        sent_at (datetime.datetime | None):
    """

    channel: EmailMarketingContactProfileDeliveriesItemChannel
    campaign_id: UUID
    campaign_name: str
    status: str
    sent_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel.value

        campaign_id = str(self.campaign_id)

        campaign_name = self.campaign_name

        status = self.status

        sent_at: None | str
        if isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
                "campaign_id": campaign_id,
                "campaign_name": campaign_name,
                "status": status,
                "sent_at": sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        channel = EmailMarketingContactProfileDeliveriesItemChannel(d.pop("channel"))

        campaign_id = UUID(d.pop("campaign_id"))

        campaign_name = d.pop("campaign_name")

        status = d.pop("status")

        def _parse_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sent_at = _parse_sent_at(d.pop("sent_at"))

        email_marketing_contact_profile_deliveries_item = cls(
            channel=channel,
            campaign_id=campaign_id,
            campaign_name=campaign_name,
            status=status,
            sent_at=sent_at,
        )

        email_marketing_contact_profile_deliveries_item.additional_properties = d
        return email_marketing_contact_profile_deliveries_item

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
