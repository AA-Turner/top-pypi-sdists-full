from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_guard_event_action import SupportGuardEventAction

T = TypeVar("T", bound="SupportGuardEvent")


@_attrs_define
class SupportGuardEvent:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (SupportGuardEventAction):
        reason (str):
        channel (str):
        org_id (None | UUID):
        sender (str):
        ip (str):
        subject (str):
        excerpt (str):
        ticket_id (None | UUID):
        created_at (datetime.datetime):
    """

    id: UUID
    action: SupportGuardEventAction
    reason: str
    channel: str
    org_id: None | UUID
    sender: str
    ip: str
    subject: str
    excerpt: str
    ticket_id: None | UUID
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        action = self.action.value

        reason = self.reason

        channel = self.channel

        org_id: None | str
        if isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        sender = self.sender

        ip = self.ip

        subject = self.subject

        excerpt = self.excerpt

        ticket_id: None | str
        if isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "action": action,
                "reason": reason,
                "channel": channel,
                "org_id": org_id,
                "sender": sender,
                "ip": ip,
                "subject": subject,
                "excerpt": excerpt,
                "ticket_id": ticket_id,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        action = SupportGuardEventAction(d.pop("action"))

        reason = d.pop("reason")

        channel = d.pop("channel")

        def _parse_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        org_id = _parse_org_id(d.pop("org_id"))

        sender = d.pop("sender")

        ip = d.pop("ip")

        subject = d.pop("subject")

        excerpt = d.pop("excerpt")

        def _parse_ticket_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_id_type_0 = UUID(data)

                return ticket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        support_guard_event = cls(
            id=id,
            action=action,
            reason=reason,
            channel=channel,
            org_id=org_id,
            sender=sender,
            ip=ip,
            subject=subject,
            excerpt=excerpt,
            ticket_id=ticket_id,
            created_at=created_at,
        )

        support_guard_event.additional_properties = d
        return support_guard_event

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
