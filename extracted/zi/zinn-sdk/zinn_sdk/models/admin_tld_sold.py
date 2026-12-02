from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTldSold")


@_attrs_define
class AdminTldSold:
    """Realised trade for one TLD, from the prices captured on paid order lines.

    Attributes:
        units (int): Domain lines sold on orders whose money we kept.
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        revenue_minor (int):
        cost_minor (int):
        margin_minor (int):
        lines_without_cost (int): Sales the amounts above could **not** account for. Guest orders before wave 4 captured
            a null wholesale; summing those as zero cost would report 100% margin on real trade. A screen that renders
            `margin_minor` without this is showing a number computed over an unstated subset.
        margin_bps (int | None | Unset): Null when there is nothing to divide by (free/included domains).
    """

    units: int
    currency: str
    revenue_minor: int
    cost_minor: int
    margin_minor: int
    lines_without_cost: int
    margin_bps: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        units = self.units

        currency = self.currency

        revenue_minor = self.revenue_minor

        cost_minor = self.cost_minor

        margin_minor = self.margin_minor

        lines_without_cost = self.lines_without_cost

        margin_bps: int | None | Unset
        if isinstance(self.margin_bps, Unset):
            margin_bps = UNSET
        else:
            margin_bps = self.margin_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "units": units,
                "currency": currency,
                "revenue_minor": revenue_minor,
                "cost_minor": cost_minor,
                "margin_minor": margin_minor,
                "lines_without_cost": lines_without_cost,
            }
        )
        if margin_bps is not UNSET:
            field_dict["margin_bps"] = margin_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        units = d.pop("units")

        currency = d.pop("currency")

        revenue_minor = d.pop("revenue_minor")

        cost_minor = d.pop("cost_minor")

        margin_minor = d.pop("margin_minor")

        lines_without_cost = d.pop("lines_without_cost")

        def _parse_margin_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        margin_bps = _parse_margin_bps(d.pop("margin_bps", UNSET))

        admin_tld_sold = cls(
            units=units,
            currency=currency,
            revenue_minor=revenue_minor,
            cost_minor=cost_minor,
            margin_minor=margin_minor,
            lines_without_cost=lines_without_cost,
            margin_bps=margin_bps,
        )

        admin_tld_sold.additional_properties = d
        return admin_tld_sold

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
