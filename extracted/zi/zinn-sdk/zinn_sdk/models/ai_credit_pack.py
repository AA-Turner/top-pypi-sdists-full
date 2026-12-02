from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiCreditPack")


@_attrs_define
class AiCreditPack:
    """
    Attributes:
        code (str):  Example: ai_credits_25.
        name (str):  Example: AI credits — $25.
        price_minor (int): What the customer pays, in integer minor units. Converted per request off the cached FX rates
            for a customer quoted in another currency, exactly as the rest of the extras catalogue is.
        currency (str):  Example: USD.
        grant_micros (int): Credit granted, USD micros. **Derived from the price**, never stored beside it — a pack that
            states both a price and an amount of credit is two numbers that must agree, and nothing notices on the day they
            stop.
        bonus_micros (int): The free part. `0` for the starter pack.
        bonus_bps (int): The bonus as basis points of the price.
        typical_calls (int): Roughly how many assistant questions this pack buys, from the measured cost of one real
            question. An **illustration**, and the screen says so: a long article costs many times a short question.
    """

    code: str
    name: str
    price_minor: int
    currency: str
    grant_micros: int
    bonus_micros: int
    bonus_bps: int
    typical_calls: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        price_minor = self.price_minor

        currency = self.currency

        grant_micros = self.grant_micros

        bonus_micros = self.bonus_micros

        bonus_bps = self.bonus_bps

        typical_calls = self.typical_calls

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "price_minor": price_minor,
                "currency": currency,
                "grant_micros": grant_micros,
                "bonus_micros": bonus_micros,
                "bonus_bps": bonus_bps,
                "typical_calls": typical_calls,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        grant_micros = d.pop("grant_micros")

        bonus_micros = d.pop("bonus_micros")

        bonus_bps = d.pop("bonus_bps")

        typical_calls = d.pop("typical_calls")

        ai_credit_pack = cls(
            code=code,
            name=name,
            price_minor=price_minor,
            currency=currency,
            grant_micros=grant_micros,
            bonus_micros=bonus_micros,
            bonus_bps=bonus_bps,
            typical_calls=typical_calls,
        )

        ai_credit_pack.additional_properties = d
        return ai_credit_pack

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
