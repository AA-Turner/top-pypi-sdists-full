from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_live_chat_ticket_status import AdminLiveChatTicketStatus

T = TypeVar("T", bound="AdminLiveChatTicket")


@_attrs_define
class AdminLiveChatTicket:
    """
    Attributes:
        id (UUID):
        reference (str): `ZT-XXXXXX`, the plugin-support reference.
        status (AdminLiveChatTicketStatus):
        subject (str):
        last_message_at (datetime.datetime | None):
        admin_path (str): `#/tickets/<id>` in the admin console.
    """

    id: UUID
    reference: str
    status: AdminLiveChatTicketStatus
    subject: str
    last_message_at: datetime.datetime | None
    admin_path: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        reference = self.reference

        status = self.status.value

        subject = self.subject

        last_message_at: None | str
        if isinstance(self.last_message_at, datetime.datetime):
            last_message_at = self.last_message_at.isoformat()
        else:
            last_message_at = self.last_message_at

        admin_path = self.admin_path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "status": status,
                "subject": subject,
                "last_message_at": last_message_at,
                "admin_path": admin_path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        status = AdminLiveChatTicketStatus(d.pop("status"))

        subject = d.pop("subject")

        def _parse_last_message_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_message_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_message_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_message_at = _parse_last_message_at(d.pop("last_message_at"))

        admin_path = d.pop("admin_path")

        admin_live_chat_ticket = cls(
            id=id,
            reference=reference,
            status=status,
            subject=subject,
            last_message_at=last_message_at,
            admin_path=admin_path,
        )

        admin_live_chat_ticket.additional_properties = d
        return admin_live_chat_ticket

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
