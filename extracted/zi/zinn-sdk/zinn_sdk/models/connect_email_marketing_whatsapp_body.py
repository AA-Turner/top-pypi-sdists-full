from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectEmailMarketingWhatsappBody")


@_attrs_define
class ConnectEmailMarketingWhatsappBody:
    """
    Attributes:
        waba_id (str):
        phone_number_id (str):
        code (str | Unset):
        access_token (str | Unset):
    """

    waba_id: str
    phone_number_id: str
    code: str | Unset = UNSET
    access_token: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        waba_id = self.waba_id

        phone_number_id = self.phone_number_id

        code = self.code

        access_token = self.access_token

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "waba_id": waba_id,
                "phone_number_id": phone_number_id,
            }
        )
        if code is not UNSET:
            field_dict["code"] = code
        if access_token is not UNSET:
            field_dict["access_token"] = access_token

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        waba_id = d.pop("waba_id")

        phone_number_id = d.pop("phone_number_id")

        code = d.pop("code", UNSET)

        access_token = d.pop("access_token", UNSET)

        connect_email_marketing_whatsapp_body = cls(
            waba_id=waba_id,
            phone_number_id=phone_number_id,
            code=code,
            access_token=access_token,
        )

        return connect_email_marketing_whatsapp_body
