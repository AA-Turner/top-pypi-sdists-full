from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailServiceMailboxPlanMoveType1")


@_attrs_define
class MailServiceMailboxPlanMoveType1:
    """
    Attributes:
        plan_code (str):
        plan_name (str):
        mailboxes (int): What that plan would really give, held to the platform ceiling; `-1` is unlimited.
    """

    plan_code: str
    plan_name: str
    mailboxes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        mailboxes = self.mailboxes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "mailboxes": mailboxes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        mailboxes = d.pop("mailboxes")

        mail_service_mailbox_plan_move_type_1 = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            mailboxes=mailboxes,
        )

        mail_service_mailbox_plan_move_type_1.additional_properties = d
        return mail_service_mailbox_plan_move_type_1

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
