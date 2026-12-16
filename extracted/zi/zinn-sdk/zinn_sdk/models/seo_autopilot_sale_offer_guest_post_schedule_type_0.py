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
    include). Read as "{total} guest posts on real sites in your first {months} months, then {then} a month". Null when
    there is no ramp (not a bundle, an adult bundle's flat schedule, or a one-month `_once` order): show
    `includes.guest_post` instead.

        Attributes:
            months (int): The first months that are front-loaded.
            total (int): Guest posts on real sites over those months.
            then (int): Guest posts a month after them.
    """

    months: int
    total: int
    then: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        months = self.months

        total = self.total

        then = self.then

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "months": months,
                "total": total,
                "then": then,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        months = d.pop("months")

        total = d.pop("total")

        then = d.pop("then")

        seo_autopilot_sale_offer_guest_post_schedule_type_0 = cls(
            months=months,
            total=total,
            then=then,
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
