from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ticket_merge import TicketMerge


T = TypeVar("T", bound="AssistantEscalation")


@_attrs_define
class AssistantEscalation:
    """
    Attributes:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        merged (TicketMerge | Unset): Present only on a `createTicket` (or assistant hand-off) answered with an EXISTING
            ticket by the spam guard (s1014 TICKETSPAM).
    """

    ticket_id: UUID
    merged: TicketMerge | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket_id = str(self.ticket_id)

        merged: dict[str, Any] | Unset = UNSET
        if not isinstance(self.merged, Unset):
            merged = self.merged.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket_id": ticket_id,
            }
        )
        if merged is not UNSET:
            field_dict["merged"] = merged

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_merge import TicketMerge  # noqa: PLC0415

        d = dict(src_dict)
        ticket_id = UUID(d.pop("ticket_id"))

        _merged = d.pop("merged", UNSET)
        merged: TicketMerge | Unset
        if isinstance(_merged, Unset):
            merged = UNSET
        else:
            merged = TicketMerge.from_dict(_merged)

        assistant_escalation = cls(
            ticket_id=ticket_id,
            merged=merged,
        )

        assistant_escalation.additional_properties = d
        return assistant_escalation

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
