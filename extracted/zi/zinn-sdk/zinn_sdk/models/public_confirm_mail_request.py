from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.public_confirm_mail_request_action import PublicConfirmMailRequestAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicConfirmMailRequest")


@_attrs_define
class PublicConfirmMailRequest:
    """
    Attributes:
        status_token (str): The `status_token` from `POST /v1/public/checkout`.
        action (PublicConfirmMailRequestAction):
        email (str | Unset): The corrected address. Required when `action` is `change`.
    """

    status_token: str
    action: PublicConfirmMailRequestAction
    email: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        status_token = self.status_token

        action = self.action.value

        email = self.email

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status_token": status_token,
                "action": action,
            }
        )
        if email is not UNSET:
            field_dict["email"] = email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status_token = d.pop("status_token")

        action = PublicConfirmMailRequestAction(d.pop("action"))

        email = d.pop("email", UNSET)

        public_confirm_mail_request = cls(
            status_token=status_token,
            action=action,
            email=email,
        )

        return public_confirm_mail_request
