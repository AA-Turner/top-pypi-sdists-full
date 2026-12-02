from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.inbound_mail_message_outcome import InboundMailMessageOutcome
from ..models.inbound_mail_message_source import InboundMailMessageSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="InboundMailMessage")


@_attrs_define
class InboundMailMessage:
    """
    Attributes:
        id (UUID):
        provider_message_id (str):
        from_email (str):
        outcome (InboundMailMessageOutcome):
        source (InboundMailMessageSource): Which path told us about it. `reconcile` means the webhook did not deliver
            it.
        subject (str | Unset):
        reason (str | Unset):
        ticket_id (None | Unset | UUID):
        body_preview (str | Unset):
        received_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    provider_message_id: str
    from_email: str
    outcome: InboundMailMessageOutcome
    source: InboundMailMessageSource
    subject: str | Unset = UNSET
    reason: str | Unset = UNSET
    ticket_id: None | Unset | UUID = UNSET
    body_preview: str | Unset = UNSET
    received_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider_message_id = self.provider_message_id

        from_email = self.from_email

        outcome = self.outcome.value

        source = self.source.value

        subject = self.subject

        reason = self.reason

        ticket_id: None | str | Unset
        if isinstance(self.ticket_id, Unset):
            ticket_id = UNSET
        elif isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        body_preview = self.body_preview

        received_at: None | str | Unset
        if isinstance(self.received_at, Unset):
            received_at = UNSET
        elif isinstance(self.received_at, datetime.datetime):
            received_at = self.received_at.isoformat()
        else:
            received_at = self.received_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider_message_id": provider_message_id,
                "from_email": from_email,
                "outcome": outcome,
                "source": source,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject
        if reason is not UNSET:
            field_dict["reason"] = reason
        if ticket_id is not UNSET:
            field_dict["ticket_id"] = ticket_id
        if body_preview is not UNSET:
            field_dict["body_preview"] = body_preview
        if received_at is not UNSET:
            field_dict["received_at"] = received_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider_message_id = d.pop("provider_message_id")

        from_email = d.pop("from_email")

        outcome = InboundMailMessageOutcome(d.pop("outcome"))

        source = InboundMailMessageSource(d.pop("source"))

        subject = d.pop("subject", UNSET)

        reason = d.pop("reason", UNSET)

        def _parse_ticket_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_id_type_0 = UUID(data)

                return ticket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id", UNSET))

        body_preview = d.pop("body_preview", UNSET)

        def _parse_received_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                received_at_type_0 = datetime.datetime.fromisoformat(data)

                return received_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        received_at = _parse_received_at(d.pop("received_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        inbound_mail_message = cls(
            id=id,
            provider_message_id=provider_message_id,
            from_email=from_email,
            outcome=outcome,
            source=source,
            subject=subject,
            reason=reason,
            ticket_id=ticket_id,
            body_preview=body_preview,
            received_at=received_at,
            created_at=created_at,
        )

        inbound_mail_message.additional_properties = d
        return inbound_mail_message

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
