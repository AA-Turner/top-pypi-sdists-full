from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotSaleOfferLinksAMonthType0")


@_attrs_define
class SeoAutopilotSaleOfferLinksAMonthType0:
    """About how many links point at the customer's site a month (guest posts, niche edits, homepage links, robot web 2.0
    articles and new listings; `plan_includes.links_a_month`). Read as "about {ramp} links to your site a month, then
    about {then} after month {months}". Null for a row that is not a managed bundle.

        Attributes:
            months (int): The ramp months (blaze guest posts).
            ramp (int): About this many links to the site a month during them.
            then (int): About this many links to the site a month after them.
    """

    months: int
    ramp: int
    then: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        months = self.months

        ramp = self.ramp

        then = self.then

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "months": months,
                "ramp": ramp,
                "then": then,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        months = d.pop("months")

        ramp = d.pop("ramp")

        then = d.pop("then")

        seo_autopilot_sale_offer_links_a_month_type_0 = cls(
            months=months,
            ramp=ramp,
            then=then,
        )

        seo_autopilot_sale_offer_links_a_month_type_0.additional_properties = d
        return seo_autopilot_sale_offer_links_a_month_type_0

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
