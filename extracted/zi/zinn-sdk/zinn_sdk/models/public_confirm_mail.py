from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicConfirmMail")


@_attrs_define
class PublicConfirmMail:
    """
    Attributes:
        email (str): The address the Continue mail goes to.
        sent (bool): True when this call queued a Continue mail.
        next_ (str): Car D: after a right `code`, the one-use link that confirms the address and signs the person in;
            open it in the same tab. Empty for every other action.
    """

    email: str
    sent: bool
    next_: str

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        sent = self.sent

        next_ = self.next_

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "sent": sent,
                "next": next_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        sent = d.pop("sent")

        next_ = d.pop("next")

        public_confirm_mail = cls(
            email=email,
            sent=sent,
            next_=next_,
        )

        return public_confirm_mail
