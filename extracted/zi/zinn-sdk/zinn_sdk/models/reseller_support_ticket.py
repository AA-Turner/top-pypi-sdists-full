from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_priority import TicketPriority
from ..models.ticket_status import TicketStatus

T = TypeVar("T", bound="ResellerSupportTicket")


@_attrs_define
class ResellerSupportTicket:
    """One client ticket on your support desk (docs/99 §4e).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subject (str):
        status (TicketStatus): Where a ticket sits in its lifecycle. `open` = waiting on us; `pending` = waiting on the
            customer; `solved` = we believe it is resolved and a customer reply reopens it; `closed` = terminal until staff
            reopen it.
        priority (TicketPriority): How urgent the ticket is. The customer may propose one; staff decide.
        client_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_name (str): Your client's organization name.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        escalated_ticket_id (None | str): The ticket in your own organization this was escalated to us as, if any.
    """

    id: UUID
    subject: str
    status: TicketStatus
    priority: TicketPriority
    client_org_id: UUID
    client_name: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    escalated_ticket_id: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        subject = self.subject

        status = self.status.value

        priority = self.priority.value

        client_org_id = str(self.client_org_id)

        client_name = self.client_name

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        escalated_ticket_id: None | str
        escalated_ticket_id = self.escalated_ticket_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "subject": subject,
                "status": status,
                "priority": priority,
                "client_org_id": client_org_id,
                "client_name": client_name,
                "created_at": created_at,
                "updated_at": updated_at,
                "escalated_ticket_id": escalated_ticket_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        subject = d.pop("subject")

        status = TicketStatus(d.pop("status"))

        priority = TicketPriority(d.pop("priority"))

        client_org_id = UUID(d.pop("client_org_id"))

        client_name = d.pop("client_name")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_escalated_ticket_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        escalated_ticket_id = _parse_escalated_ticket_id(d.pop("escalated_ticket_id"))

        reseller_support_ticket = cls(
            id=id,
            subject=subject,
            status=status,
            priority=priority,
            client_org_id=client_org_id,
            client_name=client_name,
            created_at=created_at,
            updated_at=updated_at,
            escalated_ticket_id=escalated_ticket_id,
        )

        reseller_support_ticket.additional_properties = d
        return reseller_support_ticket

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
