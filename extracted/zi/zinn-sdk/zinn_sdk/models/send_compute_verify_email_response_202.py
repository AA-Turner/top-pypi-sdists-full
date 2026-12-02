from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SendComputeVerifyEmailResponse202")


@_attrs_define
class SendComputeVerifyEmailResponse202:
    """
    Attributes:
        sent (bool):
        email (str): The address the link was sent to.
    """

    sent: bool
    email: str

    def to_dict(self) -> dict[str, Any]:
        sent = self.sent

        email = self.email

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sent": sent,
                "email": email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sent = d.pop("sent")

        email = d.pop("email")

        send_compute_verify_email_response_202 = cls(
            sent=sent,
            email=email,
        )

        return send_compute_verify_email_response_202
