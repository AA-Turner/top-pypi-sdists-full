from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_merge_reason import TicketMergeReason

T = TypeVar("T", bound="TicketMerge")


@_attrs_define
class TicketMerge:
    """Present only on a `createTicket` (or assistant hand-off) answered with an EXISTING ticket by the spam guard (s1014
    TICKETSPAM).

        Attributes:
            reason (TicketMergeReason): `duplicate` — the same request is already on this ticket (nothing written);
                `open_limit` — the org already had the open-ticket limit open, so the request was appended to its newest open
                ticket.
            open_tickets (int):
    """

    reason: TicketMergeReason
    open_tickets: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason.value

        open_tickets = self.open_tickets

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "open_tickets": open_tickets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = TicketMergeReason(d.pop("reason"))

        open_tickets = d.pop("open_tickets")

        ticket_merge = cls(
            reason=reason,
            open_tickets=open_tickets,
        )

        ticket_merge.additional_properties = d
        return ticket_merge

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
