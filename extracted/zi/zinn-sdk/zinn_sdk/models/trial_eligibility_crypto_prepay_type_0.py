from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TrialEligibilityCryptoPrepayType0")


@_attrs_define
class TrialEligibilityCryptoPrepayType0:
    """The crypto alternative to the card step: deposit `amount_minor` `currency` (the plan's first monthly price, never
    below the smallest wallet top-up; a settled deposit of the first month is what starts the trial) through `POST
    /v1/wallet/top-ups` with `gateway: nowpayments`. ⛔ Always `USD`, whatever the caller's currency: crypto is taken in
    US dollars only, and a USD deposit is measured against the plan's USD first month. `null` when the trial needs no
    card, the plan has no USD monthly price, or no crypto rail is enabled.

        Attributes:
            amount_minor (int): Integer minor units.
            currency (str): ISO 4217.
    """

    amount_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        trial_eligibility_crypto_prepay_type_0 = cls(
            amount_minor=amount_minor,
            currency=currency,
        )

        trial_eligibility_crypto_prepay_type_0.additional_properties = d
        return trial_eligibility_crypto_prepay_type_0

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
