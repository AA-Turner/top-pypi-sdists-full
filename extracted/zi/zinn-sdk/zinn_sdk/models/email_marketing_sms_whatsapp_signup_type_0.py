from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EmailMarketingSmsWhatsappSignupType0")


@_attrs_define
class EmailMarketingSmsWhatsappSignupType0:
    """Embedded Signup's app and configuration ids; null when not offered yet.

    Attributes:
        app_id (str):
        config_id (str):
    """

    app_id: str
    config_id: str

    def to_dict(self) -> dict[str, Any]:
        app_id = self.app_id

        config_id = self.config_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "app_id": app_id,
                "config_id": config_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        app_id = d.pop("app_id")

        config_id = d.pop("config_id")

        email_marketing_sms_whatsapp_signup_type_0 = cls(
            app_id=app_id,
            config_id=config_id,
        )

        return email_marketing_sms_whatsapp_signup_type_0
