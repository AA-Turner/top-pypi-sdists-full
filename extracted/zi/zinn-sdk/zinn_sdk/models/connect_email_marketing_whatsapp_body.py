from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ConnectEmailMarketingWhatsappBody")


@_attrs_define
class ConnectEmailMarketingWhatsappBody:
    """
    Attributes:
        code (str):
        waba_id (str):
        phone_number_id (str):
    """

    code: str
    waba_id: str
    phone_number_id: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        waba_id = self.waba_id

        phone_number_id = self.phone_number_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "waba_id": waba_id,
                "phone_number_id": phone_number_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        waba_id = d.pop("waba_id")

        phone_number_id = d.pop("phone_number_id")

        connect_email_marketing_whatsapp_body = cls(
            code=code,
            waba_id=waba_id,
            phone_number_id=phone_number_id,
        )

        return connect_email_marketing_whatsapp_body
