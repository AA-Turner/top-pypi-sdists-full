from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.email_marketing_message_channel import EmailMarketingMessageChannel
from ..models.email_marketing_message_delivery import EmailMarketingMessageDelivery
from ..models.email_marketing_message_status import EmailMarketingMessageStatus

T = TypeVar("T", bound="EmailMarketingMessage")


@_attrs_define
class EmailMarketingMessage:
    """
    Attributes:
        id (UUID):
        channel (EmailMarketingMessageChannel):
        contact_id (None | UUID):
        country (str):
        parts (int):
        price_usd_micros (int):
        status (EmailMarketingMessageStatus):
        delivery (EmailMarketingMessageDelivery): The carrier's delivery receipt for a sent message. Empty while no
            receipt has arrived; `failed` = the carrier or handset refused it; `unconfirmed` = the carrier gave no final
            answer. A failed delivery is not refunded: the carrier charged for the attempt.
        delivery_error (str): The carrier's error code on a failed delivery (for example `40008`), else empty.
        delivery_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    channel: EmailMarketingMessageChannel
    contact_id: None | UUID
    country: str
    parts: int
    price_usd_micros: int
    status: EmailMarketingMessageStatus
    delivery: EmailMarketingMessageDelivery
    delivery_error: str
    delivery_at: datetime.datetime | None
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel.value

        contact_id: None | str
        if isinstance(self.contact_id, UUID):
            contact_id = str(self.contact_id)
        else:
            contact_id = self.contact_id

        country = self.country

        parts = self.parts

        price_usd_micros = self.price_usd_micros

        status = self.status.value

        delivery = self.delivery.value

        delivery_error = self.delivery_error

        delivery_at: None | str
        if isinstance(self.delivery_at, datetime.datetime):
            delivery_at = self.delivery_at.isoformat()
        else:
            delivery_at = self.delivery_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "contact_id": contact_id,
                "country": country,
                "parts": parts,
                "price_usd_micros": price_usd_micros,
                "status": status,
                "delivery": delivery,
                "delivery_error": delivery_error,
                "delivery_at": delivery_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = EmailMarketingMessageChannel(d.pop("channel"))

        def _parse_contact_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                contact_id_type_0 = UUID(data)

                return contact_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        contact_id = _parse_contact_id(d.pop("contact_id"))

        country = d.pop("country")

        parts = d.pop("parts")

        price_usd_micros = d.pop("price_usd_micros")

        status = EmailMarketingMessageStatus(d.pop("status"))

        delivery = EmailMarketingMessageDelivery(d.pop("delivery"))

        delivery_error = d.pop("delivery_error")

        def _parse_delivery_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivery_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivery_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delivery_at = _parse_delivery_at(d.pop("delivery_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        email_marketing_message = cls(
            id=id,
            channel=channel,
            contact_id=contact_id,
            country=country,
            parts=parts,
            price_usd_micros=price_usd_micros,
            status=status,
            delivery=delivery,
            delivery_error=delivery_error,
            delivery_at=delivery_at,
            created_at=created_at,
        )

        return email_marketing_message
