from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_upgrade_offer_terms_item_interval import TrialUpgradeOfferTermsItemInterval

T = TypeVar("T", bound="TrialUpgradeOfferTermsItem")


@_attrs_define
class TrialUpgradeOfferTermsItem:
    """
    Attributes:
        interval (TrialUpgradeOfferTermsItemInterval):
        price_minor (int):
        price_currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
    """

    interval: TrialUpgradeOfferTermsItemInterval
    price_minor: int
    price_currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        price_minor = self.price_minor

        price_currency = self.price_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "interval": interval,
                "price_minor": price_minor,
                "price_currency": price_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = TrialUpgradeOfferTermsItemInterval(d.pop("interval"))

        price_minor = d.pop("price_minor")

        price_currency = d.pop("price_currency")

        trial_upgrade_offer_terms_item = cls(
            interval=interval,
            price_minor=price_minor,
            price_currency=price_currency,
        )

        trial_upgrade_offer_terms_item.additional_properties = d
        return trial_upgrade_offer_terms_item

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
