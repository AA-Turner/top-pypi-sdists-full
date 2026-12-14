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
    """

    email: str
    sent: bool

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        sent = self.sent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "sent": sent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        sent = d.pop("sent")

        public_confirm_mail = cls(
            email=email,
            sent=sent,
        )

        return public_confirm_mail
