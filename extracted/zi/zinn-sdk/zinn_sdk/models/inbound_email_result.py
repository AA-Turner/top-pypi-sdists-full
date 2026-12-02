from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="InboundEmailResult")


@_attrs_define
class InboundEmailResult:
    """
    Attributes:
        ticket_id (UUID):
        duplicate (bool): This exact message had already been filed — a success, not an error.
        sender_verified (bool): Whether the sender is a known address on the ticket's org. `false` still files the
            message, flagged for staff.
        reopened (bool): Whether filing it moved a `solved` ticket back to `open`.
    """

    ticket_id: UUID
    duplicate: bool
    sender_verified: bool
    reopened: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket_id = str(self.ticket_id)

        duplicate = self.duplicate

        sender_verified = self.sender_verified

        reopened = self.reopened

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket_id": ticket_id,
                "duplicate": duplicate,
                "sender_verified": sender_verified,
                "reopened": reopened,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticket_id = UUID(d.pop("ticket_id"))

        duplicate = d.pop("duplicate")

        sender_verified = d.pop("sender_verified")

        reopened = d.pop("reopened")

        inbound_email_result = cls(
            ticket_id=ticket_id,
            duplicate=duplicate,
            sender_verified=sender_verified,
            reopened=reopened,
        )

        inbound_email_result.additional_properties = d
        return inbound_email_result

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
