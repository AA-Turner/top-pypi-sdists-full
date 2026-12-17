from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoToolsTrialOffer")


@_attrs_define
class SeoToolsTrialOffer:
    """
    Attributes:
        available (bool): False when no SEO tool is on sale.
        eligible (bool):
        refusal (None | str): The refusal key when not eligible.
        days (int):
        plan_codes (list[str]):
    """

    available: bool
    eligible: bool
    refusal: None | str
    days: int
    plan_codes: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        eligible = self.eligible

        refusal: None | str
        refusal = self.refusal

        days = self.days

        plan_codes = self.plan_codes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "eligible": eligible,
                "refusal": refusal,
                "days": days,
                "plan_codes": plan_codes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        eligible = d.pop("eligible")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        days = d.pop("days")

        plan_codes = cast(list[str], d.pop("plan_codes"))

        seo_tools_trial_offer = cls(
            available=available,
            eligible=eligible,
            refusal=refusal,
            days=days,
            plan_codes=plan_codes,
        )

        seo_tools_trial_offer.additional_properties = d
        return seo_tools_trial_offer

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
