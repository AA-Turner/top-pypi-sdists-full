from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_brief_type_0_mode import AdsBriefBriefType0Mode
from ..models.ads_brief_brief_type_0_objective import AdsBriefBriefType0Objective

T = TypeVar("T", bound="AdsBriefBriefType0")


@_attrs_define
class AdsBriefBriefType0:
    """
    Attributes:
        objective (AdsBriefBriefType0Objective):
        target (int | None):
        test_share_pct (int):
        budget_minor (int | None): Integer minor units (§2.8).
        currency (str):
        mode (AdsBriefBriefType0Mode):
    """

    objective: AdsBriefBriefType0Objective
    target: int | None
    test_share_pct: int
    budget_minor: int | None
    currency: str
    mode: AdsBriefBriefType0Mode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        objective = self.objective.value

        target: int | None
        target = self.target

        test_share_pct = self.test_share_pct

        budget_minor: int | None
        budget_minor = self.budget_minor

        currency = self.currency

        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "objective": objective,
                "target": target,
                "test_share_pct": test_share_pct,
                "budget_minor": budget_minor,
                "currency": currency,
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        objective = AdsBriefBriefType0Objective(d.pop("objective"))

        def _parse_target(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        target = _parse_target(d.pop("target"))

        test_share_pct = d.pop("test_share_pct")

        def _parse_budget_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_minor = _parse_budget_minor(d.pop("budget_minor"))

        currency = d.pop("currency")

        mode = AdsBriefBriefType0Mode(d.pop("mode"))

        ads_brief_brief_type_0 = cls(
            objective=objective,
            target=target,
            test_share_pct=test_share_pct,
            budget_minor=budget_minor,
            currency=currency,
            mode=mode,
        )

        ads_brief_brief_type_0.additional_properties = d
        return ads_brief_brief_type_0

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
