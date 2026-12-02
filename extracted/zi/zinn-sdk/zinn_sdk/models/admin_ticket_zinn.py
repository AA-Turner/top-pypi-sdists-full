from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_zinn_kind import AdminTicketZinnKind

T = TypeVar("T", bound="AdminTicketZinn")


@_attrs_define
class AdminTicketZinn:
    """What Zinn® (the AI support agent) is doing on this ticket, for the staff page (docs/1001 §1.1). `kind` is `zinn`
    (Zinn® is handling it or has answered: no holding reply is needed), `handed` (Zinn® handed it to staff; `reason`
    says why) or empty (nothing to say). `can_request` says whether "Let Zinn® handle this ticket" can start Zinn® now.

        Attributes:
            kind (AdminTicketZinnKind):
            reason (str):
            can_request (bool):
            running (bool):
    """

    kind: AdminTicketZinnKind
    reason: str
    can_request: bool
    running: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        reason = self.reason

        can_request = self.can_request

        running = self.running

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "reason": reason,
                "can_request": can_request,
                "running": running,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdminTicketZinnKind(d.pop("kind"))

        reason = d.pop("reason")

        can_request = d.pop("can_request")

        running = d.pop("running")

        admin_ticket_zinn = cls(
            kind=kind,
            reason=reason,
            can_request=can_request,
            running=running,
        )

        admin_ticket_zinn.additional_properties = d
        return admin_ticket_zinn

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
