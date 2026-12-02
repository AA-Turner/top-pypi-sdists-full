from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_order_message_channel import StoreOrderMessageChannel
from ..models.store_order_message_outcome import StoreOrderMessageOutcome
from ..models.store_order_message_source import StoreOrderMessageSource

T = TypeVar("T", bound="StoreOrderMessage")


@_attrs_define
class StoreOrderMessage:
    """
    Attributes:
        id (UUID):
        kind (str):
        source (StoreOrderMessageSource): `store` = the order's own status change; `staff` = sent by hand.
        outcome (StoreOrderMessageOutcome):
        reason (str): Why it was not sent (a refusal code) or how it failed (a failure class); empty when sent.
        channel (StoreOrderMessageChannel):
        locale (str): The language it went out in; empty until sent.
        to (str): The shopper's number, last three digits only.
        occurred_at (datetime.datetime):
        processed_at (datetime.datetime | None):
        delivery (None | str): The carrier's receipt for a sent text: `awaiting`, `delivered`, `failed` or
            `unconfirmed`; null when nothing was sent.
        parts (int | None): SMS parts billed; null when nothing was sent.
    """

    id: UUID
    kind: str
    source: StoreOrderMessageSource
    outcome: StoreOrderMessageOutcome
    reason: str
    channel: StoreOrderMessageChannel
    locale: str
    to: str
    occurred_at: datetime.datetime
    processed_at: datetime.datetime | None
    delivery: None | str
    parts: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        source = self.source.value

        outcome = self.outcome.value

        reason = self.reason

        channel = self.channel.value

        locale = self.locale

        to = self.to

        occurred_at = self.occurred_at.isoformat()

        processed_at: None | str
        if isinstance(self.processed_at, datetime.datetime):
            processed_at = self.processed_at.isoformat()
        else:
            processed_at = self.processed_at

        delivery: None | str
        delivery = self.delivery

        parts: int | None
        parts = self.parts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "source": source,
                "outcome": outcome,
                "reason": reason,
                "channel": channel,
                "locale": locale,
                "to": to,
                "occurred_at": occurred_at,
                "processed_at": processed_at,
                "delivery": delivery,
                "parts": parts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        source = StoreOrderMessageSource(d.pop("source"))

        outcome = StoreOrderMessageOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        channel = StoreOrderMessageChannel(d.pop("channel"))

        locale = d.pop("locale")

        to = d.pop("to")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        def _parse_processed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                processed_at_type_0 = datetime.datetime.fromisoformat(data)

                return processed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        processed_at = _parse_processed_at(d.pop("processed_at"))

        def _parse_delivery(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        delivery = _parse_delivery(d.pop("delivery"))

        def _parse_parts(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        parts = _parse_parts(d.pop("parts"))

        store_order_message = cls(
            id=id,
            kind=kind,
            source=source,
            outcome=outcome,
            reason=reason,
            channel=channel,
            locale=locale,
            to=to,
            occurred_at=occurred_at,
            processed_at=processed_at,
            delivery=delivery,
            parts=parts,
        )

        store_order_message.additional_properties = d
        return store_order_message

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
