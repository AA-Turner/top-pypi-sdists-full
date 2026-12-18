from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.subscription_cheaper_plan_offer import SubscriptionCheaperPlanOffer


T = TypeVar("T", bound="SubscriptionCheaperPlans")


@_attrs_define
class SubscriptionCheaperPlans:
    """The cancel flow's cheaper-plan alternative (A222). Integer minor units throughout.

    Attributes:
        current_plan_name (str):
        current_price_minor (int): The current plan's price per period, minor units.
        currency (str): ISO 4217 code.
        interval (str):
        offers (list[SubscriptionCheaperPlanOffer]): Cheaper plans in the same product line, closest in price first.
            Empty when none fits.
    """

    current_plan_name: str
    current_price_minor: int
    currency: str
    interval: str
    offers: list[SubscriptionCheaperPlanOffer]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        current_plan_name = self.current_plan_name

        current_price_minor = self.current_price_minor

        currency = self.currency

        interval = self.interval

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "current_plan_name": current_plan_name,
                "current_price_minor": current_price_minor,
                "currency": currency,
                "interval": interval,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.subscription_cheaper_plan_offer import SubscriptionCheaperPlanOffer  # noqa: PLC0415

        d = dict(src_dict)
        current_plan_name = d.pop("current_plan_name")

        current_price_minor = d.pop("current_price_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SubscriptionCheaperPlanOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        subscription_cheaper_plans = cls(
            current_plan_name=current_plan_name,
            current_price_minor=current_price_minor,
            currency=currency,
            interval=interval,
            offers=offers,
        )

        subscription_cheaper_plans.additional_properties = d
        return subscription_cheaper_plans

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
