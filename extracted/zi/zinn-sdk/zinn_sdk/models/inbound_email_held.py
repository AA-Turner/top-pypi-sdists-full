from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.inbound_email_held_reason import InboundEmailHeldReason

T = TypeVar("T", bound="InboundEmailHeld")


@_attrs_define
class InboundEmailHeld:
    """An inbound message held instead of filed: by the support spam guard, or `own_alert_reply` (our own team replying to
    an alert e-mail the platform org was sent; no ticket and no acknowledgement. A customer's reply to their own alert
    still files).

        Attributes:
            held (bool):
            reason (InboundEmailHeldReason):
            ticket_id (None | UUID): For `duplicate`, the ticket the original message is already on.
            duplicate (bool):
    """

    held: bool
    reason: InboundEmailHeldReason
    ticket_id: None | UUID
    duplicate: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        reason = self.reason.value

        ticket_id: None | str
        if isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        duplicate = self.duplicate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held": held,
                "reason": reason,
                "ticket_id": ticket_id,
                "duplicate": duplicate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held = d.pop("held")

        reason = InboundEmailHeldReason(d.pop("reason"))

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

        duplicate = d.pop("duplicate")

        inbound_email_held = cls(
            held=held,
            reason=reason,
            ticket_id=ticket_id,
            duplicate=duplicate,
        )

        inbound_email_held.additional_properties = d
        return inbound_email_held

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
