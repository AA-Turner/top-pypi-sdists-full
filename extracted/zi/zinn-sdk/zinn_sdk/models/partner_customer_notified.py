from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_customer_notified_channel_type_1 import PartnerCustomerNotifiedChannelType1
from ..models.partner_customer_notified_channel_type_2_type_1 import PartnerCustomerNotifiedChannelType2Type1
from ..models.partner_customer_notified_channel_type_3_type_1 import PartnerCustomerNotifiedChannelType3Type1

T = TypeVar("T", bound="PartnerCustomerNotified")


@_attrs_define
class PartnerCustomerNotified:
    """
    Attributes:
        order_id (UUID):
        line_id (UUID):
        held (bool): Whether the line is on hold now. `false` means nothing was recorded.
        recorded (bool): `true` when THIS call recorded the report; `false` when one was already recorded (the first is
            kept) or the line is not on hold.
        customer_notified_at (datetime.datetime | None): The recorded time you told the customer, or null when nothing
            is recorded.
        channel (None | PartnerCustomerNotifiedChannelType1 | PartnerCustomerNotifiedChannelType2Type1 |
            PartnerCustomerNotifiedChannelType3Type1): The recorded channel, or null when nothing is recorded.
    """

    order_id: UUID
    line_id: UUID
    held: bool
    recorded: bool
    customer_notified_at: datetime.datetime | None
    channel: (
        None
        | PartnerCustomerNotifiedChannelType1
        | PartnerCustomerNotifiedChannelType2Type1
        | PartnerCustomerNotifiedChannelType3Type1
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        line_id = str(self.line_id)

        held = self.held

        recorded = self.recorded

        customer_notified_at: None | str
        if isinstance(self.customer_notified_at, datetime.datetime):
            customer_notified_at = self.customer_notified_at.isoformat()
        else:
            customer_notified_at = self.customer_notified_at

        channel: None | str
        if isinstance(self.channel, PartnerCustomerNotifiedChannelType1):
            channel = self.channel.value
        elif isinstance(self.channel, PartnerCustomerNotifiedChannelType2Type1):
            channel = self.channel.value
        elif isinstance(self.channel, PartnerCustomerNotifiedChannelType3Type1):
            channel = self.channel.value
        else:
            channel = self.channel

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "line_id": line_id,
                "held": held,
                "recorded": recorded,
                "customer_notified_at": customer_notified_at,
                "channel": channel,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        line_id = UUID(d.pop("line_id"))

        held = d.pop("held")

        recorded = d.pop("recorded")

        def _parse_customer_notified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                customer_notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return customer_notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        customer_notified_at = _parse_customer_notified_at(d.pop("customer_notified_at"))

        def _parse_channel(
            data: object,
        ) -> (
            None
            | PartnerCustomerNotifiedChannelType1
            | PartnerCustomerNotifiedChannelType2Type1
            | PartnerCustomerNotifiedChannelType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                channel_type_1 = PartnerCustomerNotifiedChannelType1(data)

                return channel_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                channel_type_2_type_1 = PartnerCustomerNotifiedChannelType2Type1(data)

                return channel_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                channel_type_3_type_1 = PartnerCustomerNotifiedChannelType3Type1(data)

                return channel_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | PartnerCustomerNotifiedChannelType1
                | PartnerCustomerNotifiedChannelType2Type1
                | PartnerCustomerNotifiedChannelType3Type1,
                data,
            )

        channel = _parse_channel(d.pop("channel"))

        partner_customer_notified = cls(
            order_id=order_id,
            line_id=line_id,
            held=held,
            recorded=recorded,
            customer_notified_at=customer_notified_at,
            channel=channel,
        )

        partner_customer_notified.additional_properties = d
        return partner_customer_notified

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
