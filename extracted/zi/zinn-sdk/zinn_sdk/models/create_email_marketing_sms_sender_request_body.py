from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CreateEmailMarketingSmsSenderRequestBody")


@_attrs_define
class CreateEmailMarketingSmsSenderRequestBody:
    """
    Attributes:
        country (str):
        sender_id (str):
    """

    country: str
    sender_id: str

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        sender_id = self.sender_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "country": country,
                "sender_id": sender_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        sender_id = d.pop("sender_id")

        create_email_marketing_sms_sender_request_body = cls(
            country=country,
            sender_id=sender_id,
        )

        return create_email_marketing_sms_sender_request_body
