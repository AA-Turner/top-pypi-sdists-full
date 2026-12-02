from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_checkout_webhook_error_error_code import AdsCheckoutWebhookErrorErrorCode

T = TypeVar("T", bound="AdsCheckoutWebhookErrorError")


@_attrs_define
class AdsCheckoutWebhookErrorError:
    """
    Attributes:
        code (AdsCheckoutWebhookErrorErrorCode):
        message (str):
    """

    code: AdsCheckoutWebhookErrorErrorCode
    message: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = AdsCheckoutWebhookErrorErrorCode(d.pop("code"))

        message = d.pop("message")

        ads_checkout_webhook_error_error = cls(
            code=code,
            message=message,
        )

        ads_checkout_webhook_error_error.additional_properties = d
        return ads_checkout_webhook_error_error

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
