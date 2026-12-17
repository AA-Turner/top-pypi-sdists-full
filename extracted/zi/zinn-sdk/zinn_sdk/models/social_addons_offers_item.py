from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_addons_offers_item_interval import SocialAddonsOffersItemInterval

T = TypeVar("T", bound="SocialAddonsOffersItem")


@_attrs_define
class SocialAddonsOffersItem:
    """
    Attributes:
        code (str):
        key (str):
        step (int):
        price_minor (int): Integer minor units of currency
        currency (str):
        interval (SocialAddonsOffersItemInterval):
        can_buy (bool):
        refusal (None | str): The refusal in English.
        refusal_key (None | str): The refusal key, so the client renders the refusal in the reader's language.
    """

    code: str
    key: str
    step: int
    price_minor: int
    currency: str
    interval: SocialAddonsOffersItemInterval
    can_buy: bool
    refusal: None | str
    refusal_key: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        key = self.key

        step = self.step

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval.value

        can_buy = self.can_buy

        refusal: None | str
        refusal = self.refusal

        refusal_key: None | str
        refusal_key = self.refusal_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "key": key,
                "step": step,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
                "can_buy": can_buy,
                "refusal": refusal,
                "refusal_key": refusal_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        key = d.pop("key")

        step = d.pop("step")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = SocialAddonsOffersItemInterval(d.pop("interval"))

        can_buy = d.pop("can_buy")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_refusal_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal_key = _parse_refusal_key(d.pop("refusal_key"))

        social_addons_offers_item = cls(
            code=code,
            key=key,
            step=step,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
            can_buy=can_buy,
            refusal=refusal,
            refusal_key=refusal_key,
        )

        social_addons_offers_item.additional_properties = d
        return social_addons_offers_item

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
