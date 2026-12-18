from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotSaleOfferGuestPostScheduleType0")


@_attrs_define
class SeoAutopilotSaleOfferGuestPostScheduleType0:
    """The guest-post ramp of a managed bundle (blaze packs front-load the first months;
    `engine/seo_autopilot/plan_includes.py` `guest_post_ramp`), premium guest posts excluded (they have their own
    include). Read as "Every month: {then} guest posts on real sites" plus "Intro boost in your first {months} months:
    +{extra} extra guest posts ({total} in total)" (owner Option 2, 2026-12-16: after the ramp part of the standard
    posts are vetted Zinn Hub® sites at $10 or less, about 2 for 1, so `then` is 2/5/8/13 for
    Boost/Growth/Pro/Authority). Null when there is no ramp (not a bundle, an adult bundle's flat schedule, or a one-
    month `_once` order): show `includes.guest_post` instead.

        Attributes:
            months (int): The first months that are front-loaded.
            total (int): Guest posts on real sites over those months.
            then (int): Guest posts every month (after the intro boost, and the steady count the card leads with).
            extra (int): The intro boost: guest posts over those months on top of `then` a month (`total - months * then`).
    """

    months: int
    total: int
    then: int
    extra: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        months = self.months

        total = self.total

        then = self.then

        extra = self.extra

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "months": months,
                "total": total,
                "then": then,
                "extra": extra,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        months = d.pop("months")

        total = d.pop("total")

        then = d.pop("then")

        extra = d.pop("extra")

        seo_autopilot_sale_offer_guest_post_schedule_type_0 = cls(
            months=months,
            total=total,
            then=then,
            extra=extra,
        )

        seo_autopilot_sale_offer_guest_post_schedule_type_0.additional_properties = d
        return seo_autopilot_sale_offer_guest_post_schedule_type_0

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
