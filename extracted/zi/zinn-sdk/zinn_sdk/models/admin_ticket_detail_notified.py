from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_detail_notified_kind import AdminTicketDetailNotifiedKind

T = TypeVar("T", bound="AdminTicketDetailNotified")


@_attrs_define
class AdminTicketDetailNotified:
    """Only on `createAdminTicket` (ALERTS6 X): who the message reached. `members` = the org's members; `invitee` = an org
    with no members yet, so its newest pending invitation's address (the reply is in the e-mail and a reply threads
    back); `nobody` = no member and no pending invitation, so nobody was notified.

        Attributes:
            kind (AdminTicketDetailNotifiedKind):
            address (str):
    """

    kind: AdminTicketDetailNotifiedKind
    address: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        address = self.address

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "address": address,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdminTicketDetailNotifiedKind(d.pop("kind"))

        address = d.pop("address")

        admin_ticket_detail_notified = cls(
            kind=kind,
            address=address,
        )

        admin_ticket_detail_notified.additional_properties = d
        return admin_ticket_detail_notified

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
