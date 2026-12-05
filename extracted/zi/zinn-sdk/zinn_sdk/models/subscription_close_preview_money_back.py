from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SubscriptionClosePreviewMoneyBack")


@_attrs_define
class SubscriptionClosePreviewMoneyBack:
    """
    Attributes:
        eligible (bool):
        amount_minor (int): The credit the guarantee would give, in minor units.
        currency (str): ISO 4217 code; empty when not eligible.
        reason_code (str): Why it is or is not eligible (`money_back` when it is).
    """

    eligible: bool
    amount_minor: int
    currency: str
    reason_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        amount_minor = self.amount_minor

        currency = self.currency

        reason_code = self.reason_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "amount_minor": amount_minor,
                "currency": currency,
                "reason_code": reason_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        eligible = d.pop("eligible")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        reason_code = d.pop("reason_code")

        subscription_close_preview_money_back = cls(
            eligible=eligible,
            amount_minor=amount_minor,
            currency=currency,
            reason_code=reason_code,
        )

        subscription_close_preview_money_back.additional_properties = d
        return subscription_close_preview_money_back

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
