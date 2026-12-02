from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminTicketAiHoldUpdate")


@_attrs_define
class AdminTicketAiHoldUpdate:
    """
    Attributes:
        held (bool): True stops the AI on this ticket; false releases it.
    """

    held: bool

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "held": held,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held = d.pop("held")

        admin_ticket_ai_hold_update = cls(
            held=held,
        )

        return admin_ticket_ai_hold_update
