from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTicketReplyCreate")


@_attrs_define
class AdminTicketReplyCreate:
    """
    Attributes:
        body (str):
        internal (bool | Unset): A staff-only note. It changes no ticket state and is never shown to the customer or
            included in any notification. Default: False.
        confirm_holding (bool | Unset): Send a holding-style public reply even though Zinn® is handling the ticket.
            Without it such a reply is refused with a `409` coded `ZINN_HOLDING_DUPLICATE` (the customer would get two
            holding replies; docs/1001 §1.1). Default: False.
    """

    body: str
    internal: bool | Unset = False
    confirm_holding: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        body = self.body

        internal = self.internal

        confirm_holding = self.confirm_holding

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "body": body,
            }
        )
        if internal is not UNSET:
            field_dict["internal"] = internal
        if confirm_holding is not UNSET:
            field_dict["confirm_holding"] = confirm_holding

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        body = d.pop("body")

        internal = d.pop("internal", UNSET)

        confirm_holding = d.pop("confirm_holding", UNSET)

        admin_ticket_reply_create = cls(
            body=body,
            internal=internal,
            confirm_holding=confirm_holding,
        )

        admin_ticket_reply_create.additional_properties = d
        return admin_ticket_reply_create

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
