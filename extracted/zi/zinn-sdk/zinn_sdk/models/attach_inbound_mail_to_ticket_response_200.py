from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AttachInboundMailToTicketResponse200")


@_attrs_define
class AttachInboundMailToTicketResponse200:
    """
    Attributes:
        attached (bool):
        ticket_id (UUID):
    """

    attached: bool
    ticket_id: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        attached = self.attached

        ticket_id = str(self.ticket_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "attached": attached,
                "ticket_id": ticket_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        attached = d.pop("attached")

        ticket_id = UUID(d.pop("ticket_id"))

        attach_inbound_mail_to_ticket_response_200 = cls(
            attached=attached,
            ticket_id=ticket_id,
        )

        attach_inbound_mail_to_ticket_response_200.additional_properties = d
        return attach_inbound_mail_to_ticket_response_200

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
