from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsAiMaxRulesBodyRulesType0")


@_attrs_define
class UpdateAdsAiMaxRulesBodyRulesType0:
    """
    Attributes:
        guard (bool | None | Unset):
        waste_min_clicks (int | None | Unset):
        waste_min_cost_minor (int | None | Unset):
        compare_min_clicks (int | None | Unset):
        min_return_pct (int | None | Unset):
    """

    guard: bool | None | Unset = UNSET
    waste_min_clicks: int | None | Unset = UNSET
    waste_min_cost_minor: int | None | Unset = UNSET
    compare_min_clicks: int | None | Unset = UNSET
    min_return_pct: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        guard: bool | None | Unset
        if isinstance(self.guard, Unset):
            guard = UNSET
        else:
            guard = self.guard

        waste_min_clicks: int | None | Unset
        if isinstance(self.waste_min_clicks, Unset):
            waste_min_clicks = UNSET
        else:
            waste_min_clicks = self.waste_min_clicks

        waste_min_cost_minor: int | None | Unset
        if isinstance(self.waste_min_cost_minor, Unset):
            waste_min_cost_minor = UNSET
        else:
            waste_min_cost_minor = self.waste_min_cost_minor

        compare_min_clicks: int | None | Unset
        if isinstance(self.compare_min_clicks, Unset):
            compare_min_clicks = UNSET
        else:
            compare_min_clicks = self.compare_min_clicks

        min_return_pct: int | None | Unset
        if isinstance(self.min_return_pct, Unset):
            min_return_pct = UNSET
        else:
            min_return_pct = self.min_return_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if guard is not UNSET:
            field_dict["guard"] = guard
        if waste_min_clicks is not UNSET:
            field_dict["waste_min_clicks"] = waste_min_clicks
        if waste_min_cost_minor is not UNSET:
            field_dict["waste_min_cost_minor"] = waste_min_cost_minor
        if compare_min_clicks is not UNSET:
            field_dict["compare_min_clicks"] = compare_min_clicks
        if min_return_pct is not UNSET:
            field_dict["min_return_pct"] = min_return_pct

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_guard(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        guard = _parse_guard(d.pop("guard", UNSET))

        def _parse_waste_min_clicks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        waste_min_clicks = _parse_waste_min_clicks(d.pop("waste_min_clicks", UNSET))

        def _parse_waste_min_cost_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        waste_min_cost_minor = _parse_waste_min_cost_minor(d.pop("waste_min_cost_minor", UNSET))

        def _parse_compare_min_clicks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        compare_min_clicks = _parse_compare_min_clicks(d.pop("compare_min_clicks", UNSET))

        def _parse_min_return_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_return_pct = _parse_min_return_pct(d.pop("min_return_pct", UNSET))

        update_ads_ai_max_rules_body_rules_type_0 = cls(
            guard=guard,
            waste_min_clicks=waste_min_clicks,
            waste_min_cost_minor=waste_min_cost_minor,
            compare_min_clicks=compare_min_clicks,
            min_return_pct=min_return_pct,
        )

        update_ads_ai_max_rules_body_rules_type_0.additional_properties = d
        return update_ads_ai_max_rules_body_rules_type_0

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
