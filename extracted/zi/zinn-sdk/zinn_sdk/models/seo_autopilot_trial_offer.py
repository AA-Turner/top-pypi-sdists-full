from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotTrialOffer")


@_attrs_define
class SeoAutopilotTrialOffer:
    """
    Attributes:
        available (bool): False while the tier is held from sale.
        eligible (bool):
        refusal (None | str): The refusal key when not eligible.
        days (int):
        plan_code (str):
    """

    available: bool
    eligible: bool
    refusal: None | str
    days: int
    plan_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        eligible = self.eligible

        refusal: None | str
        refusal = self.refusal

        days = self.days

        plan_code = self.plan_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "eligible": eligible,
                "refusal": refusal,
                "days": days,
                "plan_code": plan_code,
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

        plan_code = d.pop("plan_code")

        seo_autopilot_trial_offer = cls(
            available=available,
            eligible=eligible,
            refusal=refusal,
            days=days,
            plan_code=plan_code,
        )

        seo_autopilot_trial_offer.additional_properties = d
        return seo_autopilot_trial_offer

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
