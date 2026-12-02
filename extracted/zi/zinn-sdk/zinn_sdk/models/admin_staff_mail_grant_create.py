from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminStaffMailGrantCreate")


@_attrs_define
class AdminStaffMailGrantCreate:
    """
    Attributes:
        reason (str):
        mailboxes_per_domain (int | Unset):  Default: 10.
        box_gb (int | Unset):  Default: 10.
    """

    reason: str
    mailboxes_per_domain: int | Unset = 10
    box_gb: int | Unset = 10

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        mailboxes_per_domain = self.mailboxes_per_domain

        box_gb = self.box_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reason": reason,
            }
        )
        if mailboxes_per_domain is not UNSET:
            field_dict["mailboxes_per_domain"] = mailboxes_per_domain
        if box_gb is not UNSET:
            field_dict["box_gb"] = box_gb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        mailboxes_per_domain = d.pop("mailboxes_per_domain", UNSET)

        box_gb = d.pop("box_gb", UNSET)

        admin_staff_mail_grant_create = cls(
            reason=reason,
            mailboxes_per_domain=mailboxes_per_domain,
            box_gb=box_gb,
        )

        return admin_staff_mail_grant_create
